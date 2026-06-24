#!/usr/bin/env python3

"""Run MVE pipeline: ingest → states → snapshots → scoring → reports."""



from __future__ import annotations



import argparse

import sys

from pathlib import Path



ROOT = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT))



from paths import resolve_project_path



from db import connect

from ingest_fred import ingest_fred

from ingest_fred_csv import extend_price_calendar_from_credit, ingest_fred_csv

from ingest_yahoo import ingest_yahoo

from report import generate_report

from report_1_1 import generate_report_1_1

from report_1_3 import generate_report_1_3

from snapshots import build_snapshots

from states import compute_all_states

from transitions import run_transitions

from transitions_quarterly import run_quarterly_units



import yaml





def load_config() -> dict:

    with open(ROOT / "config.yaml", encoding="utf-8") as f:

        return yaml.safe_load(f)





def _ingest_data(cfg: dict, db_path: str, skip_ingest: bool) -> None:

    if skip_ingest:

        print("Skipping ingest (--skip-ingest).")

        return



    try:

        print("Ingesting FRED (API)...")

        n_fred = ingest_fred(ROOT / "config.yaml", db_path)

        print(f"  FRED rows: {n_fred}")

    except RuntimeError as exc:

        print(f"  FRED API unavailable ({exc}); using public CSV fallback.")

        n_fred = ingest_fred_csv(ROOT / "config.yaml", db_path)

        print(f"  FRED CSV rows: {n_fred}")



    print("Ingesting Yahoo (^GSPC)...")

    n_yahoo = ingest_yahoo(ROOT / "config.yaml", db_path)

    print(f"  Price rows: {n_yahoo}")



    conn = connect(db_path)

    n_pad = extend_price_calendar_from_credit(conn, cfg["meta"]["backfill_start"])

    if n_pad:

        print(f"  Padded {n_pad} pre-SPX calendar dates from credit_stress.")

    conn.close()





def run_backfill(skip_ingest: bool = False, legacy_reports: bool = False) -> None:

    cfg = load_config()

    db_path = str(resolve_project_path(cfg["paths"]["sqlite_db"]))



    _ingest_data(cfg, db_path, skip_ingest)



    conn = connect(db_path)

    print("Computing layer states...")

    n_states = compute_all_states(conn, ROOT / "config.yaml")

    print(f"  State rows: {n_states}")



    print("Building snapshots...")

    n_snaps = build_snapshots(conn)

    print(f"  Snapshots: {n_snaps}")



    print("Scoring MVE 1.3 quarter-end units...")

    qdf = run_quarterly_units(conn, ROOT / "config.yaml")

    n_stress = int((qdf["l1_stress"] == 1).sum())

    print(f"  Quarter units: {len(qdf)} ({n_stress} stress)")



    if legacy_reports:

        print("Scoring legacy onset episodes (exploratory)...")

        episodes = run_transitions(conn, ROOT / "config.yaml")

        print(f"  Legacy episodes: {len(episodes)}")



    conn.close()



    print("Generating MVE 1.3 report...")

    report_1_3_path = generate_report_1_3(ROOT / "config.yaml", db_path)

    print(f"Done. Primary report: {report_1_3_path}")



    if legacy_reports:

        generate_report(ROOT / "config.yaml", db_path)

        generate_report_1_1(ROOT / "config.yaml", db_path)

        print("Legacy MVE 1.0/1.1 reports updated.")





def main() -> None:

    parser = argparse.ArgumentParser(description="UMSM Minimum Viable Experiment runner")

    parser.add_argument(

        "--skip-ingest",

        action="store_true",

        help="Reuse existing SQLite data (recompute states/quarterly/report only)",

    )

    parser.add_argument(

        "--legacy-reports",

        action="store_true",

        help="Also run legacy onset episodes and MVE 1.0/1.1 reports",

    )

    parser.add_argument(

        "--report-only",

        action="store_true",

        help="Regenerate reports from existing DB",

    )

    args = parser.parse_args()



    if args.report_only:

        cfg = load_config()

        db_path = str(resolve_project_path(cfg["paths"]["sqlite_db"]))

        path = generate_report_1_3(ROOT / "config.yaml", db_path)

        print(f"Wrote {path}")

        if args.legacy_reports:

            generate_report(ROOT / "config.yaml", db_path)

            generate_report_1_1(ROOT / "config.yaml", db_path)

        return



    run_backfill(skip_ingest=args.skip_ingest, legacy_reports=args.legacy_reports)





if __name__ == "__main__":

    main()

