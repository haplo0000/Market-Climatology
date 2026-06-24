"""Phase 2E E2 — WP2 Layer overlap analysis. Measure only."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validation.e2_common import cohen_kappa, load_aligned_layer_data, tcu_only_polarity

KAPPA_HIGH = 0.60
KAPPA_FAIL = 0.85
COUNTERFACTUAL_KAPPA = 0.50
DISSENT_HIGH = 0.70  # pre-registered from full review baseline ~0.90


def run(db_path: Path, e1_independence: dict | None = None) -> dict:
    conn = sqlite3.connect(db_path)
    try:
        dates, data = load_aligned_layer_data(conn)
        n = len(dates)
        by_date = data["by_date"]

        # Co-occurrence counts
        l2_exp_l4_strong = 0
        l2_slow_l6_up = 0
        l1_exp_l6_up = 0
        l2_exp_l4_strong_denom = 0

        for d in dates:
            st = by_date[d]
            l2p = st.get("L2", {}).get("phase")
            l4p = st.get("L4", {}).get("phase")
            l6p = st.get("L6", {}).get("phase")
            l1p = st.get("L1", {}).get("phase")
            if l2p == "expansion":
                l2_exp_l4_strong_denom += 1
                if l4p in ("strong", "exceptional"):
                    l2_exp_l4_strong += 1
            if l2p == "slowdown" and l6p == "uptrend":
                l2_slow_l6_up += 1
            if l1p == "expansion" and l6p == "uptrend":
                l1_exp_l6_up += 1

        l36_dissent_days = 0
        l5_rows = 0
        for d in dates:
            l5 = by_date[d].get("L5", {}).get("state_data", {})
            if not l5:
                continue
            l5_rows += 1
            pairs = {p.get("pair") for p in l5.get("dissent_pairs", [])}
            if "L3-L6" in pairs:
                l36_dissent_days += 1

        l36_dissent_rate = l36_dissent_days / l5_rows if l5_rows else 0.0

        # Last 365d dissent
        last365 = dates[-252:] if len(dates) >= 252 else dates
        l36_365 = sum(
            1
            for d in last365
            if "L3-L6"
            in {p.get("pair") for p in by_date[d].get("L5", {}).get("state_data", {}).get("dissent_pairs", [])}
        )
        l36_dissent_rate_365 = l36_365 / len(last365) if last365 else 0.0

        kappa_l24 = None
        kappa_l36 = None
        agree_l36 = None
        if e1_independence:
            kappa_l24 = e1_independence["kappa_matrix"].get("L2-L4")
            kappa_l36 = e1_independence["kappa_matrix"].get("L3-L6")
            agree_l36 = e1_independence["agreement_matrix"].get("L3-L6")

        # INDPRO counterfactual: L4 polarity from TCU only vs L2
        l2_pol = data["L2_polarity"]
        l4_tcu = tcu_only_polarity(conn, dates)
        kappa_l24_tcu_only = cohen_kappa(l2_pol, l4_tcu)
        l4_full = data["L4_polarity"]
        kappa_l24_full = cohen_kappa(l2_pol, l4_full)

        # G2 verdict
        l36_high_kappa = kappa_l36 is not None and kappa_l36 > KAPPA_HIGH
        l36_high_agree = agree_l36 is not None and agree_l36 > 0.55

        if l36_high_kappa and l36_high_agree:
            verdict = "FAIL"
        elif kappa_l24 is not None and kappa_l24 > KAPPA_FAIL:
            verdict = "FAIL"
        elif (
            kappa_l24 is not None
            and kappa_l24 > KAPPA_HIGH
            and kappa_l24_tcu_only is not None
            and kappa_l24_tcu_only > COUNTERFACTUAL_KAPPA
        ):
            verdict = "CONDITIONAL"
        else:
            verdict = "PASS"

        return {
            "n_dates": n,
            "co_occurrence": {
                "l2_expansion_l4_strong_or_exceptional": {
                    "count": l2_exp_l4_strong,
                    "denom_l2_expansion_days": l2_exp_l4_strong_denom,
                    "rate": l2_exp_l4_strong / l2_exp_l4_strong_denom
                    if l2_exp_l4_strong_denom
                    else None,
                },
                "l2_slowdown_and_l6_uptrend": l2_slow_l6_up,
                "l1_expansion_and_l6_uptrend": l1_exp_l6_up,
            },
            "l3_l6_dissent_rate_full": round(l36_dissent_rate, 4),
            "l3_l6_dissent_rate_365d": round(l36_dissent_rate_365, 4),
            "kappa_l2_l4": kappa_l24,
            "kappa_l3_l6": kappa_l36,
            "agreement_l3_l6": agree_l36,
            "indprod_counterfactual": {
                "kappa_l2_l4_full_l4": kappa_l24_full,
                "kappa_l2_l4_tcu_only": kappa_l24_tcu_only,
                "hypothesis_indprod_only_overlap": (
                    kappa_l24_tcu_only is not None
                    and kappa_l24_tcu_only <= COUNTERFACTUAL_KAPPA
                ),
            },
            "verdict_g2": verdict,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    import json
    from scripts.validation.e1_independence import run as run_e1

    e1 = run_e1(ROOT / "data" / "umsm.sqlite")
    print(json.dumps(run(ROOT / "data" / "umsm.sqlite", e1), indent=2))
