"""Small offline CLI for contract validation and schema export."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from agentproof_core.models import WorkflowTrace
from agentproof_core.schema import SCHEMAS, get_schema


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Trace file does not exist: {path}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Trace file is not valid JSON: {path}: {error.msg}") from error


def _validate(args: argparse.Namespace) -> int:
    try:
        trace = WorkflowTrace.model_validate(_read_json(Path(args.path)))
    except (ValidationError, ValueError) as error:
        print(f"INVALID: {error}", file=sys.stderr)
        return 2
    fingerprint = trace.fingerprint()
    message = " ".join(
        (
            f"VALID trace_id={trace.trace_id}",
            f"events={len(trace.events)}",
            f"fingerprint={fingerprint}",
        )
    )
    print(message)
    return 0


def _schema(args: argparse.Namespace) -> int:
    print(json.dumps(get_schema(args.name), ensure_ascii=False, indent=2, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agentproof-core")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser(
        "validate", help="Validate a workflow trace JSON document."
    )
    validate_parser.add_argument("path", help="Path to a workflow trace JSON file.")
    validate_parser.set_defaults(handler=_validate)
    schema_parser = subparsers.add_parser("schema", help="Print a public JSON Schema artifact.")
    schema_parser.add_argument("name", choices=sorted(SCHEMAS), help="Name of the schema to print.")
    schema_parser.set_defaults(handler=_schema)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process-style status code."""

    args = build_parser().parse_args(argv)
    handler = cast(Callable[[argparse.Namespace], int], args.handler)
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
