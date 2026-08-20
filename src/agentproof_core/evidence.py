"""Canonical serialization and stable evidence identity primitives."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Final

EVIDENCE_ID_PREFIX: Final[str] = "apf"


def canonical_json(value: Any) -> str:
    """Serialize JSON-compatible data in the documented cross-language form."""

    try:
        return json.dumps(
            value, allow_nan=False, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        )
    except (TypeError, ValueError) as error:
        raise ValueError("Evidence identity payload must be JSON-compatible and finite.") from error


def sha256_hexdigest(value: Any) -> str:
    """Return the SHA-256 digest of a canonical JSON payload."""

    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def derive_evidence_id(namespace: str, payload: Any) -> str:
    """Return a stable, namespaced evidence identifier without wall-clock inputs."""

    normalized_namespace = namespace.strip().lower()
    if not normalized_namespace or not normalized_namespace.replace("-", "").isalnum():
        raise ValueError(
            "Evidence namespace must be non-empty alphanumeric text with optional hyphens."
        )
    return f"{EVIDENCE_ID_PREFIX}-{normalized_namespace}-{sha256_hexdigest(payload)}"
