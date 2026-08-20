# Contributing to AgentProof Core

## Contract-first workflow

Open an issue or discussion before changing public models, JSON Schema, evidence identity, or decision semantics. Every contract change must state compatibility impact, add a golden test, regenerate schema artifacts, and update `docs/compatibility.md` when applicable.

## Local checks

```bash
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy
pytest
python scripts/generate_schemas.py --check
```

Do not add framework SDKs, network access, real traces, credentials, or policy-language execution to this repository. Those belong in later AgentProof repositories.
