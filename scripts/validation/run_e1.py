"""Run Phase 2E E1 analyses and write JSON artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "validation_artifacts" / "e1"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validation.e1_independence import run as run_independence
from scripts.validation.e1_mve_parity import run as run_parity


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    indep = run_independence(ROOT / "data" / "umsm.sqlite")
    parity = run_parity(ROOT / "data" / "umsm.sqlite", ROOT / "mve" / "data" / "mve.sqlite")

    # JSON-serializable
    indep_out = {
        k: (v if not isinstance(v, dict) else {kk: (vv if vv is None else float(vv) if isinstance(vv, (int, float)) else vv) for kk, vv in v.items()})
        for k, v in indep.items()
        if k != "redundancy_flags"
    }
    indep_out["kappa_matrix"] = {k: v for k, v in indep["kappa_matrix"].items()}
    indep_out["rho_matrix"] = {k: v for k, v in indep["rho_matrix"].items()}
    indep_out["agreement_matrix"] = {k: v for k, v in indep["agreement_matrix"].items()}
    indep_out["redundancy_flags"] = indep["redundancy_flags"]

    (OUT / "independence.json").write_text(json.dumps(indep_out, indent=2), encoding="utf-8")
    (OUT / "parity.json").write_text(json.dumps(parity, indent=2), encoding="utf-8")
    print(f"Wrote {OUT / 'independence.json'}")
    print(f"Wrote {OUT / 'parity.json'}")
    print(f"G1={indep['verdict_g1']} G5={parity['verdict_g5']}")


if __name__ == "__main__":
    main()
