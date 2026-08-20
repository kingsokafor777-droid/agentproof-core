# AgentProof Core

> **The versioned contract layer for AgentProof workflow-security verification.**

AgentProof Core defines the framework-neutral model shared by every future AgentProof component: normalized workflow traces, tool-call events, policy references, policy outcomes, findings, and deterministic evidence identifiers. It deliberately contains **no agent framework adapter, policy engine, network client, hosted control plane, or live tool execution**.

## Why this exists

Agent workflows are security-relevant sequences, not isolated model outputs. A tool call can look permitted in isolation while the ordered sequence of calls violates an approval boundary, crosses a data classification boundary, escalates capability, or creates an irreversible side effect. AgentProof Core gives later replay, policy, MCP, OpenTelemetry, SDK, and GitHub Action repositories a stable contract for describing those facts.

The contract is independent from OpenTelemetry, but a later `agentproof-otel` adapter can normalize evolving telemetry conventions without leaking framework-specific fields into the core model.

## Install

```bash
python -m pip install agentproof-core
```

During local development:

```bash
python -m pip install -e ".[dev]"
```

## Quickstart

```python
from datetime import datetime, timezone

from agentproof_core import (
    ActorKind,
    ActorRef,
    EventOutcome,
    SideEffect,
    ToolCall,
    ToolRef,
    WorkflowTrace,
)

trace = WorkflowTrace(
    trace_id="trace.checkout-refund-001",
    source="agentproof.fixture",
    recorded_at=datetime.now(timezone.utc),
    events=(
        ToolCall(
            event_id="event.read-ticket",
            sequence=1,
            timestamp=datetime.now(timezone.utc),
            actor=ActorRef(actor_id="agent.support", kind=ActorKind.AGENT),
            tool=ToolRef(server_id="support", name="get_ticket"),
            outcome=EventOutcome.SUCCEEDED,
            side_effect=SideEffect.READ,
        ),
    ),
)

print(trace.fingerprint())
```

Validate a JSON workflow trace with the offline CLI:

```bash
agentproof-core validate fixtures/safe-approval.trace.json
agentproof-core schema workflow-trace > workflow-trace.schema.json
```

## Contract guarantees

| Guarantee | Meaning |
|---|---|
| **Strict input** | Unknown fields are rejected. Contract consumers do not silently discard security-relevant data. |
| **Versioned documents** | Every trace and policy result declares `schema_version: "1.0"`. |
| **Ordered workflow** | Event sequences begin at `1`, remain contiguous, and parent events must precede children. |
| **UTC timestamps** | Naive timestamps are rejected; accepted timestamps are normalized to UTC. |
| **Deterministic IDs** | Evidence IDs derive from canonical UTF-8 JSON, SHA-256, a namespace, and no wall-clock inputs. |
| **Portable output** | Pydantic-generated JSON Schema artifacts use JSON Schema Draft 2020-12. |
| **Framework-neutral core** | No LangGraph, MCP SDK, OpenAI SDK, OpenTelemetry SDK, or network dependency is imported. |

## Repository boundaries

| This repository owns | This repository explicitly does not own |
|---|---|
| Trace, event, policy-result, and finding contracts | Policy-language parsing or evaluation |
| Contract validation and canonical evidence identity | Stateful replay or attack-path search |
| JSON Schema generation | MCP parsing or OpenTelemetry ingestion |
| A small offline validation CLI | Hosted storage, dashboards, agents, or credential management |

## Development

```bash
ruff check .
ruff format --check .
mypy
pytest
python scripts/generate_schemas.py --check
python -m build
twine check dist/*
```

Read [the contract specification](docs/contract.md), [compatibility policy](docs/compatibility.md), and [threat model](docs/threat-model.md) before implementing an adapter or consumer.

## Security

Do not submit real credentials, production traces, personal data, or live destructive tool calls as fixtures. Follow [SECURITY.md](SECURITY.md) for disclosure instructions.

## License

Licensed under the [Apache License 2.0](LICENSE).
