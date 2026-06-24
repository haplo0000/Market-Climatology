"""Phase 2E E2 — WP4 L5 validation. Measure only."""

from __future__ import annotations

import ast
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validation.e2_common import load_aligned_layer_data, load_polarity_maps, phase_to_polarity
from umsm.config import load_layers_config
from umsm.layers.l5 import (
    _agreement_score,
    _dissent_pairs,
    _redundancy_flags,
    _resolve_phase,
    _transition_summary,
    estimate_l5,
)

L5_PHASE_ENCODE = {
    "fragmented": 0,
    "mixed": 1,
    "aligned": 2,
    "redundant": 3,
    "transitioning": 4,
}
L6_DOMINANCE_PP = 20.0


def _agreement_exclude_neutral(
    layers: dict,
    maps: dict,
    min_conf: float,
) -> tuple[float, int, dict[str, int]]:
    """S3: exclude neutral (0) polarities from vote entirely."""
    signed_sum = 0.0
    weight_sum = 0.0
    polarities: dict[str, int] = {}
    for code, st in layers.items():
        if not st:
            continue
        conf = float(st.get("confidence") or 0.0)
        if conf < min_conf:
            continue
        pol = phase_to_polarity(code, st.get("phase"), maps)
        if pol is None or pol == 0:
            continue
        polarities[code] = pol
        signed_sum += pol * conf
        weight_sum += conf
    if weight_sum <= 0:
        return 0.0, 0, polarities
    coherence = abs(signed_sum) / weight_sum
    non_neutral = list(polarities.values())
    if not non_neutral:
        agreement_count = 0
    else:
        modal = max(set(non_neutral), key=non_neutral.count)
        agreement_count = sum(1 for p in non_neutral if p == modal)
    return coherence, agreement_count, polarities


def _offline_phase(
    layers: dict,
    maps: dict,
    rules: dict,
    min_conf: float,
    exclude: set[str] | None = None,
    neutral_mode: str = "half",
) -> str:
    filtered = {k: v for k, v in layers.items() if exclude is None or k not in exclude}
    transition = _transition_summary(filtered, None, None)
    if neutral_mode == "exclude":
        coherence, _, polarities = _agreement_exclude_neutral(filtered, maps, min_conf)
    else:
        coherence, _, polarities = _agreement_score(filtered, maps, min_conf)
    dissent_pairs = _dissent_pairs(polarities, filtered, min_conf)
    tension = (
        sum(p["dissent_strength"] for p in dissent_pairs) / len(dissent_pairs)
        if dissent_pairs
        else 0.0
    )
    l5_cfg = load_layers_config()["l5"]
    redundancy_flags = _redundancy_flags(
        polarities, filtered, l5_cfg.get("redundancy_pairs", []), min_conf
    )
    return _resolve_phase(coherence, tension, transition, redundancy_flags, rules)


def _phase_shares(phases: list[str]) -> dict[str, float]:
    c = Counter(phases)
    n = len(phases) or 1
    return {k: round(v / n, 4) for k, v in sorted(c.items())}


def _check_l5_source_no_observations() -> bool:
    src = (ROOT / "umsm" / "layers" / "l5.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and node.func.attr in (
                "execute",
                "fetchone",
                "fetchall",
            ):
                return False
        if isinstance(node, ast.Name) and node.id == "observations":
            return False
    return "observations" not in src.lower() or "never reads observations" in src.lower()


def run(db_path: Path, e1_independence: dict | None = None) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        dates, data = load_aligned_layer_data(conn)
        by_date = data["by_date"]
        maps = data["maps"]
        l5_cfg = load_layers_config()["l5"]
        rules = l5_cfg["rules"]
        min_conf = float(l5_cfg.get("min_confidence_for_vote", 0.35))

        # Distribution audit
        phases: list[str] = []
        coherences: list[float] = []
        confidences: list[float] = []
        l36_dissent = 0
        l5_n = 0

        for d in dates:
            st = by_date[d].get("L5", {}).get("state_data", {})
            if not st:
                continue
            l5_n += 1
            ph = st.get("phase")
            if ph:
                phases.append(ph)
            if st.get("cross_layer_coherence") is not None:
                coherences.append(float(st["cross_layer_coherence"]))
            conf_row = by_date[d].get("L5", {})
            if conf_row.get("confidence") is not None:
                confidences.append(float(conf_row["confidence"]))
            pairs = {p.get("pair") for p in st.get("dissent_pairs", [])}
            if "L3-L6" in pairs:
                l36_dissent += 1

        last365 = dates[-252:] if len(dates) >= 252 else dates
        coh_365 = [
            float(by_date[d]["L5"]["state_data"]["cross_layer_coherence"])
            for d in last365
            if by_date[d].get("L5", {}).get("state_data", {}).get("cross_layer_coherence") is not None
        ]
        l36_365 = sum(
            1
            for d in last365
            if "L3-L6"
            in {
                p.get("pair")
                for p in by_date[d].get("L5", {}).get("state_data", {}).get("dissent_pairs", [])
            }
        )

        phase_shares = _phase_shares(phases)

        # L5-1 rule_l5a
        l5_rows = conn.execute(
            "SELECT state_data FROM layer_states WHERE layer_code='L5'"
        ).fetchall()
        rule_ok = 0
        for r in l5_rows:
            sd = json.loads(r[0])
            if sd.get("rule_l5a") == "layer_states_only":
                rule_ok += 1
        l5_1 = rule_ok == len(l5_rows) and len(l5_rows) > 0

        # L5-2 source audit
        l5_2 = _check_l5_source_no_observations()

        # L5-3 dissent_map parity on sample snapshots
        sample_dates = [
            dates[0],
            dates[len(dates) // 4],
            dates[len(dates) // 2],
            dates[3 * len(dates) // 4],
            dates[-1],
        ]
        dissent_parity = []
        for sd in sample_dates:
            snap = conn.execute(
                "SELECT dissent_map, layer_states FROM system_snapshots WHERE snapshot_date=?",
                (sd,),
            ).fetchone()
            if not snap:
                continue
            dm = json.loads(snap[0])
            layers = json.loads(snap[1])
            l5_sd = next((json.loads(l["state_data"]) if isinstance(l.get("state_data"), str) else l.get("state_data") for l in layers if l["layer_code"] == "L5"), None)
            if l5_sd is None:
                for l in layers:
                    if l["layer_code"] == "L5":
                        l5_sd = l.get("state_data") or {}
                        break
            dp = (l5_sd or {}).get("dissent_pairs", [])
            dissent_parity.append(
                {
                    "date": sd,
                    "dissent_map_len": len(dm),
                    "dissent_pairs_len": len(dp),
                    "match": len(dm) == len(dp),
                }
            )
        l5_3 = all(p["match"] for p in dissent_parity) if dissent_parity else False

        # L5-4 correlation L5 phase vs L6 polarity
        l5_enc: list[float] = []
        l6_pol: list[float] = []
        for d in dates:
            l5p = by_date[d].get("L5", {}).get("state_data", {}).get("phase")
            l6p = by_date[d].get("L6", {}).get("phase")
            if l5p in L5_PHASE_ENCODE:
                lp = phase_to_polarity("L6", l6p, maps)
                if lp is not None:
                    l5_enc.append(float(L5_PHASE_ENCODE[l5p]))
                    l6_pol.append(float(lp))
        corr_l5_l6 = float(np.corrcoef(l5_enc, l6_pol)[0, 1]) if len(l5_enc) > 2 else None
        l5_4 = corr_l5_l6 is None or abs(corr_l5_l6) <= 0.9

        # L5-5 redundancy flags when L2-L4 same polarity high conf
        kappa_l24 = (e1_independence or {}).get("kappa_matrix", {}).get("L2-L4")
        l24_flag_days = 0
        l24_same_high = 0
        for d in dates:
            l2 = by_date[d].get("L2", {})
            l4 = by_date[d].get("L4", {})
            p2 = phase_to_polarity("L2", l2.get("phase"), maps)
            p4 = phase_to_polarity("L4", l4.get("phase"), maps)
            c2 = float(l2.get("confidence") or 0)
            c4 = float(l4.get("confidence") or 0)
            if p2 is not None and p4 is not None and p2 == p4 and c2 >= min_conf and c4 >= min_conf:
                l24_same_high += 1
                flags = by_date[d].get("L5", {}).get("state_data", {}).get("redundancy_flags", [])
                if any(f.get("pair") == "L2-L4" for f in flags):
                    l24_flag_days += 1
        l5_5 = l24_same_high == 0 or l24_flag_days == l24_same_high

        meta_checks = {
            "L5-1_rule_l5a": l5_1,
            "L5-2_no_observations": l5_2,
            "L5-3_dissent_map_parity": l5_3,
            "L5-4_not_l6_proxy": l5_4,
            "L5-5_redundancy_flags_l24": l5_5,
        }
        meta_all_pass = all(meta_checks.values())

        # Sensitivity S1/S2/S3
        baseline_phases: list[str] = []
        s1_phases: list[str] = []
        s2_phases: list[str] = []
        s3_phases: list[str] = []
        baseline_coh: list[float] = []
        s1_coh: list[float] = []
        s2_coh: list[float] = []
        s3_coh: list[float] = []

        for d in dates:
            upstream = {
                code: {
                    "phase": by_date[d][code]["phase"],
                    "confidence": by_date[d][code]["confidence"],
                    "staleness_hours": by_date[d][code]["staleness_hours"],
                }
                for code in ("L1", "L2", "L3", "L4", "L6")
                if code in by_date[d]
            }
            if len(upstream) < 3:
                continue
            prod = estimate_l5(None, d, load_layers_config(), upstream_states=upstream)
            baseline_phases.append(prod["phase"])
            baseline_coh.append(float(prod["cross_layer_coherence"]))

            s1_phases.append(_offline_phase(upstream, maps, rules, min_conf, exclude={"L6"}))
            s2_phases.append(_offline_phase(upstream, maps, rules, min_conf, exclude={"L3"}))
            s3_phases.append(
                _offline_phase(upstream, maps, rules, min_conf, neutral_mode="exclude")
            )

            if "L6" in upstream:
                f1 = {k: v for k, v in upstream.items() if k != "L6"}
                c1, _, _ = _agreement_score(f1, maps, min_conf)
                s1_coh.append(c1)
            if "L3" in upstream:
                f2 = {k: v for k, v in upstream.items() if k != "L3"}
                c2, _, _ = _agreement_score(f2, maps, min_conf)
                s2_coh.append(c2)
            c3, _, _ = _agreement_exclude_neutral(upstream, maps, min_conf)
            s3_coh.append(c3)

        baseline_shares = _phase_shares(baseline_phases)
        s1_shares = _phase_shares(s1_phases)
        s2_shares = _phase_shares(s2_phases)
        s3_shares = _phase_shares(s3_phases)

        frag_base = baseline_shares.get("fragmented", 0.0) * 100
        frag_s1 = s1_shares.get("fragmented", 0.0) * 100
        frag_delta_s1 = frag_base - frag_s1
        s1_l6_dominance = frag_delta_s1 > L6_DOMINANCE_PP

        aligned_share = phase_shares.get("aligned", 0.0)
        mean_coh_365 = float(np.mean(coh_365)) if coh_365 else None
        conditional_aligned = aligned_share < 0.05 and (mean_coh_365 or 0) < 0.35

        if not meta_all_pass or (corr_l5_l6 is not None and abs(corr_l5_l6) > 0.9):
            verdict = "FAIL"
        elif s1_l6_dominance or conditional_aligned:
            verdict = "CONDITIONAL"
        else:
            verdict = "PASS"

        return {
            "n_l5_rows": l5_n,
            "distribution": {
                "phase_shares": phase_shares,
                "mean_cross_layer_coherence_full": round(float(np.mean(coherences)), 4)
                if coherences
                else None,
                "mean_cross_layer_coherence_365d": round(mean_coh_365, 4) if mean_coh_365 else None,
                "mean_confidence": round(float(np.mean(confidences)), 4) if confidences else None,
                "l3_l6_dissent_rate_full": round(l36_dissent / l5_n, 4) if l5_n else None,
                "l3_l6_dissent_rate_365d": round(l36_365 / len(last365), 4) if last365 else None,
            },
            "meta_checks": meta_checks,
            "meta_all_pass": meta_all_pass,
            "l5_l6_correlation": round(corr_l5_l6, 4) if corr_l5_l6 is not None else None,
            "l24_redundancy": {
                "same_polarity_high_conf_days": l24_same_high,
                "flagged_days": l24_flag_days,
                "kappa_l2_l4": kappa_l24,
            },
            "dissent_map_parity_samples": dissent_parity,
            "sensitivity": {
                "baseline_phase_shares": baseline_shares,
                "S1_no_l6_phase_shares": s1_shares,
                "S2_no_l3_phase_shares": s2_shares,
                "S3_neutral_exclude_phase_shares": s3_shares,
                "fragmented_pct_baseline": round(frag_base, 2),
                "fragmented_pct_s1": round(frag_s1, 2),
                "fragmented_delta_pp_s1": round(frag_delta_s1, 2),
                "s1_l6_dominance": s1_l6_dominance,
                "mean_coherence_baseline": round(float(np.mean(baseline_coh)), 4)
                if baseline_coh
                else None,
                "mean_coherence_s1": round(float(np.mean(s1_coh)), 4) if s1_coh else None,
                "mean_coherence_s2": round(float(np.mean(s2_coh)), 4) if s2_coh else None,
                "mean_coherence_s3": round(float(np.mean(s3_coh)), 4) if s3_coh else None,
            },
            "verdict_g4": verdict,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    import json

    print(json.dumps(run(ROOT / "data" / "umsm.sqlite"), indent=2))
