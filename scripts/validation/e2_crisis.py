"""Phase 2E E2 — WP3 Historical crisis reviews. Measure only."""

from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EPISODES: list[dict[str, Any]] = [
    {
        "id": "E1",
        "name": "GFC / Lehman",
        "anchors": ["2008-09-15", "2008-10-10"],
        "window_days": 30,
        "primary": "Credit stress + macro weakness; L6 stress",
    },
    {
        "id": "E2",
        "name": "2011 US downgrade",
        "anchors": ["2011-08-08"],
        "window_days": 30,
        "primary": "Risk-off; L6 not sustained uptrend",
    },
    {
        "id": "E3",
        "name": "2015 China/oil scare",
        "anchors": ["2015-08-24"],
        "window_days": 30,
        "primary": "Sentiment stress; L6 breakdown",
    },
    {
        "id": "E4",
        "name": "2018 Q4 Fed scare",
        "anchors": ["2018-12-24"],
        "window_days": 30,
        "primary": "L6 downtrend",
    },
    {
        "id": "E5",
        "name": "COVID crash",
        "anchors": ["2020-03-16", "2020-03-23"],
        "window_days": 30,
        "primary": "Macro shock; L5 transitions",
    },
    {
        "id": "E6",
        "name": "2022 inflation shock",
        "anchors": ["2022-06-16"],
        "window_days": 60,
        "primary": "L2 slowdown vs L6",
    },
    {
        "id": "E7",
        "name": "SVB / bank stress",
        "anchors": ["2023-03-10"],
        "window_days": 14,
        "primary": "L1 credit stress signal",
    },
    {
        "id": "E8",
        "name": "Latest sanity",
        "anchors": ["2026-06-24"],
        "window_days": 0,
        "primary": "Fear vs uptrend split",
    },
]


def _parse_date(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d")


def _nearest_date(dates: list[str], target: str) -> str | None:
    if target in dates:
        return target
    if not dates:
        return None
    td = _parse_date(target)
    best = min(dates, key=lambda d: abs((_parse_date(d) - td).days))
    return best


def _window_dates(dates: list[str], anchor: str, window: int) -> list[str]:
    if window == 0:
        d = _nearest_date(dates, anchor)
        return [d] if d else []
    td = _parse_date(anchor)
    lo = (td - timedelta(days=window)).strftime("%Y-%m-%d")
    hi = (td + timedelta(days=window)).strftime("%Y-%m-%d")
    return [d for d in dates if lo <= d <= hi]


def _load_snapshot(conn: sqlite3.Connection, as_of: str) -> dict | None:
    row = conn.execute(
        "SELECT layer_states, interaction_graph FROM system_snapshots WHERE snapshot_date = ?",
        (as_of,),
    ).fetchone()
    if not row:
        return None
    layers = json.loads(row[0])
    ig = json.loads(row[1])
    out = {"layers": {}, "regime": ig.get("regime_code"), "regime_confidence": ig.get("regime_confidence")}
    for layer in layers:
        code = layer["layer_code"]
        sd = layer.get("state_data") or {}
        out["layers"][code] = {
            "phase": layer.get("phase"),
            "confidence": layer.get("confidence"),
            "dissent_pairs": sd.get("dissent_pairs"),
            "coherence": sd.get("cross_layer_coherence"),
            "l5_phase": sd.get("phase") if code == "L5" else None,
        }
    return out


def _rate_layer(layer: str, phase: str | None, episode_id: str) -> str:
    """Pre-registered measurement heuristics — not layer logic changes."""
    if phase is None:
        return "Mixed"

    if episode_id == "E1":
        if layer == "L1":
            return {"contraction": "Plausible", "late_cycle": "Mixed", "expansion": "Implausible"}.get(
                phase, "Mixed"
            )
        if layer == "L2":
            return "Plausible" if phase in ("slowdown", "contraction") else "Mixed"
        if layer == "L3":
            return "Plausible" if phase in ("fear", "caution") else "Mixed"
        if layer == "L4":
            return "Plausible" if phase in ("deteriorating", "weak") else "Mixed"
        if layer == "L6":
            return "Plausible" if phase == "downtrend" else "Mixed"
        if layer == "L5":
            return "Plausible" if phase in ("fragmented", "mixed", "transitioning") else "Mixed"

    if episode_id == "E2":
        if layer == "L6":
            return "Plausible" if phase in ("range", "downtrend") else "Mixed"
        if layer == "L1":
            return "Plausible" if phase in ("late_cycle", "contraction") else "Mixed"
        return "Mixed"

    if episode_id == "E3":
        if layer == "L3":
            return "Plausible" if phase in ("fear", "caution") else "Mixed"
        if layer == "L6":
            return "Plausible" if phase in ("downtrend", "range") else "Implausible"
        return "Mixed"

    if episode_id == "E4":
        if layer == "L6":
            return "Plausible" if phase == "downtrend" else "Mixed"
        return "Mixed"

    if episode_id == "E5":
        if layer == "L2":
            return "Plausible" if phase in ("slowdown", "contraction") else "Mixed"
        if layer == "L6":
            return "Plausible" if phase in ("downtrend", "range") else "Mixed"
        if layer == "L5":
            return "Plausible" if phase == "transitioning" else "Mixed"
        return "Mixed"

    if episode_id == "E6":
        if layer == "L2":
            return "Plausible" if phase == "slowdown" else "Mixed"
        if layer == "L6":
            return "Mixed"  # slowdown vs price ambiguous
        return "Mixed"

    if episode_id == "E7":
        if layer == "L1":
            return "Plausible" if phase in ("late_cycle", "contraction") else "Mixed"
        return "Mixed"

    if episode_id == "E8":
        if layer == "L3":
            return "Plausible" if phase == "fear" else "Mixed"
        if layer == "L6":
            return "Plausible" if phase == "uptrend" else "Mixed"
        if layer == "L5":
            return "Plausible" if phase == "fragmented" else "Mixed"
        return "Mixed"

    return "Mixed"


def _rate_episode_system(phases: dict[str, str | None], episode_id: str, l5_sd: dict) -> str:
    layer_ratings = {ly: _rate_layer(ly, phases.get(ly), episode_id) for ly in ("L1", "L2", "L3", "L4", "L5", "L6")}
    if any(r == "Implausible" for r in layer_ratings.values()):
        return "Implausible"
    if sum(1 for r in layer_ratings.values() if r == "Plausible") >= 3:
        return "Plausible"
    return "Mixed"


def run(db_path: Path) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        all_dates = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT as_of FROM layer_states ORDER BY as_of"
            ).fetchall()
        ]
        results = []
        for ep in EPISODES:
            anchor_snapshots = []
            for anchor in ep["anchors"]:
                snap_date = _nearest_date(all_dates, anchor)
                snap = _load_snapshot(conn, snap_date) if snap_date else None
                if not snap and snap_date:
                    # fallback layer_states
                    snap = {"layers": {}, "regime": None}
                    for code in ("L1", "L2", "L3", "L4", "L5", "L6"):
                        row = conn.execute(
                            "SELECT state_data, state_confidence FROM layer_states WHERE layer_code=? AND as_of=?",
                            (code, snap_date),
                        ).fetchone()
                        if row:
                            sd = json.loads(row[0])
                            snap["layers"][code] = {
                                "phase": sd.get("phase"),
                                "confidence": float(row[1]),
                                "dissent_pairs": sd.get("dissent_pairs"),
                                "coherence": sd.get("cross_layer_coherence"),
                            }
                anchor_snapshots.append(
                    {"anchor": anchor, "resolved_date": snap_date, "snapshot": snap}
                )

            primary = anchor_snapshots[0]
            phases = {
                ly: (primary["snapshot"] or {}).get("layers", {}).get(ly, {}).get("phase")
                for ly in ("L1", "L2", "L3", "L4", "L5", "L6")
            }
            l5_sd = (primary["snapshot"] or {}).get("layers", {}).get("L5", {})
            layer_ratings = {
                ly: _rate_layer(ly, phases.get(ly), ep["id"]) for ly in ("L1", "L2", "L3", "L4", "L5", "L6")
            }
            system_rating = _rate_episode_system(phases, ep["id"], l5_sd or {})

            window_union: list[str] = []
            for anchor in ep["anchors"]:
                window_union.extend(_window_dates(all_dates, anchor, ep["window_days"]))
            window_union = sorted(set(window_union))

            results.append(
                {
                    "id": ep["id"],
                    "name": ep["name"],
                    "anchors": ep["anchors"],
                    "primary_date": primary["resolved_date"],
                    "phases": phases,
                    "layer_ratings": layer_ratings,
                    "system_rating": system_rating,
                    "regime": (primary["snapshot"] or {}).get("regime"),
                    "l5_coherence": l5_sd.get("coherence") if l5_sd else None,
                    "l5_dissent_pairs": l5_sd.get("dissent_pairs") if l5_sd else None,
                    "window_days": ep["window_days"],
                    "window_date_count": len(window_union),
                }
            )

        core6 = [r for r in results if r["id"] in ("E1", "E2", "E3", "E4", "E5", "E6")]
        plausible_mixed = sum(1 for r in core6 if r["system_rating"] in ("Plausible", "Mixed"))
        implausible_count = sum(1 for r in results if r["system_rating"] == "Implausible")

        if implausible_count >= 2:
            verdict = "FAIL"
        elif plausible_mixed >= 5:
            verdict = "PASS"
        elif plausible_mixed == 4:
            verdict = "CONDITIONAL"
        else:
            verdict = "FAIL"

        return {
            "episodes": results,
            "core6_plausible_or_mixed": plausible_mixed,
            "implausible_episode_count": implausible_count,
            "verdict_g3": verdict,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    import json

    print(json.dumps(run(ROOT / "data" / "umsm.sqlite"), indent=2))
