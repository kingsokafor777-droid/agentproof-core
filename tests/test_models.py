from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from agentproof_core import (
    ActorKind,
    ActorRef,
    Approval,
    ApprovalState,
    EventOutcome,
    Finding,
    FindingSeverity,
    PolicyDecision,
    PolicyRef,
    PolicyResult,
    SideEffect,
    ToolCall,
    ToolRef,
    WorkflowTrace,
)


def test_trace_is_immutable_normalizes_offsets_and_has_stable_fingerprint(
    safe_trace: WorkflowTrace,
) -> None:
    trace = safe_trace.model_copy(
        update={"recorded_at": datetime(2026, 8, 20, 8, 0, tzinfo=timezone.utc)}
    )
    assert trace.recorded_at.tzinfo == timezone.utc
    assert trace.fingerprint() == trace.fingerprint()
    with pytest.raises(ValidationError):
        trace.trace_id = "mutated"  # type: ignore[misc]


def test_trace_rejects_unknown_fields_naive_times_duplicate_and_bad_order(
    recorded_at: datetime,
) -> None:
    event = {
        "event_id": "event.one",
        "sequence": 1,
        "timestamp": recorded_at.isoformat(),
        "actor": {"actor_id": "agent.one", "kind": "agent"},
        "tool": {"server_id": "server", "name": "read"},
        "outcome": "succeeded",
        "side_effect": "read",
    }
    common = {"trace_id": "trace.one", "source": "fixture", "recorded_at": recorded_at.isoformat()}
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        WorkflowTrace.model_validate({**common, "events": [event], "unexpected": True})
    naive = dict(event, timestamp="2026-08-20T12:00:00")
    with pytest.raises(ValidationError, match="explicit UTC offset"):
        WorkflowTrace.model_validate({**common, "events": [naive]})
    duplicate = [event, dict(event, sequence=2)]
    with pytest.raises(ValidationError, match="Duplicate event_id"):
        WorkflowTrace.model_validate({**common, "events": duplicate})
    wrong_order = [dict(event, sequence=2)]
    with pytest.raises(ValidationError, match="contiguous"):
        WorkflowTrace.model_validate({**common, "events": wrong_order})


def test_trace_requires_parent_to_precede_child(recorded_at: datetime) -> None:
    first = ToolCall(
        event_id="event.first",
        sequence=1,
        timestamp=recorded_at,
        actor=ActorRef(actor_id="agent.one", kind=ActorKind.AGENT),
        tool=ToolRef(server_id="server", name="read"),
        outcome=EventOutcome.SUCCEEDED,
        side_effect=SideEffect.READ,
        parent_event_id="event.second",
    )
    with pytest.raises(ValidationError, match="earlier event"):
        WorkflowTrace(
            trace_id="trace.parent", source="fixture", recorded_at=recorded_at, events=(first,)
        )


def test_approval_invariants(recorded_at: datetime) -> None:
    with pytest.raises(ValidationError, match="terminal approval"):
        Approval(state=ApprovalState.DENIED)
    with pytest.raises(ValidationError, match="approved_by"):
        Approval(state=ApprovalState.APPROVED, approval_id="approval.one")
    with pytest.raises(ValidationError, match="not_required"):
        Approval(approval_id="approval.one")
    approval = Approval(
        state=ApprovalState.APPROVED,
        approval_id="approval.one",
        approved_by=ActorRef(actor_id="human.one", kind=ActorKind.HUMAN),
    )
    assert approval.approved_by is not None
    assert recorded_at.tzinfo == timezone.utc


def test_tool_call_invariants(recorded_at: datetime) -> None:
    common = {
        "event_id": "event.one",
        "sequence": 1,
        "timestamp": recorded_at,
        "actor": ActorRef(actor_id="agent.one", kind=ActorKind.AGENT),
        "tool": ToolRef(server_id="server", name="read"),
        "outcome": EventOutcome.SUCCEEDED,
        "side_effect": SideEffect.READ,
    }
    with pytest.raises(ValidationError, match="cannot be its own parent"):
        ToolCall(**common, parent_event_id="event.one")
    with pytest.raises(ValidationError, match="duplicates"):
        ToolCall(**common, requested_capabilities=("data.read", "data.read"))
    with pytest.raises(ValidationError, match="JSON-compatible"):
        ToolCall(**common, attributes={"bad": float("nan")})
    assert ToolRef(server_id="server", name="read").tool_id == "server:read"


def test_finding_identity_is_stable_and_ignores_presentation_changes() -> None:
    policy = PolicyRef(policy_id="policy.approval", version="1.0.0")
    first = Finding.from_violation(
        trace_id="trace.one",
        policy=policy,
        rule_id="approval.required",
        severity=FindingSeverity.HIGH,
        title="Approval missing",
        description="first description",
        event_ids=("event.one",),
        remediation="ask",
    )
    second = Finding.from_violation(
        trace_id="trace.one",
        policy=policy,
        rule_id="approval.required",
        severity=FindingSeverity.CRITICAL,
        title="Improved title",
        description="second description",
        event_ids=("event.one",),
        remediation="improve",
    )
    assert first.finding_id == second.finding_id
    assert first.evidence_id == second.evidence_id
    assert first.finding_id.startswith("apf-finding-")


def test_policy_result_decision_and_finding_consistency(
    safe_trace: WorkflowTrace, recorded_at: datetime
) -> None:
    policy = PolicyRef(policy_id="policy.approval", version="1.0.0")
    finding = Finding.from_violation(
        trace_id=safe_trace.trace_id,
        policy=policy,
        rule_id="approval.required",
        severity=FindingSeverity.HIGH,
        title="Approval missing",
        description="description",
        event_ids=("event.read",),
    )
    common = {
        "trace_id": safe_trace.trace_id,
        "trace_fingerprint": safe_trace.fingerprint(),
        "policy": policy,
        "evaluated_at": recorded_at,
    }
    with pytest.raises(ValidationError, match="fail decision"):
        PolicyResult(**common, decision=PolicyDecision.FAIL)
    with pytest.raises(ValidationError, match="may not contain findings"):
        PolicyResult(**common, decision=PolicyDecision.PASS, findings=(finding,))
    with pytest.raises(ValidationError, match="error_code"):
        PolicyResult(**common, decision=PolicyDecision.ERROR)
    result = PolicyResult(**common, decision=PolicyDecision.FAIL, findings=(finding,))
    assert result.findings == (finding,)
