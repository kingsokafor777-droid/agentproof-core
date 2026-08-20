# Compatibility and Versioning Policy

AgentProof Core follows semantic versioning. Contract artifacts use their own declared `schema_version`, starting with `1.0`.

| Change | Package version | Contract behavior |
|---|---|---|
| Documentation, test, or implementation fix preserving accepted/produced documents | Patch | Existing `1.0` documents remain valid. |
| Additive optional field with explicit migration behavior | Minor | A new schema version may be introduced; `1.0` remains available. |
| Tightened constraint, removed/renamed field, changed evidence identity, or altered decision semantics | Major | A new schema version and migration note are required. |

1. Released schema artifacts are immutable.
2. Evidence-ID algorithm inputs are release-critical.
3. Producers declare `schema_version`; consumers reject unsupported versions.
4. Adapter repositories may evolve independently but may not alter core approval, side-effect, ordering, policy decision, or finding identity semantics.
5. Golden fixtures in downstream repositories pin contract version and validate in CI.
