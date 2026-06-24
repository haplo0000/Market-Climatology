"""Run Phase 2E E2 analyses (WP2 overlap, WP3 crisis, WP4 L5) and write JSON artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "validation_artifacts" / "e2"
E1 = ROOT / "docs" / "validation_artifacts" / "e1"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validation.e2_crisis import run as run_crisis
from scripts.validation.e2_l5 import run as run_l5
from scripts.validation.e2_overlap import run as run_overlap


def _load_e1_independence() -> dict | None:
    p = E1 / "independence.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    db = ROOT / "data" / "umsm.sqlite"
    e1 = _load_e1_independence()

    overlap = run_overlap(db, e1)
    crisis = run_crisis(db)
    l5 = run_l5(db, e1)

    (OUT / "overlap.json").write_text(json.dumps(overlap, indent=2), encoding="utf-8")
    (OUT / "crisis.json").write_text(json.dumps(crisis, indent=2), encoding="utf-8")
    (OUT / "l5.json").write_text(json.dumps(l5, indent=2), encoding="utf-8")

    print(f"Wrote {OUT / 'overlap.json'}")
    print(f"Wrote {OUT / 'crisis.json'}")
    print(f"Wrote {OUT / 'l5.json'}")
    print(f"G2={overlap['verdict_g2']} G3={crisis['verdict_g3']} G4={l5['verdict_g4']}")


if __name__ == "__main__":
    main()
