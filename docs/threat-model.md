# AgentProof Core Threat Model

## Security objective

The package protects workflow-security evidence integrity and interpretability. It does **not** execute tools, enforce runtime policy, authenticate users, store secrets, or replace a runtime authorization control plane.

| Threat | Core control | Residual boundary |
|---|---|---|
| Silent field loss hides context | `extra="forbid"` rejects unknown structured fields. | Extensions stay in JSON-validated metadata/attributes. |
| Timezone ambiguity changes order | Naive timestamps are rejected; accepted timestamps normalize to UTC. | Producers remain responsible for trustworthy clocks. |
| Cycles or ambiguous parent links | Ordered sequences and earlier-parent validation. | Replay semantics belong to `agentproof-replay`. |
| Identity changes with formatting | Canonical JSON and explicit identity inputs. | Consumers must pin the documented algorithm/version. |
| Secrets leak through fixtures | Documentation forbids real credentials/data. | Adapters and corpus maintainers add redaction/provenance controls. |
| Malicious JSON exhausts a consumer | Semantic validation only. | Callers apply file-size/process limits at their trust boundary. |

## Non-negotiable rules

1. Core remains network-free and never invokes an agent or external tool.
2. Tests are deterministic and offline; no cloud credentials or live services.
3. Stable IDs never include secrets, raw prompts, tool arguments, timestamps, or random values.
4. A policy `pass` is not proof of system safety; it records one deterministic policy result over one trace fingerprint.
