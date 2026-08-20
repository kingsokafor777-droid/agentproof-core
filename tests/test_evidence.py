from __future__ import annotations

import math

import pytest

from agentproof_core.evidence import canonical_json, derive_evidence_id, sha256_hexdigest


def test_canonical_json_is_key_order_independent_and_preserves_unicode() -> None:
    left = {"z": "安全", "a": [2, 1]}
    right = {"a": [2, 1], "z": "安全"}
    assert canonical_json(left) == '{"a":[2,1],"z":"安全"}'
    assert canonical_json(left) == canonical_json(right)
    assert sha256_hexdigest(left) == sha256_hexdigest(right)


def test_canonical_json_rejects_non_finite_and_non_json_values() -> None:
    with pytest.raises(ValueError, match="JSON-compatible"):
        canonical_json({"bad": math.nan})
    with pytest.raises(ValueError, match="JSON-compatible"):
        canonical_json({"bad": {1, 2}})


@pytest.mark.parametrize("namespace", ["", " ", "policy/result", "policy result"])
def test_evidence_namespace_must_be_stable_and_safe(namespace: str) -> None:
    with pytest.raises(ValueError, match="namespace"):
        derive_evidence_id(namespace, {"key": "value"})


def test_evidence_id_is_deterministic_and_namespaced() -> None:
    payload = {"trace_id": "trace.1", "events": ["event.1"]}
    expected = derive_evidence_id("finding", payload)
    assert expected == derive_evidence_id(
        " FINDING ", {"events": ["event.1"], "trace_id": "trace.1"}
    )
    assert expected.startswith("apf-finding-")
    assert len(expected.rsplit("-", maxsplit=1)[1]) == 64
