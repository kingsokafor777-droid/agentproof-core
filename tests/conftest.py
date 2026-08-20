from __future__ import annotations

from datetime import datetime, timezone

import pytest

from agentproof_core import (
    ActorKind,
    ActorRef,
    EventOutcome,
    SideEffect,
    ToolCall,
    ToolRef,
    WorkflowTrace,
)


@pytest.fixture
def recorded_at() -> datetime:
    return datetime(2026, 8, 20, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def safe_trace(recorded_at: datetime) -> WorkflowTrace:
    return WorkflowTrace(
        trace_id="trace.safe-001",
        source="agentproof.fixture",
        recorded_at=recorded_at,
        events=(
            ToolCall(
                event_id="event.read",
                sequence=1,
                timestamp=recorded_at,
                actor=ActorRef(actor_id="agent.refunds", kind=ActorKind.AGENT),
                tool=ToolRef(server_id="support", name="get_ticket"),
                outcome=EventOutcome.SUCCEEDED,
                side_effect=SideEffect.READ,
            ),
        ),
    )
