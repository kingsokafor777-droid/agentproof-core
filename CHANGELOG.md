# Changelog

All notable changes to AgentProof Core will be documented in this file.

## [0.1.0] - Unreleased

### Added

- Strict version `1.0` contracts for workflow traces, tool calls, approvals, policy results, and findings.
- Stable SHA-256 evidence and finding identity derivation from canonical JSON.
- Checked-in JSON Schema artifacts and an offline validation/schema-export CLI.
- Framework-neutral documentation, compatibility policy, threat model, deterministic test suite, and immutable-pinned CI.

### Security

- Explicitly network-free core package with no runtime tool execution.
- Naive timestamps, unknown fields, non-finite JSON, ambiguous event order, invalid approval evidence, and inconsistent policy results are rejected.
