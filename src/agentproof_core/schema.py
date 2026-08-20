"""Machine-readable schema export for versioned AgentProof Core contracts."""

from __future__ import annotations

from typing import Any, Final

from agentproof_core.models import PolicyResult, WorkflowTrace

SCHEMAS: Final[dict[str, type[PolicyResult] | type[WorkflowTrace]]] = {
    "workflow-trace": WorkflowTrace,
    "policy-result": PolicyResult,
}


def get_schema(name: str) -> dict[str, Any]:
    """Return a Draft 2020-12 JSON Schema for the named public contract."""

    try:
        model = SCHEMAS[name]
    except KeyError as error:
        raise ValueError(
            f"Unknown schema {name!r}. Supported schemas: {', '.join(sorted(SCHEMAS))}."
        ) from error
    return model.model_json_schema()
