from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentproof_core.cli import main
from agentproof_core.schema import get_schema

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures" / "safe-approval.trace.json"


def test_public_schemas_are_strict_and_have_expected_roots() -> None:
    trace_schema = get_schema("workflow-trace")
    result_schema = get_schema("policy-result")
    assert trace_schema["title"] == "WorkflowTrace"
    assert result_schema["title"] == "PolicyResult"
    assert trace_schema["properties"]["schema_version"]["const"] == "1.0"
    with pytest.raises(ValueError, match="Unknown schema"):
        get_schema("nope")


def test_schema_artifacts_match_generator() -> None:
    for name in ("workflow-trace", "policy-result"):
        generated = get_schema(name)
        checked_in = json.loads(
            (ROOT / "schemas" / "v1" / f"{name}.schema.json").read_text(encoding="utf-8")
        )
        assert checked_in == generated


def test_cli_validates_fixture_and_prints_schema(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", str(FIXTURE)]) == 0
    assert "VALID trace_id=trace.safe-approval-001 events=2" in capsys.readouterr().out
    assert main(["schema", "workflow-trace"]) == 0
    assert '"title": "WorkflowTrace"' in capsys.readouterr().out


def test_cli_rejects_invalid_and_missing_documents(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    invalid = tmp_path / "invalid.json"
    invalid.write_text("{not json", encoding="utf-8")
    assert main(["validate", str(invalid)]) == 2
    assert "INVALID: Trace file is not valid JSON" in capsys.readouterr().err
    assert main(["validate", str(tmp_path / "missing.json")]) == 2
    assert "does not exist" in capsys.readouterr().err
