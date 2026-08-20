# AgentProof Core Contract Specification

## Scope

Version `1.0` defines two JSON documents. A **WorkflowTrace** records ordered tool-call observations or synthetic fixtures. A **PolicyResult** records the deterministic outcome of a policy evaluation over one exact trace fingerprint. The core package does not decide policy; it makes policy inputs and outputs unambiguous.

## WorkflowTrace

| Field | Rule |
|---|---|
| `schema_version` | Required literal `"1.0"`. |
| `trace_id` | Stable opaque identifier, never a secret. |
| `source` | Stable source identifier such as `agentproof.fixture` or a future adapter name. |
| `recorded_at` | Offset-aware timestamp normalized to UTC. |
| `events` | Non-empty, contiguous input-ordered list with sequences beginning at `1`. |
| `metadata` | Finite JSON-compatible extension object only. |

Each **ToolCall** records an actor, server-qualified tool, outcome, side effect, capability request, optional parent event, approval state, data labels, and JSON-compatible attributes. A parent must reference an earlier event; forward references and cycles are rejected by construction.

## PolicyResult

| Decision | Required / prohibited fields |
|---|---|
| `pass` | Must not contain findings or `error_code`. |
| `fail` | Must contain at least one finding; each finding binds to the result trace and policy. |
| `error` | Must include a stable `error_code`. |
| `not_applicable` | Must not contain findings or `error_code`. |

## Deterministic evidence identity

Identity derives from `schema_version`, `trace_id`, `policy_id`, `policy_version`, `rule_id`, and ordered `event_ids`. The payload is canonical UTF-8 JSON with sorted keys, compact separators, preserved Unicode, and no non-finite numbers. SHA-256 output is emitted as `apf-evidence-<digest>` or `apf-finding-<digest>`. Presentation text, timestamps, severity, and remediation do not affect identity.

## Extension rule

Core documents reject unknown structured fields. Forward-compatible data belongs in `metadata` or `attributes` until a later contract release ratifies it. Consumers must not infer security semantics from arbitrary extension fields.

## OpenTelemetry boundary

OpenTelemetry GenAI agent semantics are evolving. `agentproof-core` neither imports nor mirrors them. A future adapter translates relevant agent/tool spans into `WorkflowTrace` while preserving source mapping in metadata.
