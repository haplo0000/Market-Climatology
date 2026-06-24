"""Run P3-E1 and write JSON artifact."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "validation_artifacts" / "p3"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.skill.p3_e1_credit_to_macro import run


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    result = run(ROOT / "data" / "umsm.sqlite")
    path = OUT / "p3_e1_credit_to_macro.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {path}")
    print(f"Verdict: {result['verdict']}")


if __name__ == "__main__":
    main()
