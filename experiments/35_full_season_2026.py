"""EXPLORATORY: H5 on the full 2026 season (docs/decisions.md, 2026-12-24, E4; rules committed in 8ee030e).

The frozen 2026 test (preregistration Part C, results/final_2026/) used the qualifying sessions that
ended before 2026-11-06: 13 of 19 drivers, not supported. The season has since ended. This script runs
the SAME pipeline on every 2026 qualifying session, to see whether more weekends per driver change the
picture. It can't change the frozen verdict, and it never writes into results/final_2026/.

Same code, not copies: the download, checks, build and analysis are the functions of
experiments/23_final_2026.py itself (imported, never run). Its guards and its `main` are not used.

  1. download every 2026 main qualifying session (cached sessions are not downloaded again)
  2. the same checks as the frozen run (feed, team names, tyre labels); any failure stops the script
  3. build the dataset with the same code (session_build, Addendum 1's rule on)
  4. CHECK FIRST: restricted to the sessions Part C used, the H5 table must equal the frozen one
     (the same drivers and answers, distances within 0.0001); otherwise stop
  5. analyse the full season; report everything E4 lists, with the words fixed in E4

Outputs: results/35_full_season_2026/ (the raw samples Parquet stays local, like the others).
2026 is still locked in the code: you must open it for this run yourself.
Run from the repo root (downloads take a while: OpenF1 limits the request rate):
    $env:FINAL_TEST_2026 = "1"; .venv\\Scripts\\python.exe experiments\\35_full_season_2026.py
"""

import importlib.util
import json
import os
import sys
from pathlib import Path

import pandas as pd

from apextrace import h5_protocol, teams
from apextrace.openf1 import qualifying_sessions
from apextrace.signatures import pair_persistence, sign_test_p

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS = REPO_ROOT / "results"
OUT_DIR = RESULTS / "35_full_season_2026"
FROZEN = RESULTS / "final_2026"
YEAR, REFERENCE_YEAR = 2026, 2025
FROZEN_SHARE = 13 / 19
DEVELOPMENT_SHARES = {"2023 -> 2024": 16 / 20, "2024 -> 2025": 14 / 16}
SAME_WITHIN = 0.05          # E4: "about the same" if the shares differ by at most this
DISTANCE_TOLERANCE = 1e-4   # the frozen tables are written with 4 decimals


def load_frozen_script():
    """experiments/23_final_2026.py as a module: its functions, without running its main or its guards."""
    spec = importlib.util.spec_from_file_location("final_2026", REPO_ROOT / "experiments" / "23_final_2026.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def table_differences(recomputed, frozen, tolerance=DISTANCE_TOLERANCE):
    """Where a recomputed H5 table differs from the frozen one: drivers, inclusion, answers, distances.

    Example: the same drivers and answers, distances 2.46310 vs 2.4631 -> no differences;
    ALB own_closer True vs False -> ["ALB: own_closer True vs False"].
    """
    problems = []
    a = recomputed.set_index("driver")
    b = frozen.set_index("driver")
    if sorted(a.index) != sorted(b.index):
        return [f"drivers differ: {sorted(set(a.index) ^ set(b.index))}"]
    for driver in sorted(a.index):
        for column in ("included", "own_closer"):
            left, right = a.at[driver, column], b.at[driver, column]
            if pd.isna(left) and pd.isna(right):
                continue
            if bool(left) != bool(right):
                problems.append(f"{driver}: {column} {left} vs {right}")
        for column in ("distance_own", "distance_teammate"):
            left, right = a.at[driver, column], b.at[driver, column]
            if pd.isna(left) and pd.isna(right):
                continue
            if pd.isna(left) or pd.isna(right) or abs(float(left) - float(right)) > tolerance:
                problems.append(f"{driver}: {column} {left} vs {right}")
    return problems


def direction(share, reference, within=SAME_WITHIN):
    """E4's words for comparing two shares. Example: 0.74 vs 0.68 -> "higher"; 0.70 vs 0.68 -> "about the same"."""
    if abs(share - reference) <= within:
        return "about the same"
    return "higher" if share > reference else "lower"


def fixed_words(sign_test_p_value):
    """E4's words for the primary set, fixed before the data were downloaded."""
    if sign_test_p_value < 0.05:
        return ("with the full season the comparison reaches the bar Part C set; the preregistered answer "
                "stays 'not supported', because the test was defined on the cutoff")
    return "the full season doesn't change the picture"


def answer_changes(full, frozen):
    """Drivers whose answer (own past closer or not) differs between the frozen test and the full season,
    and drivers compared in only one of them."""
    a = full[full["included"] == True].set_index("driver")["own_closer"]       # noqa: E712
    b = frozen[frozen["included"] == True].set_index("driver")["own_closer"]   # noqa: E712
    changed = [d for d in sorted(set(a.index) & set(b.index)) if bool(a[d]) != bool(b[d])]
    return {"changed": changed, "only_full_season": sorted(set(a.index) - set(b.index)),
            "only_frozen": sorted(set(b.index) - set(a.index))}


def main():
    if os.environ.get("FINAL_TEST_2026") != "1":
        raise SystemExit("2026 is locked: set the switch for this run only:  $env:FINAL_TEST_2026 = \"1\"")
    if (OUT_DIR / "summary.json").exists():
        raise SystemExit(f"{OUT_DIR.relative_to(REPO_ROOT)} already has a result; move it away to run again")
    frozen_script = load_frozen_script()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sessions = qualifying_sessions(YEAR)
    part_c_keys = {int(s["session_key"]) for s in json.loads((FROZEN / "summary.json").read_text(encoding="utf-8"))["sessions"]}
    print(f"phase 1: download {len(sessions)} sessions ({len(part_c_keys)} were in Part C)")
    downloads = frozen_script.download_all(sessions)
    downloads.to_csv(OUT_DIR / "download_log.csv", index=False)
    if downloads["error"].ne("").any():
        raise SystemExit("STOP: some downloads failed (download_log.csv); nothing was analysed")

    print("phase 2: the same checks as the frozen run")
    ok, checks = frozen_script.run_checks(sessions)
    (OUT_DIR / "checks.json").write_text(json.dumps(checks, indent=2, default=str), encoding="utf-8")
    if not ok:
        raise SystemExit("STOP: the checks failed (checks.json); nothing was analysed")

    print("phase 3: build with the same code")
    dataset, corners, summaries, raw = frozen_script.build_all(YEAR, sessions)
    dataset.to_csv(OUT_DIR / "dataset_2026_full.csv.gz", index=False, float_format="%.3f")
    corners.to_csv(OUT_DIR / "corners_2026_full.csv", index=False, float_format="%.1f")
    summaries.to_csv(OUT_DIR / "sessions_2026_full.csv", index=False)
    raw.to_parquet(OUT_DIR / "raw_samples_2026_full.parquet", index=False)
    reference, reference_corners = frozen_script.reference_season(REFERENCE_YEAR)

    print("phase 4: check first: the Part C sessions must reproduce the frozen table")
    in_part_c = dataset["session_key"].astype(int).isin(part_c_keys)
    target_c, _ = h5_protocol.lap_table_from(dataset[in_part_c], raw[raw["session_key"].astype(int).isin(part_c_keys)])
    tables_c, _ = h5_protocol.h5_results(pd.concat([reference, target_c], ignore_index=True), REFERENCE_YEAR, YEAR)
    frozen_all = pd.read_csv(FROZEN / "h5_all.csv")
    problems = table_differences(tables_c["all"], frozen_all)
    if problems:
        (OUT_DIR / "reproduction_problems.json").write_text(json.dumps(problems, indent=2), encoding="utf-8")
        raise SystemExit("STOP: the Part C sessions don't reproduce the frozen table (reproduction_problems.json)")
    print("  reproduced: the same drivers, answers and distances as results/final_2026/h5_all.csv")

    print("phase 5: the full season")
    target, cleaning = h5_protocol.lap_table_from(dataset, raw)
    laps = pd.concat([reference, target], ignore_index=True)
    summary, files = frozen_script.analyse(laps, REFERENCE_YEAR, YEAR, reference_corners, corners)
    for name, table in files.items():
        table.to_csv(OUT_DIR / name, index=False, float_format="%.4f")

    columns = h5_protocol.lap_vector_columns(laps)
    pairs = pair_persistence(laps, REFERENCE_YEAR, YEAR, columns, teams.lineage, h5_protocol.MIN_WEEKENDS)
    pairs.to_csv(OUT_DIR / "teammate_relative_pairs.csv", index=False, float_format="%.4f")
    positive = int((pairs["cosine"] > 0).sum())

    primary = summary["h5"]["sets"]["all"]
    after_cutoff = sessions[~sessions["session_key"].astype(int).isin(part_c_keys)]
    post = summaries[~summaries["session_key"].astype(int).isin(part_c_keys)]
    result = {
        "note": "EXPLORATORY (docs/decisions.md 2026-12-24, E4); cannot change the frozen 2026 verdict",
        "sessions_listed": int(len(sessions)), "sessions_in_part_c": len(part_c_keys),
        "sessions_after_cutoff": after_cutoff[["session_key", "location"]].astype(str).to_dict("records"),
        "reproduced_frozen_table": True,
        "h5_full_season": summary["h5"], "h4_full_season": summary["h4"], "corner_types": summary["corner_types"],
        "words": fixed_words(primary["sign_test_p"]),
        "direction": {"vs_frozen_0.68": direction(primary["share"], FROZEN_SHARE),
                      **{f"vs_{name}": direction(primary["share"], share) for name, share in DEVELOPMENT_SHARES.items()}},
        "answer_changes": answer_changes(files["h5_all.csv"], frozen_all),
        "after_cutoff_descriptive": {"sessions": int(len(post)), "kept_laps": int(post["kept_laps"].sum()),
                                     "usable_corner_passes": int(post["usable_pairs"].sum())},
        "teammate_relative": {"pairs": int(len(pairs)), "cosine_positive": positive,
                              "median_cosine": round(float(pairs["cosine"].median()), 3) if len(pairs) else None,
                              "sign_test_p_orientation_only": round(sign_test_p(positive, len(pairs)), 4) if len(pairs) else None},
        "cleaning": cleaning, "laps": int(len(target)),
    }
    with open(OUT_DIR / "summary.json", "w", encoding="utf-8") as file:
        json.dump(result, file, indent=2, default=str)

    print(f"\nH5, full season: own past closer for {primary['own_closer']} of {primary['drivers']} "
          f"(share {primary['share']:.2f}, interval {primary['ci95_low']:.2f}-{primary['ci95_high']:.2f}, "
          f"sign test p = {primary['sign_test_p']:.3f}, for orientation only)")
    for name, block in summary["h5"]["sets"].items():
        print(f"   {name:17s} {block['own_closer']} of {block['drivers']}")
    print(f"words (fixed in E4): {result['words']}")
    print(f"direction: {result['direction']}")
    print(f"answers changed from the frozen test: {result['answer_changes']}")
    print(f"teammate-relative: {positive} of {len(pairs)} pairs kept their direction")
    print(f"wrote {OUT_DIR.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
