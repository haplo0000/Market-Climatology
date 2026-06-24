"""Run stabilization snapshot quality audit."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "validation_artifacts" / "stabilization"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.stabilization.snapshot_quality_audit import run_audit


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    result = run_audit(ROOT / "data" / "umsm.sqlite")
    path = OUT / "snapshot_quality.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {path}")
    print(f"Status: {result['health_status']}")
    print(f"Episodes covered: {result['episodes_covered']}/{result['episodes_total']}")


if __name__ == "__main__":
    main()
