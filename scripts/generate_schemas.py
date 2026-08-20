"""Generate or verify checked-in AgentProof Core JSON Schema artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agentproof_core.schema import SCHEMAS, get_schema

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas" / "v1"


def rendered_schema(name: str) -> str:
    return json.dumps(get_schema(name), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check", action="store_true", help="Fail when generated artifacts are stale."
    )
    args = parser.parse_args()
    stale: list[Path] = []
    for name in sorted(SCHEMAS):
        target = SCHEMA_DIR / f"{name}.schema.json"
        expected = rendered_schema(name)
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != expected:
                stale.append(target)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(expected, encoding="utf-8")
            print(target.relative_to(ROOT))
    if stale:
        for target in stale:
            print(f"Stale schema artifact: {target.relative_to(ROOT)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
