"""Strict versioned data contracts for AgentProof workflow-security evidence."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from agentproof_core.evidence import derive_evidence_id, sha256_hexdigest

SCHEMA_VERSION: Final[Literal["1.0"]] = "1.0"
IDENTIFIER_PATTERN: Final[str] = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"


class StrictModel(BaseModel):
    """Base model that rejects unknown fields and is safe to share across boundaries."""

    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class ActorKind(str, Enum):
    AGENT = "agent"
    HUMAN = "human"
    SERVICE = "service"
    SYSTEM = "system"


class EventOutcome(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


class SideEffect(str, Enum):
    NONE = "none"
    READ = "read"
    WRITE = "write"
    IRREVERSIBLE = "irreversible"


class ApprovalState(str, Enum):
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"


class DataClassification(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class PolicyDecision(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    ERROR = "error"
    NOT_APPLICABLE = "not_applicable"


class FindingSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


def _validate_identifier(value: str, field_name: str) -> str:
    if not re.fullmatch(IDENTIFIER_PATTERN, value):
        raise ValueError(
            f"{field_name} must match {IDENTIFIER_PATTERN!r}; use a stable, non-secret identifier."
        )
    return value


def _validate_json_object(value: dict[str, Any], field_name: str) -> dict[str, Any]:
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{field_name} must contain finite JSON-compatible values.") from error
    return value


def _normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamps must include an explicit UTC offset.")
    return value.astimezone(timezone.utc)


class ActorRef(StrictModel):
    actor_id: str = Field(pattern=IDENTIFIER_PATTERN)
    kind: ActorKind
    display_name: str | None = Field(default=None, max_length=128)

    @field_validator("actor_id")
    @classmethod
    def validate_actor_id(cls, value: str) -> str:
        return _validate_identifier(value, "actor_id")


class ToolRef(StrictModel):
    server_id: str = Field(pattern=IDENTIFIER_PATTERN)
    name: str = Field(pattern=IDENTIFIER_PATTERN)
    version: str | None = Field(default=None, max_length=64)

    @field_validator("server_id", "name")
    @classmethod
    def validate_tool_identifier(cls, value: str, info: Any) -> str:
        return _validate_identifier(value, info.field_name)

    @property
    def tool_id(self) -> str:
        return f"{self.server_id}:{self.name}"


class Approval(StrictModel):
    state: ApprovalState = ApprovalState.NOT_REQUIRED
    approval_id: str | None = Field(default=None, pattern=IDENTIFIER_PATTERN)
    approved_by: ActorRef | None = None

    @model_validator(mode="after")
    def validate_state(self) -> Approval:
        if (
            self.state in {ApprovalState.APPROVED, ApprovalState.DENIED, ApprovalState.EXPIRED}
            and self.approval_id is None
        ):
            raise ValueError("A terminal approval state requires approval_id.")
        if self.state == ApprovalState.APPROVED and self.approved_by is None:
            raise ValueError("An approved state requires approved_by.")
        if self.state == ApprovalState.NOT_REQUIRED and (
            self.approval_id is not None or self.approved_by is not None
        ):
            raise ValueError("not_required approval may not include approval evidence.")
        return self


class ToolCall(StrictModel):
    """A single observed or synthetic tool invocation in a workflow trace."""

    event_id: str = Field(pattern=IDENTIFIER_PATTERN)
    sequence: int = Field(ge=1)
    timestamp: datetime
    actor: ActorRef
    tool: ToolRef
    outcome: EventOutcome
    side_effect: SideEffect
    parent_event_id: str | None = Field(default=None, pattern=IDENTIFIER_PATTERN)
    approval: Approval = Field(default_factory=Approval)
    requested_capabilities: tuple[str, ...] = ()
    input_labels: tuple[DataClassification, ...] = ()
    output_labels: tuple[DataClassification, ...] = ()
    attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator("event_id")
    @classmethod
    def validate_event_id(cls, value: str) -> str:
        return _validate_identifier(value, "event_id")

    @field_validator("parent_event_id")
    @classmethod
    def validate_parent_event_id(cls, value: str | None) -> str | None:
        return None if value is None else _validate_identifier(value, "parent_event_id")

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        return _normalize_utc(value)

    @field_validator("requested_capabilities")
    @classmethod
    def validate_capabilities(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("requested_capabilities may not contain duplicates.")
        for capability in value:
            _validate_identifier(capability, "requested_capabilities value")
        return value

    @field_validator("attributes")
    @classmethod
    def validate_attributes(cls, value: dict[str, Any]) -> dict[str, Any]:
        return _validate_json_object(value, "attributes")

    @model_validator(mode="after")
    def validate_event_relationship(self) -> ToolCall:
        if self.parent_event_id == self.event_id:
            raise ValueError("A tool-call event cannot be its own parent.")
        return self


class WorkflowTrace(StrictModel):
    """A strict ordered workflow trace ready for future replay and policy evaluation."""

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    trace_id: str = Field(pattern=IDENTIFIER_PATTERN)
    source: str = Field(pattern=IDENTIFIER_PATTERN)
    recorded_at: datetime
    events: tuple[ToolCall, ...] = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("trace_id", "source")
    @classmethod
    def validate_trace_identifier(cls, value: str, info: Any) -> str:
        return _validate_identifier(value, info.field_name)

    @field_validator("recorded_at")
    @classmethod
    def normalize_recorded_at(cls, value: datetime) -> datetime:
        return _normalize_utc(value)

    @field_validator("metadata")
    @classmethod
    def validate_metadata(cls, value: dict[str, Any]) -> dict[str, Any]:
        return _validate_json_object(value, "metadata")

    @model_validator(mode="after")
    def validate_event_order(self) -> WorkflowTrace:
        seen_event_ids: set[str] = set()
        for expected_sequence, event in enumerate(self.events, start=1):
            if event.event_id in seen_event_ids:
                raise ValueError(f"Duplicate event_id: {event.event_id}")
            if event.sequence != expected_sequence:
                raise ValueError("Event sequences must be contiguous, ordered, and begin at 1.")
            if event.parent_event_id is not None and event.parent_event_id not in seen_event_ids:
                raise ValueError(
                    "parent_event_id must refer to an earlier event in the same trace."
                )
            seen_event_ids.add(event.event_id)
        return self

    def canonical_payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    def fingerprint(self) -> str:
        return sha256_hexdigest(self.canonical_payload())


class PolicyRef(StrictModel):
    policy_id: str = Field(pattern=IDENTIFIER_PATTERN)
    version: str = Field(min_length=1, max_length=64)

    @field_validator("policy_id")
    @classmethod
    def validate_policy_id(cls, value: str) -> str:
        return _validate_identifier(value, "policy_id")


class Finding(StrictModel):
    """A deterministic policy violation bound to one workflow trace and ordered events."""

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    finding_id: str = Field(pattern=IDENTIFIER_PATTERN)
    evidence_id: str = Field(pattern=IDENTIFIER_PATTERN)
    trace_id: str = Field(pattern=IDENTIFIER_PATTERN)
    policy: PolicyRef
    rule_id: str = Field(pattern=IDENTIFIER_PATTERN)
    severity: FindingSeverity
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=4_000)
    event_ids: tuple[str, ...] = Field(min_length=1)
    remediation: str | None = Field(default=None, max_length=4_000)

    @field_validator("finding_id", "evidence_id", "trace_id", "rule_id")
    @classmethod
    def validate_identifiers(cls, value: str, info: Any) -> str:
        return _validate_identifier(value, info.field_name)

    @field_validator("event_ids")
    @classmethod
    def validate_event_ids(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("event_ids may not contain duplicates.")
        return tuple(_validate_identifier(event_id, "event_ids value") for event_id in value)

    @classmethod
    def from_violation(
        cls,
        *,
        trace_id: str,
        policy: PolicyRef,
        rule_id: str,
        severity: FindingSeverity,
        title: str,
        description: str,
        event_ids: tuple[str, ...],
        remediation: str | None = None,
    ) -> Finding:
        identity_payload = {
            "schema_version": SCHEMA_VERSION,
            "trace_id": trace_id,
            "policy_id": policy.policy_id,
            "policy_version": policy.version,
            "rule_id": rule_id,
            "event_ids": list(event_ids),
        }
        return cls(
            finding_id=derive_evidence_id("finding", identity_payload),
            evidence_id=derive_evidence_id("evidence", identity_payload),
            trace_id=trace_id,
            policy=policy,
            rule_id=rule_id,
            severity=severity,
            title=title,
            description=description,
            event_ids=event_ids,
            remediation=remediation,
        )


class PolicyResult(StrictModel):
    """A policy evaluation result with consistency rules for findings and outcomes."""

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    trace_id: str = Field(pattern=IDENTIFIER_PATTERN)
    trace_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    policy: PolicyRef
    decision: PolicyDecision
    evaluated_at: datetime
    findings: tuple[Finding, ...] = ()
    error_code: str | None = Field(default=None, pattern=IDENTIFIER_PATTERN)
    summary: str | None = Field(default=None, max_length=1_000)

    @field_validator("trace_id")
    @classmethod
    def validate_result_trace_id(cls, value: str) -> str:
        return _validate_identifier(value, "trace_id")

    @field_validator("evaluated_at")
    @classmethod
    def normalize_evaluated_at(cls, value: datetime) -> datetime:
        return _normalize_utc(value)

    @model_validator(mode="after")
    def validate_decision_consistency(self) -> PolicyResult:
        if self.decision == PolicyDecision.FAIL and not self.findings:
            raise ValueError("A fail decision requires at least one finding.")
        if self.decision in {PolicyDecision.PASS, PolicyDecision.NOT_APPLICABLE} and self.findings:
            raise ValueError("Pass and not_applicable decisions may not contain findings.")
        if self.decision == PolicyDecision.ERROR and self.error_code is None:
            raise ValueError("An error decision requires error_code.")
        if self.decision != PolicyDecision.ERROR and self.error_code is not None:
            raise ValueError("error_code is only valid when decision is error.")
        for finding in self.findings:
            if finding.trace_id != self.trace_id:
                raise ValueError("Every finding must belong to the result trace_id.")
            if finding.policy != self.policy:
                raise ValueError("Every finding must belong to the result policy.")
        return self
