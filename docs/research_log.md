# Research log

Newest entry at the bottom. Each entry: what I tried, what happened (numbers,
not impressions), and what's next. Negative results count as results. If I
stop in the middle of a step, write "stopped at … / next: …".

---

## 2026-10-14 — Phase 0: setup

**Did**
- Split the AI assistant's working file into a short file (242 lines) plus a
  planning file (the full plan, original section numbers kept); both are local
  notes, not in the repository since 2026-10-25.
  Deleted the chat reply that had been pasted at the end of the file by accident.
- Recorded the answers to the open questions in the plan: solo; time;
  repo ApexTrace with package `apextrace`; 2025 frozen as the final test set;
  no faculty member yet.
- Created `docs/decisions.md`, this log, and `docs/related_work.md` (seeded
  from the plan's reading list).
- Environment: `.venv` with Python 3.13.2, `requirements.txt` (pinned with
  `pip freeze`), `pyproject.toml`, `.gitignore`, folder structure, and
  `tests/test_smoke.py`.

**Versions:** Python 3.13.2 · FastF1 3.8.3 · NumPy 2.5.4 · SciPy 1.18.1 ·
pandas 2.3.3 · Matplotlib 3.11.2 · pytest 9.1.1.

**Result**
- FastF1 3.8.3 installs and imports on Python 3.13, so the fallback to 3.12 isn't needed.
- Smoke test: fails with `ModuleNotFoundError: No module named 'apextrace'`
  before `pip install -e .` (good: it catches a missing install), and passes after it.
- No F1 data has been downloaded yet.

**Next**
- `experiments/00_hello_lap.py`: load 2024 Abu Dhabi Q, plot Norris's fastest
  lap, speed vs distance → `results/figures/00_hello_lap.png`. Check the
  FastF1 method names (`pick_drivers`, `pick_fastest`, `get_car_data`,
  `add_distance`) against 3.8.3.
- Phase 1: `src/apextrace/data_loading.py` (`load_session`, `select_laps`, which
  returns the kept laps plus a table of dropped laps with reasons), then the
  NOR/PIA lap table for Q and FP2 (data-pilot checklist items 6 and 8).

---

## 2026-10-15 — Phase 0 finished, Phase 1 started (checks 6 and 8)

**Did**
- `experiments/00_hello_lap.py` → `results/figures/00_hello_lap.png`:
  Norris's pole lap, speed vs distance, one dot per car-data sample.
- `src/apextrace/data_loading.py`: `load_session()` (cache, plus a guard
  that refuses 2025) and `select_laps()` (kept laps + dropped laps with reasons).
- `src/apextrace/plots.py`: shared figure style, fixed colours per driver.
- `tests/test_data_loading.py`: 6 tests on a hand-made lap table. Each one was
  checked to fail when the code is deliberately broken (5 deliberate bugs,
  all caught).
- `experiments/01_data_pilot.py` → `results/01_data_pilot/lap_table.csv`
  (checks 6 and 8).

**Results (all numbers printed by the scripts)**
- Hello lap: 1:22.595 (matches the official pole time). 320 car-data samples
  in 82.595 s = 3.87 samples/s on average. Speed 68–324 km/h. Distance from
  integrating speed: 5,211 m. ⚠️ The official Yas Marina lap length is
  ~5.28 km (from memory, not checked), so integration may come out ~70 m
  short. Measure properly in check 5.
- First download of a session: ~19 s and 45.5 MB of cache (a first number for check 9).
- FastF1's own docs (`Session.load`) warn: *"Expect an error of around ±10m
  when overlapping telemetry data of different laps."* That is the size of the
  alignment problem for Phase 3.
- **Check 6, usable laps:**
  - Q: **4 push laps per driver** (one in Q1, one in Q2, two in Q3), all on
    soft tyres. Piastri's best 82.804 − Norris's 82.595 = 0.209 s, which
    matches the official gap.
  - FP2: NOR keeps 10 of 25 laps and PIA 12 of 28. Both have a **7-lap
    medium long run** (NOR laps 15–21, tyre age 10–16; PIA laps 18–24,
    tyre age 12–18). Those are matched runs for the FP2 repeatability check.
  - `timing check failed` (FastF1 `IsAccurate`) never drops a lap on its own:
    it only ever appears together with out lap, in lap or no lap time.
- **Check 8, FastF1 helpers:** all of these exist in 3.8.3: `pick_wo_box`,
  `pick_not_deleted`, `pick_track_status`, `pick_accurate`, `pick_quicklaps`
  (plus `split_qualifying_sessions`). In Q, chaining them keeps the same laps
  as `select_laps()`. In FP2 they differ, as expected (see the problem below).

**Problem found and fixed: the first slow-lap rule was biased**
The first version dropped laps slower than 107 % of the driver's *session*
best. In FP2 that best lap was on soft tyres, and the medium long run sits at
106–109 % of it. Result: 6 of Norris's 7 long-run laps were dropped
(threshold 83.517 × 1.07 = 89.36 s) but only 2 of Piastri's (83.751 × 1.07 =
89.61 s). The same kind of lap was treated differently just because one
driver's soft lap was 0.23 s quicker. Fix: compare each lap with the best lap
of its own stint, plus a rule that drops stints that were never timed runs
(decisions.md, 2026-10-15). Lesson: a threshold measured against a single
extreme value (the best lap) carries that value's noise and its confounders.

**Next (Phase 1, checks 1–5, 7, 9)**
- `src/apextrace/quality.py`: sample-interval statistics, a gap finder, and a
  quantisation check.
- Extend `01_data_pilot.py`: timing histogram (check 1), channel resolution (2),
  brake values (3), position data rate and noise (4), distance drift on the 4 Q
  laps per driver (5), `get_circuit_info()` corners (7), cache size and load time (9).

---

## 2026-10-16 — Phase 1: data checks 1–5, 7, 9

**Did**
- `src/apextrace/quality.py`: `sample_intervals`, `interval_summary`,
  `event_timing_error_s`, `share_on_grid`, `find_gaps`, `smallest_step`,
  `path_length`, `distance_to_path`. `tests/test_quality.py` has 11 tests on
  synthetic signals, including a Monte Carlo check of the timing-error formula.
  5 deliberate bugs, all caught.
- `experiments/01_data_pilot.py` now runs checks 1–9 and writes everything to
  `results/01_data_pilot/`: `summary.json`, `lap_table.csv`, `gaps.csv`,
  `interval_histogram.csv`, `lap_distances.csv`, `corners.csv`,
  `sample_intervals.png`, `corners_on_speed.png`.

**Results** (30 kept laps: 2024 Abu Dhabi Q + FP2, NOR + PIA; numbers from `summary.json`)
- **Check 1, timing.** Car data: 3.77 samples/s on average (mean interval
  0.265 s), median 0.24 s. Every interval is a whole number of **40 ms clock
  ticks** (100 % within 2 ms). Normal intervals run from 0.16 to 0.56 s, which
  at 300 km/h is **13–47 m between samples** (mean 22 m). Position data: 3.85/s,
  on a 20 ms clock.
- **Feed dropouts:** 36 car-data gaps of 0.64–1.36 s (up to 113 m at 300 km/h)
  in 21 of 30 laps. Every one coincides with a position-data gap, and both
  drivers lose data at the same session moments (24 distinct moments), so these
  are pauses in the whole timing feed, not car problems. Some fall in braking
  zones: PIA Q lap 2 goes from 295 to 139 km/h across a 1.16 s gap at ~2,520 m
  (Turn 6). Full list: `gaps.csv`.
- **Event timing error** (an on/off event placed at the middle of its interval,
  one lap): 0.093 s with gaps, 0.087 s without, against 0.077 s if sampling were
  regular at the mean interval. At 300 km/h that is 7.7 m, against the 6.4 m of
  the naive formula. The reason is the inspection paradox: events land in long
  intervals more often.
- **Check 2, resolution:** Speed in whole km/h (61–327), Throttle in whole %
  (0–100), RPM in whole rpm, X/Y/Z in whole decimetres (0.1 m). DRS codes 8,
  10, 12, 14.
- **Check 3, brake:** `bool`, only True/False; braking in 14.8 % of samples.
- **Check 4, position:** all samples `OnTrack`. Other laps lie a median of 0.06 m
  (95th percentile 0.54 m) from a driver's reference path, and **exactly the
  same** from the teammate's path (0.06 / 0.54 m), and FP2 laps from the Q path
  (0.05 / 0.49 m). Real racing lines differ by more than that between drivers.
  ⚠️ Hypothesis: the position feed is smoothed or matched to a track model. Either
  way, X/Y can't show racing-line differences.
- **Check 5, distance** (integrating speed from the exact lap start to the exact
  lap end): mean 5,219 m, 62 m (1.2 %) shorter than the official centre-line
  length of 5,281 m (formula1.com, checked); the X/Y path gives 5,230 m. A racing
  line is shorter than the centre line, so being short isn't an error by itself.
  Lap-to-lap: in Q, gap-free laps are within 2.0 m of the driver's mean, laps
  with gaps up to 9.0 m. In FP2 the spread is up to 19 m, with or without gaps
  (cause not known yet). FastF1's default `add_distance()` leaves out the stretch
  from the last sample to the line and spreads more (up to 43 m).
  → Distance needs aligning (Phase 3); feed gaps are a main error source.
- **Check 7, corners:** `get_circuit_info()` gives 16 corners with a distance
  along the session's fastest lap (NOR's pole lap), at the position sample
  nearest each marker, so each corner's distance is uncertain by about half a
  sample (up to ~10 m at speed). Usable for placing corner windows.
- **Check 9, cost:** cache 40.4 MB for Q, 61.3 MB for FP2, plus a 17.1 MB HTTP
  cache. Load from cache 1–3 s; the first download of Q took ~19 s. Phase 6
  estimate: ~46 qualifying sessions × ~40 MB ≈ 1.9 GB ⚠️ (session count not
  checked yet).

**Surprises and traps found**
- FastF1 3.8.3's docs say interpolated rows have `Source == 'interpolated'`,
  but the code writes `'interpolation'`. A check for `'interpolated'` silently
  finds nothing.
- Sampling isn't "3.7 Hz with jitter". It is a 40 ms clock with 4–14 ticks
  between samples, plus dropouts. The synthetic-lap generator (Phase 2) must
  draw intervals from the real distribution (`interval_histogram.csv`), not
  use 3.7 Hz plus small jitter. Otherwise the error bars will be too optimistic.

**Next (Day 4):** choose the 3 corners (check 10), using `corners_on_speed.png`.
Decide a rule for (lap, corner) pairs with a feed gap inside the corner window:
at Turn 6, PIA's Q laps 2 and 7 both have gaps nearby. Then write
`docs/data_report.md` and log the choices in `decisions.md`.

---

## 2026-10-16 (later) — Phase 1 finished (M1), Phase 2: measurement science

Context: Sadman has exams; Claude builds autonomously, and everything is
written up in local study notes for later.

**Phase 1 finished:** check 10 chose T6 (heavy braking), T5 (medium) and T9
(fast) by a fixed rule (decisions.md); gap rule decided; `docs/data_report.md`
written. **Milestone M1 done.**

**Phase 2 built:** `synthetic.py` (true corners at 500 Hz, realistic physics:
4.8–5.9 g peak braking, ~110–125 m braking zone at the T6 type),
`degrade_like_feed()` (real interval distribution, 1 km/h rounding, on/off
brake), `resampling.py`, `filters.py`, `events.py` (naive vs refined
estimators). 45 tests, including a 200-corner full-path test.

**Results**
- `02_group_delay_demo.py`: causal filters delay a mid-braking point by
  +14 to +25 m; zero-phase filters by only +2 to +3 m. **But** zero-phase
  smoothing still moves a braking-*onset* detector 23–36 m *early*: it removes
  the delay, not the smearing of a sharp event (Consonance lesson 4). Group
  delays: MA(5) 0.50 s, Butterworth 0.5 Hz 0.46 s, EMA(0.5) 0.21 s. Raw
  derivative noise from 1 km/h rounding: 0.49 m/s² (0.05 g), against the
  theoretical 0.42 m/s² for regular sampling.
- Real speed spectrum: never meets the 1 km/h rounding floor; it flattens at
  14× the floor above a knee at **1.19 Hz**. The flat part behaves like noise
  from irregular sampling and interpolation, not from rounding.
- `03_synthetic_errors.py` (1,000 laps per corner type): see decisions.md for
  the chosen estimators. Brake onset: naive +12.5 m late; midpoint unbiased,
  std 7.7 m (**matches the 7.7 m predicted from real intervals in Phase 1**);
  breakpoint inside the interval: +3.2 ± 2.7 m. Averaging N laps shrinks the
  spread like 1/√N (16 laps: 2.70 → 0.68 m). Irregular sampling costs ~11 %
  more error than regular sampling at the same rate. Peak deceleration can't
  be measured (biased −6 to −20 m/s²) → replaced by mean deceleration.

**Negative result kept:** peak deceleration isn't measurable from this feed.

---

## 2026-10-16 (later) — Phase 3: alignment (M3)

**Built:** `alignment.py` (projection onto a path, normalised cross-correlation,
parabolic peak), `track.py` (FastF1 lap → samples with track coordinate),
`corners.py` (corner positions, windows, gap check, fused coordinate).
Tests: projection on a curved track, hairpin snapping, the 7.3 m synthetic
shift recovered to < 0.1 m, fusion removing a 12 m drift. 53 tests pass.
`experiments/04_alignment.py` → `results/04_alignment/`.

**Results (30 laps, 2024 Abu Dhabi Q + FP2)**
- Projection: median 0.05 m from the path; s ran backwards (> 0.5 m) once.
- X/Y has ~3 m longitudinal noise per sample (4.5 m std of increment
  residuals); likely timestamp jitter (residual correlates with interval
  length, r ≈ −0.3 to −0.4; no constant lag).
- Integrated distance drifts relative to X/Y by up to 13 m at T9 in Q
  (std 4.8 m on gap-free laps).
- Fused coordinate: offset noise 1.15 m with 1/speed² weighting (1.46 m
  without). The theory said ~0.6 m; the measured value is used.
- Sampling phase uniform (KS p = 0.43): averaging laps is valid.
- Usable (lap, corner) pairs, Q: T6 NOR 4 / PIA 2, T5 4 / 4, T9 3 / 4.
  FP2: T6 8 / 9, T5 7 / 10, T9 10 / 10.
- The aligned overlays (`corners_Q.png`, `corners_FP2.png`) line up within a
  few metres in the braking zones.

**Surprise:** the plan assumed X/Y projection would be clean. It isn't
along the track, but it is drift-free, and fusing it with speed is a
classic complementary filter.

---

## 2026-10-16 (later) — Phase 4 (features, output A), Phase 5 prepared, data-source problem

**Phase 4:** `features.py` (11 features, estimators from Phase 2; full-path test
on 150 synthetic corners). `experiments/05_pilot_features.py` → 75 of 90
(lap, corner) pairs usable. Qualifying, descriptive: NOR's brake onset is later
than PIA's at T5 (+7.42 m, SE 2.11, 4 vs 4 laps, same laps for both) and T9
(+7.20 m, SE 2.05, 3 vs 4); T6 inconclusive (+3.06, SE 6.22, 4 vs 2). Minimum
speeds within 0.5 km/h; corner times within 0.03 s. Visual check: the event
markers sit where expected. Output A drafted: `docs/writeups/norris_vs_piastri.md`.

**Phase 5 prepared:** `stats.py` (exact permutation test, bootstrap interval,
Hedges' g, Holm, Benjamini–Hochberg, ICC(1), minimum detectable effect), with
9 tests on known answers (false-positive rate ~5 %, bootstrap coverage ~95 %,
hand-computed ICC). `docs/preregistration.md` Part A written. **The pilot can't
produce any discovery:** with 4 vs 4 laps the smallest possible p-value is
0.029, and Benjamini–Hochberg over 27 tests would need 16 of them at that
minimum. 80 % power needs d ≥ 2.38. `experiments/06_pilot_stats.py` refuses to
run until the preregistration is committed (checked: it stops).

**Data-source problem:** the F1 live-timing archive returns 401 for everything
not already cached (FastF1 download of 2023 failed for all sessions tried).
OpenF1 serves the identical feed (checked sample by sample on the pole lap).
Phase 6 will use OpenF1 (decisions.md).

**Next:** Sadman commits (the preregistration first). Then run
`06_pilot_stats.py`, and build the OpenF1 adapter for Phase 6.

---

## 2026-10-17 — Phase 5: preregistered pilot tests run (H1, H2)

Ran `experiments/06_pilot_stats.py` after the preregistration was committed
(`ab2510c`); the script checks this with git. Results: `results/06_pilot_stats/`.

**H2 (qualifying, NOR − PIA, 27 tests):** **0 discoveries** after
Benjamini–Hochberg, as stated in advance. Largest effects:
- Brake onset T5: +7.42 m, Hedges' g +2.16, p = 0.057 (4 vs 4 laps).
- Brake onset T9: +7.20 m, g +1.92, p = 0.057 (3 vs 4).
- Full throttle T9: −56.71 m, g −4.43, p = 0.029 (the smallest possible for
  3 vs 4).
- Throttle pickup T6: +3.54 m, g +2.05, p = 0.067 (the smallest possible for 4 vs 2).
The bootstrap 95 % intervals for both brake onsets exclude 0 ([+3.5, +10.5] m
at T5, [+3.5, +10.4] m at T9). But with 3–4 laps the bootstrap only knows the
variation it has seen, so these intervals are too narrow to rely on alone.
Pilot verdict: **consistent with Norris braking ~7 m later at T5 and T9, not
confirmed.**

**The T9 full-throttle effect, looked at in the raw traces:** NOR reaches
100 % about 30–55 m after the marker. PIA holds partial throttle (80–95 %) for
~50–80 m, then reads 99 % for ~100 m before 100 %. The pattern is real in all
4 laps, but the size of the 57 m figure depends on where the fixed 99 %
threshold falls. Idea for Phase 6 (exploratory, not preregistered): a
threshold-free throttle feature, such as mean throttle over the 100 m after the apex.

**H1 (exploratory):** lap-to-lap SD / per-lap measurement error, Q: brake onset
0.19–3.04 (often at the measurement-error level); minimum speed 1.98–12.19
(laps genuinely differ by several km/h, far more than the 0.35 km/h
measurement error). FP2 long runs: larger (brake onset 2.3–5.9). ICC with 2
drivers: very wide intervals (e.g. T5 brake onset 0.74 [0.34, 0.99]); no
conclusion until Phase 6 has all drivers.

**Correction found:** `min_permutation_p` used 2/C also for unequal groups
(wrong: 1/C). Fixed and tested; recorded in `docs/preregistration_deviations.md`.
The p-values themselves were always right.

**Phase 5 done (M5).**

---

## 2026-10-17 — Phase 6, part 1: OpenF1 adapter, validated

**Built:**
- `openf1.py`: cached downloads with retry/backoff; sessions, drivers;
  deleted laps from race-control messages (matched by lap time, reinstatements
  undone); flag intervals (yellow per mini-sector until CLEAR, red, SC, VSC);
  the lap table with FastF1's columns; per-lap car and position streams;
  lap → track coordinate.
- `track.py` refactor: a source-independent core (`clip_to_lap`,
  `samples_on_track`, `reference_path_from_xy`) plus thin FastF1 wrappers.
  Checked: all 90 pilot feature rows identical before and after.
- `check_not_frozen()` shared by both data sources (2025 guard).
- 6 new tests (deleted/reinstated, flag intervals, the lap-table rules,
  overlapping stints, edge samples). 70 tests pass.

**Validation (`experiments/07_openf1_validation.py`, 2024 Abu Dhabi):**
- Lap times identical on every non-out lap in Q (FP2: 92.6 %), out/in laps
  100 %, deleted laps 100 %, green/not green 100 %, stint and compound 100 %.
- First run: OpenF1 kept ~1 lap per driver instead of ~4, because FastF1's
  check 4 (lap start = previous lap end within 3 ms) fails on OpenF1's
  less precise lap start times, and stint boundaries overlap. After the two
  fixes: **kept laps identical for 20 of 20 drivers in both sessions.**
- Features: all 75 usable pilot (lap, corner) pairs usable in both;
  differences ≤ 0.23 m (brake onset), ≤ 0.10 m (apex), ≤ 0.004 km/h (min speed).

**Removed:** `experiments/07_download_qualifying.py` (FastF1 download, which no
longer works: every 2023 session failed with 401 on 2026-10-16).

**Next (Phase 6, part 2):** download 2023–2024 qualifying through OpenF1 (only
the kept laps' car and position data), automatic corner detection (braking
corners from the reference lap's speed dips), and the dataset: one row per
(session, driver, lap, corner).

---

## 2026-10-17 (later) — Phase 6, part 2: 2023–2024 dataset and EDA

**Download** (`08_download_openf1.py`): 47 sessions, 4,500 kept laps, 4,499
with data (2023 Imola: cancelled, no data). 156 MB compressed cache. The first
per-lap version ran into OpenF1's ~30 requests/min limit (429). Fix: one
request per driver per session, starts paced 2.1 s apart, 3 in flight → ~92 s
per session.

**Corner detection and robustness** (`corners.detect_braking_corners`,
`events.braking_event`): see decisions.md. The pilot is unchanged (90/90 rows).
A first version moved some FP2 brake onsets by 153 m (brief brake releases);
fixed by merging brake runs without throttle opening in between.

**Dataset** (`09_build_dataset.py`): 30,441 (lap, corner) rows, 24,496 usable
(80 %; exclusions: 5,938 feed gaps, 7 without data); 4,497 laps, 25 drivers,
314 detected corners (5–11 per track), 46 sessions. Raw samples: 1,443,744
rows in `raw_samples.parquet` (36.9 MB, local only).

**EDA** (`10_eda.py`): laps per driver and session: median 5 (1–14).
Missing: full throttle 8 %, throttle pickup 5 % (clean rows). 798 values
outside physical limits before cleaning. Causes: wet sessions, flat-bottomed
fast corners, corner sequences, corners without throttle closing, and a few
broken laps → cleaning rules (decisions.md) → **21,493 clean rows, 44 dry
sessions**. Correlations of field-relative features are physically sensible:
min speed ↔ corner time −0.62, apex ↔ throttle pickup +0.57.

**Next (Phase 6, part 3):** H1 with all drivers (ICC per feature and corner
type), then H3: identification on held-out sessions with baselines
(majority, lap time only, raw stats) and our features; ablation; shuffled
labels.

---

## 2026-10-17 (later) — Phase 6, part 3: H1 with all drivers, H3 identification (development)

**Built:** `identification.py` (lap vectors per corner type, leave-one-session-out
with a leakage assert, scikit-learn pipelines fitted on training sessions only,
balanced accuracy / macro-F1, shuffled labels within sessions);
`stats.icc_from_groups` and `stats.icc_from_group_stats` (fast ICC, tested equal
to `icc_oneway`); `11_repeatability.py`, `12_identification.py`. 6 identification
tests, including a synthetic signature whose accuracy must fall in its
theoretical range (an upper bound catches leakage). scikit-learn 1.9.1 added.

**H1 (`results/11_repeatability/`), 21,493 clean rows:** lap-level ICC
0.15–0.58 (drivers clearly distinguishable on the same day); weekend-level ICC
0.04–0.40. Braking points are distinctive on the day but hardly persist (slow
corners: 0.45 vs 0.04); minimum speed persists best (0.23/0.30/0.40 slow/medium/fast)
and medium-corner throttle (0.38). Lap-to-lap spread is 5–25× the measurement
error: the limit is real variation, not the 4 Hz feed.
Mistake caught: the first weekend-level bootstrap resampled sessions,
duplicating identical driver means; estimates fell outside their intervals.
Fixed by resampling driver-seasons (sessions for the lap level). With group
summaries the run went from 9.6 min to 13 s (1,000 resamples).

**H3 (`results/12_identification/`), 3,873 laps:** teammates (20 team-seasons):
ours 0.685 [0.654, 0.716], weekend vote 0.763, lap time only 0.565 (ours better
in 18/20, Wilcoxon p = 0.0001), raw lap statistics 0.729 (ours better in 8/20,
p = 0.14), shuffled labels 0.500 (no leakage). Ablation: throttle carries the
most (without it 0.633). All drivers per season: ours 0.245 / 0.240 (chance
0.048 / 0.045), raw 0.326 / 0.287, lap time 0.079 / 0.087 (confounded by the car).
Investigated the raw baseline: the strongest single statistic is the share of
samples with the brake flag on (0.610 on average; Alpine GAS/OCO 0.92 and 0.88,
same sign in 94.7 % / 100 % of weekends); max speed alone 0.502. Driving habit or
the car's brake-sensor threshold? Can't be told with 2023–24 → H4.

**Verdict (development):** corner features carry a teammate signature that
generalises to unseen weekends (clearly above chance and lap time) but don't
beat simple whole-lap telemetry statistics. Part of any signature may be the car.

**Next (Phase 7):** H4 development on "same driver, same car, new year"
(2023 → 2024); write preregistration Part B (final H3 + H4 on 2025); Sadman
commits it; then the one-time 2025 run.

---

## 2026-10-18 — Phase 7, part 1: H4 development, preregistration Part B

**H4 development (`13_signature_stability.py`, 2023 → 2024, 20 drivers):**
season signatures (30 corner features, each weekend once) are stable: own 2023
signature ranks 3.05 of 21 on average (chance 11.0), first for 12 of 20,
permutation p = 0.0001. **Own 2023 closer than the 2023 teammate (same car)
for 17 of 20 drivers, sign test p = 0.0013**: the signature is more than the
car. Brake-flag share: correlation 0.95 between years; own closer than
teammate 15 of 20 (p = 0.021).
Correction during the run: the first version didn't match renamed teams
(AlphaTauri 2023 = RB 2024, Alfa Romeo = Kick Sauber), so BOT, ZHO, TSU and RIC
had no teammate (14 of 16, p = 0.0021; brake share 11 of 16, p = 0.105).
After mapping the renames (a factual correction, not a choice after seeing
results): 17 of 20 and 15 of 20.

**Built for the final run:** `signatures.py` (+ 5 tests, including a realistic
20-driver check and a no-signature control; a first 5-driver test was too
small: with 5 random drivers one feature's spread was tiny and noise got
magnified), `protocol.py`, `session_build.py`, `openf1.download_session`,
`experiments/14_final_2025.py` (guards: FINAL_TEST=1, preregistration committed,
run once). Dry-run on development data: all code paths work.

**Preregistration Part B written:** H3 replication (Wilcoxon, ours vs lap time,
p < 0.05) and H4 (5 changers, sign test, needs 5/5 for p = 0.031), with
secondary analyses and what can and can't be concluded.

**Next:** Sadman commits; then `$env:FINAL_TEST = "1"` and run
`14_final_2025.py` once (~45–70 min: download of ~24 sessions + analysis).

---

## 2026-10-18 — Phase 7, part 2: the one-time final test on 2025

**How it ran:** after Sadman committed Part B (`225385c`), `14_final_2025.py`
ran with `FINAL_TEST=1`. Attempt 1 crashed in the download step at session 17
(2025 Baku: OpenF1 has no lap rows, 404); no result had been produced. Fix:
`lap_table` returns an empty table, and the session is skipped (+ a test that
fails on the old code). Recorded in `docs/preregistration_deviations.md`
**before** the rerun. Attempt 2 completed. Data: 23 of 24 sessions built, Las
Vegas wet (dropped by the dry rule), so 22 dry sessions; 9,272 usable rows →
8,871 clean; 1,984 laps; 10 teams.

**H3 (primary) — replicated.** Teammate identification, leave-one-session-out:
our corner features 0.662 [0.634, 0.694] vs lap time only 0.575 [0.527, 0.626];
better in 8 of 10 teams, Wilcoxon p = 0.027. Secondary, as in development:
raw lap statistics 0.680 [0.621, 0.745], ours not better (5 of 10, p = 1.0);
weekend vote 0.746; shuffled labels 0.507 (pipeline OK); dropping throttle
features costs the most (0.592); brake-flag share alone 0.610 (development:
0.610). Ferrari (HAM vs LEC): raw statistics 0.87, ours 0.62.

**H4 (primary) — not supported.** For the 5 preregistered team changers, the
2025 signature was closer to their own 2024 signature than to the new
teammate's for **2 of 5** (Hülkenberg 0.69 vs 1.40, Tsunoda 0.84 vs 1.01);
closer to the new teammate for Sainz (1.26 vs 0.73), Ocon (1.35 vs 0.96) and
Hamilton (1.04 vs 0.99, nearly equal). Sign test p = 0.81. Secondary: the
brake-flag share stayed closer to the driver's own for 4 of 5 (p = 0.19); own
2024 signature ranked 1st (HUL), 2nd (TSU), 4th (HAM), 12th (OCO), 15th (SAI)
of 22. Drivers who stayed: own 2024 closer than old teammate for 10 of 11
(p = 0.006), replicating development (17 of 20).

**Found after the run:** Colapinto (Williams 2024 → Alpine 2025) changed teams
but was missing from the preregistered list (he showed up in the non-changer
check). Primary left as preregistered; deviation recorded.

**Exploratory (`15_final_exploratory.py`, not preregistered):** changers
derived from the data = the 5 + COL; with COL 3 of 6 (p = 0.66). **Control:**
the exact H4 comparison for the 10 drivers who stayed (own 2024 vs current
teammate, same weekends): own closer for 8 of 10 (p = 0.055; exceptions ALB,
whose new teammate is Sainz, and LAW, only 6 weekends in 2024). Changers 2 of
5 vs stayers 8 of 10: Fisher's exact p = 0.25, too few changers to tell.
Non-changer check without COL: 9 of 10 (p = 0.011).

**Verdict:** within a team, drivers have a measurable signature that
generalises to an unseen season (H3) and persists from year to year (10 of 11).
Whether it **follows the driver into another car** was not shown: 3 of 5
changers moved closer to their new teammate. The preregistered caveat applies:
this doesn't prove the signature is the car (drivers adapt to a new car), and
with 5 changers the test was weak. Both readings remain open.

**Next:** Phase 8 — report, README with results, frontend (Flask + vanilla JS
or Streamlit, to decide with Sadman), CI.

---

## 2026-10-19 — Phase 8, part 1: web app foundation, overview, lap compare

**Built:** a local web app (Sadman chose Flask + vanilla JS + any library):
`app/` (application factory, blueprints, JSON API), D3 7.9.0 and Barlow fonts
stored in the repo with their licences, `experiments/16_app_data.py` (exports
sessions, team colours from the OpenF1 driver list, corners, track outlines,
the hero laps and the H1-H4 headline numbers into `results/app/`).
Pages: **Overview** (hero replaying 2024 Abu Dhabi NOR vs PIA pole laps in real
time on a track drawn from the feed's own X/Y; results board; pipeline) and
**Lap compare** (any two kept qualifying laps 2023-2025: speed, gap, throttle,
brake, gear on one distance axis, braking-zone zoom, hover readout, track map
coloured by mini-sector winner). Checked by screenshots (Playwright + Edge) at
1440 px and 390 px.

**Found and fixed while building: the gap curve was noise.** The first version
interpolated time over the projected position `s_m`: a ±0.1 s sawtooth. Measured
on 2024 Abu Dhabi NOR vs PIA (official gap +0.209 s): with `s_m` jitter 0.041 s
and +0.290 s at the line; with integrated speed `d_m` jitter 0.007 s and +0.198 s;
fused coordinate 0.005 s but +0.281 s. Projected position carries a
lap-specific offset of a few metres (likely position-vs-car timing), which a
difference of two laps doesn't cancel; the drift of integrated speed is
common to both laps and does cancel. Fix: gap on `d_m`, charts on the fused
coordinate `d + moving_average(s − d)` (400 m). The page now prints the check
(curve at the line vs official lap-time gap). With the fix, 12 of 24
mini-sectors are within 0.02 s ("even").

**Open question (not checked yet):** if projected position carries a
lap-specific offset of a few metres, the fused window coordinate used for the
corner features (Phase 3) inherits it: that coordinate is d plus an offset
estimated from the window's position samples, and the half-split check
(1.15 m) can't see an offset shared by the whole lap. It would add lap-to-lap
noise to the position features (brake onset, apex, throttle pickup), which
makes the H1 repeatability numbers conservative, but would bias drivers only if
the offset depended on the car or driver. Evidence so far is one lap pair; a
check over many lap pairs (end-of-lap gap from s vs the official lap-time gap)
belongs to future work. The frozen results are not affected by this note.

**Tests:** 9 new (synthetic laps with a known 1.0 s gap, the Flask API on a fake
results folder; the gap test fails on the old `s_m` version). All 101 pass.

**Next (Phase 8, part 2):** corner lab (per-corner features, repeatability)
and signatures page (H3/H4 visual), then README, report, CI.

---

## 2026-10-19 (later) — Phase 8, part 2: Corner lab and Driver vs car pages

**Built:**
- **Corner lab:** a dot plot per braking zone and feature, with the per-lap
  measurement error drawn on the axis and H1 repeatability in words. It uses
  the committed datasets through `dataset.clean`, tested so the exact analysed
  rows are shown.
- **Driver vs car:** H3 per team for each season, with the lap-time baseline,
  raw statistics and corner features; the H4 scatter of changers plus the
  exploratory control; and a 30-cell signature "fingerprint" heat strip per
  driver.
- **Export** (`16_app_data.py`): `features.json`, `identification.json` and
  `signatures.json`. The signatures are rebuilt with the exact H4 steps, and
  the script asserts that all 16 drivers' distances match the frozen and
  exploratory results to 0.001 (they do).
- **Checks:** the chart colours (blue/orange) passed the dataviz palette
  validator on the dark surface; screenshots at 1440 px and 390 px, all four
  pages without horizontal overflow; 3 new tests (cleaning rules on the corner
  rows, optional exports, feature list in sync). All tests pass.

**Reading aids, not new results:** the pages only display exported numbers. One
check made while writing the guide: lap-to-lap spread is 2.9–28 times the
per-lap measurement error for all 21 measured (feature, corner type) cases
(`results/11_repeatability/summary.json`).

**Next (Phase 8, part 3):** README with results, a short report, CI (GitHub Actions).

---

## 2026-10-19 (final build) — Phase 8, part 3: README, report, CI, handover

**Built:**
- **Generated documents.** `README.md` and `docs/report.md` are rendered from
  templates (`docs/templates/*.j2`) by `experiments/17_write_docs.py`. Every number
  comes from the results files through `collect_numbers()`, and a placeholder
  without a number is an error (Jinja2 StrictUndefined). All numbers are also
  saved to `results/report_numbers.json`. `tests/test_docs.py` re-renders the
  documents and fails if the committed files differ. Checked: it fails after a
  one-number hand edit of the README.
- **Report:** about 2,900 words, written for a faculty reader: abstract, data,
  measurement science, statistical design, results H1–H4 with both deviations,
  discussion, limitations (including the open position-offset question),
  references.
- **CI:** `.github/workflows/tests.yml` (Python 3.13, pinned requirements, pytest).
  Checked before adding: the suite passes in a fresh clone without any
  gitignored files, and a dry-run resolve finds Linux/Python 3.13 wheels for all
  58 pinned packages.
- **README screenshots** of the four app pages (`docs/images/`).
- **Related work:** Enev et al. 2016 (PoPETs) and Bell et al. 2016 (JQAS) were
  verified by web search, and only verified works are cited.
- **Handover:** the local study notes cover the video shot list, pitch, faculty
  email, CV lines, the update loop and what is most likely to break, with a task list
  for working alone.

**Wording checks made while writing:** balanced accuracy is not described as "the
share of laps"; "own signature closest" was changed to "closer than the
teammate's" (rank 1 only for 12 of 20); the 25.1 m filter shift is for the middle
of a braking event.

**State:** Phases 0–8 complete. 106 tests pass.

---

## 2026-10-20 — Replay controls, overview gap fixed, readability pass

- **Bug found and fixed:** the overview hero's live gap used projected position
  `s_m` (the Lap compare bug of 2026-10-19 had survived there). Measured on the
  hero laps: with `s_m` the gap ranged +0.051 to +0.465 s and read +0.290 s at the
  line; with `d_m` it ranged −0.059 to +0.223 s and read +0.198 s (official
  +0.209 s). `hero.json` now carries `d`, and the gap uses it.
- **Replay** (`app/static/js/replay.js`) on the overview and Lap compare:
  play/pause, ×1/×2/×4, a timeline, click-to-jump on the track and on the charts.
  On Lap compare there are position lines in every chart and a readout of the gap
  in seconds and metres. With reduced motion, nothing moves until the viewer
  presses play.
- **Readability:** a line legend on Lap compare, a mark key on the Corner lab, and
  evidence links from the results board to each hypothesis's page.
- Checked in Edge via Playwright: ×4 advanced 8 s in 2 s, click-to-jump worked on
  the track, chart and map, and there were no page errors.

---

## 2026-10-20 (later) — Method page: the measurement science as live charts

- **New page** `/method` (`app/templates/method.html`, `app/static/js/method.js`).
  Its data come from `method.json`, written by `16_app_data.build_method`: the pilot
  interval histogram; one synthetic braking event through each filter (the
  02_group_delay_demo functions; this corner's shifts match the 200-corner means, e.g.
  causal moving average +24.9 m here vs +25.1 m on average); every estimator's Monte
  Carlo error; the hero lap's position − integrated offset and the gap from each
  coordinate; and the cleaning funnel.
- **Wording corrected:** the slow difference between position and integrated distance
  is not a steady drift. On the hero lap it wanders from −3.7 to +14.1 m (range 17.8 m)
  and changes by 11.8 m from start to end (the "~12 m" quoted before). The
  `fused_distance` docstring, the study notes and the page now describe it this way.
- **Links:** the overview's "How it works" points to the Method page, and the README
  table shows it. Checked at 1440 px and 390 px (estimator chart and cleaning funnel
  re-laid out for phones).

---

## 2026-10-26 — Day 1 of the extension: 2026 locked in the code

- **Next phase planned:** H5 (does a driver's signature survive the 2026 new car
  generation?) plus a second H4 test with the 2026 team changes, planned on
  2023–2025 data, preregistered as Part C, then run once on 2026.
- **Before anything else, the 2026 season was frozen.** `check_not_frozen` now
  refuses each held-out season unless its own switch is set (2025: `FINAL_TEST`,
  2026: `FINAL_TEST_2026`). Checked first: no 2026 file in the OpenF1 cache, no 2026
  row in any cached session list, and no 2026 FastF1 folder.
- **Tests:** `test_2026_is_held_out_with_its_own_switch` (the 2025 switch must not
  open 2026) and `test_openf1_refuses_2026_before_any_download`; both fail on the
  previous code. 108 tests pass.

---

## 2026-10-27 — Day 2: literature search, part 1

- **Searched** (general web search, 7 queries; logged in `docs/related_work.md`) and
  **verified citations** for 9 new items: Hallac et al. 2016 (driver identification
  from a single turn: turns separate drivers better than straights), Chen, Cho & Shin
  2017 (Dri-Fi: 74–91 % from one turn for 12–5 drivers), Remonda et al. 2021 (PLOS ONE,
  simulator), van Kesteren & Bergkamp 2023 (JQAS: ~88 % of race-result variance is the
  constructor), Lindner et al. 2026 (arXiv: state-space model on qualifying lap times;
  driver abilities more stable than constructor abilities), Eichenberger & Stadelmann
  2009, Löckel 2022 (thesis exists; method details still to check), three CAN-bus
  identification reviews/datasets, and the authors of the IJMO 2026 clustering paper
  (Taylor & Secco).
- **Unverified, marked ⚠️:** Phillips 2014 (only from other papers' reference lists),
  the details of Löckel's method, two sim-racing items.
- **Gap, as far as these searches go:** no study found that identifies drivers from
  real F1 telemetry on held-out sessions, quantifies corner-feature error at ~3.7 Hz,
  or tests driver vs car at the level of style (the driver-vs-car papers model
  results). To be confirmed with Scholar/Semantic Scholar/arXiv and forward citations
  (Day 3) before any novelty claim.

---

## 2026-10-28 — Day 3: literature search, part 2, and a related-work section

- **Academic indexes:** Semantic Scholar (3 searches answered; then its free tier
  returned "too many requests") and OpenAlex (3 searches + citation lookups).
- **Forward citations:** none of the 126 papers in OpenAlex that cite Hallac et al.
  2016 (driver identification from a single turn) applies it to racing. Van Kesteren
  & Bergkamp 2023 has 3 citing papers; the one about F1 compares results metrics.
- **Pass 1 (abstracts) read:** Hallac et al. 2016 (venue verified: IEEE ITSC 2016,
  953–958), Girma et al. 2019, Lindner et al. 2026, the 2025 Frontiers paper (it is
  pit-stop prediction, not driver identification: the ⚠️ is resolved), and the 2026
  scoping review of AI in motorsport (Lucaciu & Győrödi): its abstract lists six
  domains and does not mention driver identification or driving style.
- **New items:** sim-racing driving-style fingerprinting (Vogel et al. 2022),
  smartphone identification from one turn (Tahmasbi et al. 2018), transformers for
  driver identification (Govers et al. 2024), an Elo method separating car and driver
  (Xun 2024), braking-point estimation for racing cars (Peitzmeier et al. 2022), and
  others; Phillips 2014's citation is now verified (DOI 10.1515/jqas-2013-0031).
- **Report:** new Section 2, "Related work" (identifying drivers; style in racing;
  driver vs car; the gap, stated as what the searches found), 12 new references,
  sections renumbered. Only verified works are cited; literature figures are quotes.
- **Before any novelty claim:** read the full scoping review and the five closest
  papers (pass 2); Google Scholar by hand.

---

## 2026-10-29 — Day 4: a method to measure the position offset (synthetic first)

- **New function** `quality.start_offset(s, d)`: the median of projected position minus
  integrated distance over the first 300 m after the line, where integrated speed has
  had no time to drift. A lap-specific offset shows as a non-zero median.
- **Tested on synthetic laps** at realistic speed, sampled like the feed, with known
  offsets (−6, 0, +5 m) and drift (0.25 %, 0.5 %): averaged over 30 laps the estimate
  hits the true offset apart from a small, predictable drift bias of −drift × 150 m
  (worst error 0.41 m over 60 cases and 10 seeds); one lap's estimate scatters by
  0.82–0.97 m (the noise floor); projection glitches are ignored.
- **Bias found while testing** (and documented rather than hidden by a looser
  tolerance): integrated speed drifts a little even inside the window, so the estimate
  is low by about drift × 150 m (−0.4 m at the feed's ~0.25 %).
- **Guard:** the obvious shortcut (average position − integrated distance over the whole
  lap) is off by more than 5 m at 0.5 % drift; the test checks this, so nobody
  "simplifies" to it.
- **Experiment design written down before running** (decisions.md, four questions with
  decision rules). Tomorrow: run it on all 2023–2025 kept laps.

---

## 2026-10-30 — Day 5: the position-offset check on every 2023–2025 lap

`experiments/18_position_offset.py`, rules fixed on 2026-10-29. 6,544 laps
(14 samples per 300 m start window, median line speed 296 km/h). The noise floor used
the scatter measured on the real feed (2.39 m per sample): 0.75 m per lap.

| Question | Result |
|---|---|
| Q1 offsets beyond noise? | **Yes**: median within-session SD 5.5 m, within driver-session 4.4 m, vs a 0.75 m noise floor |
| Q2 whose offset? | 57 % between sessions, 9 % between drivers within a session, 34 % lap to lap |
| Q3 explains the line-gap error of projected position? | **Yes**: slope −0.84 [−0.85, −0.82], r = −0.73, 15,326 lap pairs |
| Q4 leaks into corner features? | **No**: pooled slope 0.006 [−0.006, 0.017] (brake onset 0.018, slowest point 0.006, throttle pickup −0.008); minimum speed (control) r = 0.06 |

**Consequence (rule fixed in advance):** Q4 fails, so no correction variant for 2026; the
frozen results are unaffected.

**Exploratory, not preregistered:** if the "offset" were a lap-start timing error
(integrated distance is counted from the reported lap start, accurate to ~0.1 s on
OpenF1), its spread in metres should grow with the speed at the line. Across 69 sessions
it doesn't (r = 0.01); line speeds vary too little between tracks for this to be a strong
test. The cause stays open.

**Correction of an earlier claim:** "integrated distance ends within ~0.01 s of the
official gap" (2026-10-19) was one lap pair. Across 15,326 pairs the median error at the
line is 0.064 s from integrated distance and 0.061 s from projected position.
Integrated distance's advantage is smoothness (jitter 0.007 s vs 0.041 s), not accuracy
at the line. Corrected in engineering_notes.md and the study notes; the report now
states the measured numbers.

---

## 2026-10-31 — Day 6: the 2026 car rules, and what they could do to our features

`docs/regulations_2026.md`, written from the FIA texts (Section C Issue 17,
Section B Issue 07, the June 2024 announcement) and nothing from the 2026 season.

**What changed** (checked in the texts): shorter (≤ 3400 mm) and narrower (1900 mm)
cars, about 30 kg lighter, narrower tyres; downforce −30 % and drag −55 % (FIA
targets); active front and rear wings (Corner Mode / Straight Mode, ≤ 400 ms to
switch, only in FIA activation zones, commanded by the driver) instead of DRS; engine
about 400 kW + electric motor 350 kW (was 120 kW), no MGU-H, at most 8.5 MJ recovered
per lap. Electric power falls with speed: P = 1800 − 5·v kW below 340 km/h without
Overtake (300 kW at 300 km/h, zero at 345 km/h), 7100 − 20·v with it (full 350 kW up
to 337.5 km/h). Our reading of B7.2.2(a) and B7.2.3(b): in qualifying, Overtake is
active all the time.

**What it could do to the features** (hypotheses, not data): entry speed 200 m before a
corner is now partly set by a team's energy plan, so it may become more "car" than
"driver". Brake onset may be harder to measure if cars already slow down before
braking (lift and coast, superclipping). Corner types (120 / 200 km/h thresholds) may
change with less downforce. Field-relative features remove what every car shares, and
teammate comparisons remove what the car adds.

**Found while checking:** OpenF1 describes `throttle` as "percentage of maximum engine
power being used". The project has treated it as pedal position. In 2026 the two can
differ (power cut while the pedal stays down). This is open: Part C should keep throttle
features separate so this can't decide the overall result.

**Inputs for Day 8 (H5 design):** the 2024 → 2025 carry-over as the no-rule-change
baseline; a proposed split into energy-sensitive features (entry/exit speed, full
throttle, corner time) and driver-control-point features (brake onset, minimum speed
and its position, throttle pickup); how to type 2026 corners; a synthetic check of the
brake-onset estimator with a coasting phase.

---

## 2026-11-01 — Day 7: licence, citation file, README and report polish

**Licence:** MIT for the code (`LICENSE`); CC BY-NC-SA 4.0 for derived data and figures
(`results/LICENSE.md`), because that is OpenF1's licence for its data (decisions.md).
`CITATION.cff` added and validated.

**Polish, from a full read of the report and README:**
- "the official live-timing feed through two public interfaces" → read through two
  free, **unofficial** interfaces.
- 2023–2024 sessions: "47 sessions" → 47 listed, 46 with data (the 2023 Imola weekend
  was cancelled), as the 2025 sentence already did for Baku.
- The lap rules now name "not an out or in lap".
- **Download time measured, not guessed:** the README and report said "about an hour",
  while the script docstring and `docs/sources.md` said "~1.5 hours". The log
  (`results/08_download/download_log.csv`, column `seconds`) gives 68 minutes for 47
  sessions, median 92 s per session. The docs now take the number from the log (new
  `data.download_minutes` in `17_write_docs.py`).
- A blank line produced by a template comment under "2. Related work" removed (`-#}`).
- README gets "Licence and citation"; the report gets a "Licences" paragraph and the
  data licences in its references; `docs/sources.md` gets a licence table.

---

## 2026-11-02 — Day 8: H5 design and power

`docs/h5_design.md` (draft of Part C) and `experiments/19_h5_power.py`, development data only.

**Design in one line:** for each driver in both 2025 and 2026, is the 2026 signature
closer to their own 2025 signature than to their 2025 teammate's (same car, built on the
weekends they shared)? One-sided sign test. The reasoning is in the design file. Anything
the new car does to a whole team can only push this towards 50/50.

**Measured today:**
- Baselines without a rule change: 17 of 20 (0.85, exact 95 % interval 0.62–0.97) for
  2023 → 2024; 10 of 11 (0.91, 0.59–1.00) for the 2024 → 2025 stayers.
- At most 21 drivers can take part: all 21 drivers with ≥ 5 dry 2025 weekends had a
  teammate sharing ≥ 5 weekends.
- Power (new `signatures.sign_test_threshold` / `sign_test_power`, tested against a
  worked example and 20,000 simulated studies, and checked to fail on two off-by-one
  versions): n = 14–20 → 0.85–0.96 at q = 0.85, 0.36–0.53 at q = 0.7. Power isn't
  monotone in n (18 drivers need 13, p = 0.048; 20 need 15) because the test counts
  whole drivers.

**Changed in the plan:** Day 10 is now the synthetic coasting check, which Part C needs.
The teammate-relative features move to the exploratory days. The README's experiment
range is now computed by `17_write_docs.py`.

---

## 2026-11-03 — Day 9: the H5 comparison, a scaling bias, and the development baselines

**Part 1: the function and its tests.** `signatures.own_vs_past_teammate`: the target-season
signature vs the driver's own reference-season signature and the reference-season
teammate's, both built on their shared weekends. Synthetic laps (car + personal offset
+ noise, a new car in the target season):
- A personal signature is found through a new car (> 0.85).
- A car-only world is a fair coin.
- Full-season references fake a "yes" when the teammate drove 5 of 12 weekends
  (0.71–0.79 over six seeds).

**A bias the tests found that the design hadn't predicted:** even with shared weekends,
car-only gave 0.43 over 1,500 drivers (−5.3 standard errors). The teammate's noisy
signature was part of the spread used for the z-scores, so it shrank the distance on the
feature where it was farthest out. Leaving the pair out of the spread: 0.493 (asymmetric
teammate) and 0.497 (full-season teammates). Both new tests fail on both broken versions.
Logged in engineering_notes.md.

**Part 2: development run** (`experiments/20_h5_development.py`), all 30 features:
- 2023 → 2024: 16 of 20 own past closer (0.80, 0.56–0.94), p = 0.006. The H4-style
  number was 17 of 20.
- 2024 → 2025: 15 of 16 (0.94, 0.70–1.00), p = 0.0003, including 5 of 6 team changers
  (all but HAM).
- Full-season references would give 16 of 20 and 14 of 16.
- Power at these rates with 14–21 drivers: 0.70–0.89 (at 0.80), ≥ 0.99 (at 0.94).

**Part 3: secondary versions:** control points 15/20 and 12/16; energy-sensitive 14/20
and 11/16; no throttle 17/20 and 15/16. The groups are weaker than all 30 (fewer
features); control points are a little ahead, but within noise.

**Interpretation, development only:** the changers' 5 of 6 is not a contradiction of the
frozen H4 "no" (2 of 5). H4 asked "own past or NEW teammate?"; this asks "own past or OLD
teammate?". A style that moves towards the new car but keeps more of its own past than
the old teammate's gives exactly this pair of answers. This is a hypothesis for the
2026 write-up, not a result.

---

## 2026-11-04 — Day 10: the coasting check, and checks on my own numbers

**The question:** in 2026 a car may already be slowing before the brake goes on (lift and
coast, or superclipping). Does the brake-onset estimator still work? The rule (8.4 m) and
the six scenarios were written into decisions.md before the run.

**Physics added** (`synthetic.py`, defaults unchanged): an optional pre-braking phase
(`pre_brake_accel`: "lift" = throttle closed and harvesting; "superclip" = full throttle
with the motor taking 100–350 kW off a 400 kW engine), and 2026-like aero (downforce × 0.7,
drag × 0.45). A fingerprint of 15 seeded corners was identical before and after the
change, so Phase 2's numbers stay valid.

**Result** (`experiments/21_coasting_check.py`, 1,000 corners per cell, 18 cells):
- Pipeline check: the Phase 2 car gives 4.28 / 3.31 / 4.01 m (Phase 2: 4.21 / 3.44 / 4.23).
- Worst case: 4.89 m (2026-like car with lift and coast, medium corners), under 8.4 m.
  Guessing the middle of the off→on interval gives 6.5–7.8 m, so the speed curve still
  carries information.
- **Consequence: nothing changes.**
- **The bias moves:** +2.3…+3.4 m without coasting (the brake force takes a moment to build
  up), −0.8…−2.4 m with coasting. The same true brake point therefore reads 3.9–4.7 m
  differently with and without coasting. Coasting by a whole team only dilutes H5; coasting
  that differs between teammates would look like a brake-onset difference.

**Checks on my own numbers (asked for on 2026-11-03):**
- `tests/test_cross_checks.py`: the sign test, its power, the exact permutation test,
  Benjamini–Hochberg and the ICC agree with SciPy on hundreds of inputs, and Holm agrees
  with a second textbook version. Three deliberate slips (no monotone step in BH, a
  one-short tail in the sign test, the wrong group size in the ICC) each make a test fail.
- `tests/test_design_numbers.py`: every number in `docs/h5_design.md` is rebuilt from the
  results files. The first version only checked that the right phrase appeared somewhere,
  and a deliberate test showed that a mistyped second copy of "0.56–0.94" would slip
  through. Now every "k of n" and interval in the file must come from a result, and single
  mistyped copies of numbers quoted 2–3 times are caught.
- The synthetic bias numbers from Day 9 (0.43 / 0.493 / 0.497) came from scratch scripts.
  They are now `experiments/22_h5_null_check.py` (`results/22_h5_null_check/`), which
  reproduces them exactly.
- **Correction:** the 2026-11-03 entry says full-season references gave "0.71–0.79 over six
  seeds". That was measured with the old (biased) scaling. With the current code it is
  0.71–0.80 (0.73 over 1,500 drivers). Fixed in engineering_notes.md and the test docstring;
  the 2026-11-03 entry is left as it was written.
- Two numbers I typed today were wrong before the checks: a docstring said 43.7 m/s² and
  −5.1 m/s² (the code gives 43.6 and −5.16), and the design file said the bias went from
  "+2.4" (it is +2.3). All three were corrected before the end of the day.

**Verified:** 137 tests pass; the new tests fail on the broken versions they guard
against (two for the H5 scaling, three for the statistics, five single-copy typos in the
design file); both figures were looked at and fixed (dot order, legend placement); every
number in this entry was read from `results/21_coasting_check/`,
`results/22_h5_null_check/` or the code, not typed from memory.

---

## 2026-11-04/05 — Day 11: the one-time 2026 script, rehearsed on 2024 and 2025

**Part 1, building blocks:**
- `teams.py`: team lineages by keyword, so renames and sponsors don't matter; unknown names
  stop the script.
- `quality.feed_check`: channels, empty values, value ranges, sampling.
- On real data, the team map finds exactly the six 2024 → 2025 changers, Colapinto
  included. Bearman (1–1 tie, two 2024 weekends) is not eligible.
- The feed check FAILED on the real 2023–24 feed at first: 26 % of throttle and brake
  values were 104, the feed's "no value" marker in the garage. The check now looks only
  inside kept laps, and both seasons pass.
- Reference sampling 2023–2025: median 0.240 s in every session, 100 % on the 40 ms clock.

**Part 2, the script:**
- Four phases, each finished before the next: download → checks → build → analyse.
- All results come from `h5_protocol.py`.
- Guards include "the code is committed".
- 10 tests. Removing any of four guards makes one fail.
- One of my tests was wrong (it expected a session 23 h old to be included); the code
  was right.

**Part 3, dry runs:**
- **2025** (analysis only, from the saved data): H5 15 of 16 = experiment 20, and the
  secondary sets match (12, 11, 15 of 16).
- **2025 with Part B's spread:** H4 gives 3 of 6 changers and 8 of 10 stayers, the frozen
  numbers. All 16 drivers' distances match the frozen files to the last stored decimal
  (largest difference 0.0000497; the files keep 4 decimals), with the same teammates and
  the same verdicts.
- **2025 with the pair left out** (the 2026 rule): the same counts, so no verdict changes.
- **2024, full path from the cache:** 24 sessions downloaded and checked (feed ok, no
  unknown team names) and rebuilt. The rebuilt dataset is **bit-identical** to the one
  from 2026-10-17 (15,129 rows, 12,749 usable, largest feature difference 0.0). H5 gives
  16 of 20 = experiment 20.
- **Development observation:** in the H4 comparison (own past vs the CURRENT teammate on
  the same weekends), the 2023 → 2024 stayers give only 11 of 20, against 8 of 10 for
  2024 → 2025. That comparison leans towards the teammate, as the design said. It is the
  baseline the 2026 changers will be read against.

**Verified:**
- 160 tests pass.
- The guards were broken four ways and each was caught.
- The team map and feed check were run on real 2023–2025 data.
- The 2025 dry run was compared with experiment 20 and the frozen files per driver.
- The 2024 rebuild was compared row by row with the original dataset.
- Every number above was read from `results/final_2026_dry_run/`, `results/20_h5_development/`,
  `results/15_final_exploratory/` or the console output of those runs.

---

## 2026-11-06 — Day 12: Part C, a fresh-eyes review, and a bias it found

**Part C** is generated from a template: every result number from a results file, every rule
from the code, frozen once committed. New experiment `24_dry_run_checks.py` saves two checks
that existed only as console output on Day 11: the rebuild is bit-identical, and the frozen H4
distances are reproduced. It also stores the SHA-256 fingerprints of the 2025 reference files.

**A tyre-label check** was added while writing the data rules. `clean()` keeps only
SOFT/MEDIUM/HARD, so a new 2026 label would have dropped every lap without a word. 2024
passes (no unknown labels, 0 % empty).

**The review** (separate reviewer, read-only, no shared context) found 9 groups of issues; all
were checked before fixing (decisions.md, 2026-11-06). The main one:
- **Unequal laps per weekend can fake a "yes".** Car-only, the surviving driver with 6 laps a
  weekend against a teammate with 2: all laps give 0.734 "own closer" over 1,500 drivers
  (z = +18); equal laps (the smaller count, each driver's first laps) give 0.497. The rule is
  now part of H5.
- With it, development gives 2023 → 2024 16 of 20 (unchanged) and 2024 → 2025 **14 of 16**
  (was 15 of 16). Secondary: control points 15/20 and 11/16; energy-sensitive 14/20 and 12/16;
  no throttle 16/20 and 12/16.

**Dependence (case G):** in 300 car-only studies of 20 drivers, the sign test was "significant"
0.7 % of the time; 71 % of teammate pairs split one-and-one; the count variance was 3.06
against 5.00. So H5's test is conservative.

**Both dry runs repeated** with every change: 2024 (full path) 16 of 20 and 2025 14 of 16, both
equal to experiment 20; the rebuild is still identical; the frozen H4 distances still match.

**Verified:**
- 174 tests pass.
- Every reviewer claim I acted on was reproduced first: team-name mislabels, the crash with
  no eligible driver, the lap bias (0.744 vs 0.510 in my own simulation, before case E/F).
- Six of today's protections were broken on purpose, and each made a test fail: equal laps,
  renamed finished folder, half-written results, the cutoff wait, the Part C freeze, ambiguous
  team names.
- The numbers test caught the stale development numbers in h5_design.md and one stale number
  in my own new sentence.
- Part C was read in full after generation.

**Part C committed and pushed:** commit `f653d49` (2026-11-06 01:34 +06:00), on GitHub. After the
commit, the 2026 script's guards report only "FINAL_TEST_2026 is not 1" and "too early (from
2026-11-07 00:00 UTC)"; regenerating the documents changes no file (the frozen Part C is
accepted unchanged); 174 tests pass. No 2026 data has been loaded.

---

## 2026-11-07 — Day 13: the one-time 2026 run, attempt 1 stops at the feed check

**The run** started at 08:41 UTC after commit `f653d49`, with all guards passed. It downloaded
21 sessions with no errors. Phase 2 then stopped it:
- **Failed:** throttle in range 98.99 % and brake 0/100 98.87 % (rule ≥ 99.9 %).
- **Passed:** everything else. Sampling was as in 2023–2025 (median 0.240 s, 99.98 % on the
  40 ms clock, 3.74 samples/s), all 11 team names were known (with Audi and Cadillac), and
  all tyre labels were known.
- **No feature or result** was computed.

**Diagnosis** (`25_feed_check_2026_diagnosis.py`, the two failing channels only): every
out-of-range value is 104, the "no value" marker:
- 5,808 throttle and 6,496 brake samples of 576,625 (1.13 % with one or both);
- Suzuka 8.3 %, Shanghai 8.0 %, Monza 1.1 %, others ≤ 0.29 %;
- in 2023–2025 it was 0.015 / 0.006 / 0.007 %.
The features would have read it as full throttle and brake on. Sakhir and Jeddah have no
kept laps in OpenF1.

**Addendum 1** (agreed with Sadman): 104 inside a kept lap is a missing sample, removed before
the features and before the check. Rehearsed on 2024: 92 samples removed, 18 of 15,129 rows
changed, usable 12,749 → 12,736, checks passed, H5 16 of 20 as before.

**Verified:**
- 177 tests pass. The new rule's test fails when the rule is removed from `slice_lap`.
- Generating the addendum left Part C byte-identical (the diff is only the 45 addendum lines).
- The attempt folder had no result file before it was renamed `final_2026_attempt_1`.
- I corrected one figure of mine: the deviation record first quoted per-session shares from a
  scratch measure (the mean over the two channels); it now uses the saved measure (samples
  with either marker).

---

## 2026-11-07 — Day 13–14: the one-time 2026 test, attempt 2 (after Addendum 1)

**Run:** after commit `ac3a793`, with the same cutoff and the same 21 sessions. All checks
passed (6,539 marker samples removed). 19 sessions were built, giving 1,751 laps and 7,491
clean rows.

**H5 (primary): not supported.** 13 of 19 drivers own past closer (0.68, 95 % 0.43–0.87),
p = 0.084; 14 were needed.
- Development without a rule change: 16 of 20 and 14 of 16.
- Secondary sets: control points 12, energy-sensitive 13, no throttle 12 of 19.
- As preregistered, this "no" can't tell a weakened signature from a lost one.

**H4 (secondary):** only one eligible 2026 team changer (HAD), so it is descriptive (0 of 1).
TSU (Red Bull Racing → Racing Bulls) has 3 weekends in 2026, so he is not eligible. Stayers
gave 5 of 18 (in development: 11 of 20, 8 of 10).

**Corner types per session**, 2025 → 2026: slow 3.17 → 3.84, medium 2.74 → 2.47, fast
0.87 → 0.58. That is the direction expected with less downforce (descriptive).

**Seen in the per-driver table (to be looked at only as exploratory):** of the 9 pairs of
2025 teammates both compared, 6 split one-and-one. That is the negative dependence measured
in advance (71 % on car-only synthetic data), and it is why the sign test is conservative.

**Verified:**
- The guards passed for attempt 2, and afterwards the script refuses to run even with the
  switch set ("already been run").
- Every number above was read from `results/final_2026/summary.json`, `checks.json` and the
  per-driver CSVs, and the console log is kept as `results/final_2026/run_attempt_2.log`.
- Nothing was re-run or adjusted after the result.

---

## 2026-11-08 — Day 15: the 2026 result in the report and README

**Done:**
- `experiments/27_final_2026_figures.py` reads only the frozen `results/final_2026/` files. It
  re-checks every frozen block (H5: four feature sets; H4: changers and stayers) against its
  per-driver table with SciPy's binomial test, an independent implementation. All six match.
  It also draws `final_h5.png` (per driver, plus the share with and without a rule change) and
  counts the teammate pairs as an exploratory description.
- `17_write_docs.py`: `collect_h5_numbers()` takes every 2026 number from the results files.
  It asserts four things:
  - experiment 27 found no mismatch;
  - the markers diagnosed in attempt 1 equal the markers removed in attempt 2 (6,539);
  - both attempts kept the same laps;
  - every driver who was not compared is not compared for the stated reason.
- Report, generated from the template:
  - abstract and H5 in the introduction;
  - data: cutoff, 21 sessions listed and 19 built, 1,795 kept laps, 1,764 with usable car
    data, 1,751 with a clean corner, and the 104 marker;
  - methods: the three H5 rules and why, the null check, dependence;
  - Section 6.5: the table against development, what the "no" means, the figure, the
    exploratory pairs, H4 on 2026, corner types;
  - deviation 3, discussion, limitations, conclusion, reproducibility.
- README: H5 row, plain-words bullet, Part C and Addendum 1 commits, frozen test sets,
  repository map, limitations.
- `docs/sources.md`: the 2026 download, laps and cleaning.
- New `tests/test_final_2026_results.py`, 3 tests: frozen numbers against their tables, the
  re-check catches each kind of error, and the verdict follows Part C's rule.

**Results as written:**
- H5 is not supported. 13 of 19 drivers' own past was closer (0.68, 0.43–0.87, p = 0.084,
  14 needed), against 16 of 20 and 14 of 16 in development.
- Power with 19 drivers is computed from rates fixed before the run, not from the observed
  share: 84–98 % at the development rates, 47 % at 0.7.
- Exploratory pair counts: 9 pairs of 2025 teammates were both compared. 6 split
  one-and-one, 3 both went to the own past, 0 both to the teammate. The 13 are therefore
  6 (split pairs) + 6 (3 pairs) + 1 (VER, whose 2025 teammate TSU was not compared).
- Not compared: BOT, HIR, LIN and PER have no 2025 qualifying data; TSU has 3 weekends in
  2026.

**Found today:** 30 kept laps lost all usable car data once the 104 samples were removed
(Shanghai 21, Suzuka 7, Mexico City 1, Monza 1).
- This is the rule working as written: a lap needs at least 10 car samples, with samples on
  both sides of its start and end.
- It is not a deviation, but it had not been reported. It is now in the report.
- Day 16 will check which drivers lost those laps.

The same distinction already applied to 2023–2024, so the wording was fixed there too:
- 4,500 laps were kept, 4,499 had car data, and 4,497 had at least one usable corner pass.
  (Corrected on Day 17 by Audit I: this line first said "4,497 reached the dataset", but
  every kept lap has dataset rows.)
- The report used to call 4,497 "kept laps"; it now gives both numbers, generated.

**My mistakes today:**
- The first version of experiment 27 used a one-sided interval. The re-check caught it
  (all six intervals disagreed); there is an engineering note.
- A mutation test that did not mutate: making ALB's own distance larger left ALB's "no"
  valid. It was caught because the test failed on correct code; it now swaps the two
  distances.
- I wrote "most of them at Suzuka, Shanghai, Monza 1.1 %". Those are the highest shares per
  session, not where most markers were. Caught by reading the rendered diff.

**Verified:**
- 180 tests pass (177 + 3 new).
- The new re-check test fails with the one-sided interval; the file was restored
  byte-identical.
- Regenerating left `docs/preregistration.md` byte-identical (SHA-256 `bc8c2182…`
  before and after), so Part C and Addendum 1 are untouched.
- I read the full rendered diff of the report and README. Every 2026 number there comes
  from `results/` through `collect_h5_numbers()`.
- I looked at the figure and fixed two faults: the legend colours, and grid lines through the
  bars.
- Lap counts were recomputed:
  - kept laps 1,795: `sessions_2026.csv` and both download logs agree;
  - lap table 1,751: clean rows grouped by lap.
- `docs/sources.md` is hand-written; its numbers were copied from `sessions_2026.csv`, the
  download logs and `summary.json`. The Day 17 audit should check them by script.

---

## 2026-11-09 — Day 16: two exploratory follow-ups to the 2026 test

Both are labelled exploratory. Their rules were written in `docs/decisions.md` (2026-11-09)
before either script ran, and neither can change the frozen verdict.

**E1. The 30 laps lost to the marker removal** (`experiments/28_lost_laps_2026.py`). It
reads only the cache; the network call is replaced by one that raises.
- Every kept 2026 lap went through `slice_lap` with and without Addendum 1's rule. The counts
  equal both frozen download logs: 1,794 laps with data without the rule, 1,764 with it,
  30 lost.
- The 30 laps belong to 22 driver-sessions. The most for one driver at one session was 3
  (VER at Shanghai, 7 kept). No driver lost a whole weekend.
- Reasons: 28 lost the samples around the lap's start or end; 2 kept fewer than 10 samples.
- Shanghai (0.44) and Suzuka (0.49) also have the lowest share of usable corner passes; the
  other sessions range 0.54–0.70. That would fit removed samples leaving gaps inside corners,
  but this was not checked directly.
- Sensitivity check: H5 without Shanghai and Suzuka is still 13 of 19, and no driver's answer
  changes. Recomputed with all sessions first, it reproduced the frozen table: the same
  answers, distances at most 0.00034 apart. The difference comes from the saved dataset's 3
  decimals; there is an engineering note.

**E2. Teammate-relative signatures** (`experiments/29_teammate_relative.py`).
- New functions in `signatures.py`, with tests in `tests/test_teammate_relative.py`:
  `cosine_similarity`, `shared_weekends`, `weekend_differences` (equal laps) and
  `pair_persistence`.
- The idea: two teammates on the same weekend share the car, so the difference between them
  rejects the car, the way a differential amplifier rejects common-mode signal. For pairs of
  teammates in both of two seasons, the cosine between the two seasons' standardised
  difference vectors measures whether the difference points the same way.
- Results:
  - 2023→2024: 9 of 10 pairs positive, median 0.51;
  - 2024→2025: 2 of 2, median 0.45;
  - 2025→2026 (new rules): 6 of 8, median 0.32, with ALB/SAI and ANT/RUS reversed.
- Reading: closer to "weakened" than to "lost", but it is a hint. There are 8 pairs, no
  preregistration, and ANT, BEA and BOR were in their first full season in 2025.
- Changed from the first plan (subtract the team median, re-run H4): with two
  drivers that compares a vector with its own mirror image. The reasons are in the decision
  entry.

**Report and README:** new Section 6.7 (both analyses, a table and the figure), one sentence
in the discussion, an updated future-work line, and one labelled line in the README. All
numbers are generated (`collect_exploratory_2026`).

**My mistakes today:**
- I expected the recomputation to match the frozen distances to 4 decimals. The saved
  dataset has 3, so the check failed. I diagnosed it and widened the check to "same answers,
  distances within 0.001", for a reason I can state, not to make it pass.
- I first printed the largest difference as "0.0003", which understates the true 0.00034.
- I wrote "as expected if removed samples leave gaps" without checking the cause; it now
  says "would fit … (not checked directly)".

**Verified:**
- The new tests pass, and each fails on a broken version (no cancellation, no equal laps, a
  centred cosine). The file was restored byte-identical.
- On known-truth synthetic data: with no personal offset, mean cosine 0.012 over 400 pairs;
  with a personal offset and a car five times larger, median 0.954.
- Two real cosines (NOR/PIA 0.6229, ANT/RUS −0.3557) were reproduced to 4 decimals by an
  independent plain-loop implementation in a scratch script.
- Experiment 28 stops unless its lap counts equal both frozen download logs, and unless it
  reproduces the frozen H5 answers.
- `docs/preregistration.md` is byte-identical after regeneration (SHA-256 `bc8c2182…`).
- I looked at the figure and fixed three things: a label collision, a missing legend, and a
  missing median mark.
- I read the rendered Section 6.7 in full.

---

## 2026-11-09 — Day 17: final read of the report and README, and Audit I

**Built: `experiments/30_audit.py`.** It is run again on Days 22 and 28. It has nine sections:
- **A–C:** fingerprint every output, re-run 25 development experiments with the network
  blocked, and require that no output changed. Text line endings and gzip time stamps don't
  count as changes.
- **D, E, F:** recompute the three preregistered tests in memory from the saved data.
- **G:** lap counts across files, with one definition per count.
- **H:** the 2026 timeline. Every committed 2026 file was added after Part C, and every cached
  2026 lap table was written after the run started.
- **I:** the test suite.

Five scripts are not re-run, each for a stated reason: 06, 08, 14, 23 and 25. `--quick`
skips the re-runs. The records are in `results/30_audit/`, including the two runs that
failed.

**Audit I took three full runs.**
- **Run 1: 40 result files changed.** Experiments 16 and 17 failed and 8 tests failed.
  - Cause: Addendum 1 put the 104-marker removal into the shared lap-slicing code on
    2026-11-07, after the development dataset was built (2026-10-17). The rebuild gave
    24,465 usable rows instead of 24,496.
  - Proof: with the rule switched off, the rebuild has exactly the committed content
    (SHA-256 `99714c09…` of the decompressed file).
  - Fix: a switch, `openf1.DROP_NO_VALUE`, which `09_build_dataset.py` turns off.
  - Clean-up: the overwritten files were restored from git. The local raw-sample file was
    rebuilt with the rule off, and everything computed from it came out unchanged in run 3.
- **Run 2: one file changed,** the app's session list. It copies the 2023 Imola note from
  09's `sessions.csv`, and that note can't be reproduced: the committed build predates the
  empty-session fix, and an offline rebuild can't ask OpenF1. The field is now declared
  volatile. The audit also now puts back the original bytes of files whose content didn't
  change.
- **Run 3: all checks pass.**
  - all 183 output files unchanged, apart from the documented volatile parts: a build
    stopwatch, the pilot's cache sizes, and that one note;
  - Part A recomputed exactly;
  - Part B: the same decisions, numbers within 0.0016 (the saved data have 3 decimals);
  - Part C: no difference at all;
  - lap counts consistent;
  - all 19 cached 2026 lap tables written after 2026-11-07 08:41 UTC;
  - 197 tests pass.

**Other findings, all fixed:**
- **Experiment 06** recorded "the latest commit" of the preregistration file at run time.
  A re-run would have replaced Part A's commit (`ab2510c`) with a later one. It now refuses
  to run again, and the audit recomputes its tables in memory.
- **23 lines in public files cited local-only files.** They were in code comments, early
  log entries, and two lines of mine from Day 16. All were reworded, and
  `tests/test_public_files.py` now fails on any new one. It also checks that every
  repository path in a public document exists.
- **`docs/sources.md` had three stale details:** the session list without 2026, the folder
  list without `results/final_2026/`, and "3.7" for 3.77. `tests/test_handwritten_numbers.py`
  now checks the numbers in `sources.md` and in both frozen READMEs.
- **Report:** my Day 16 wording "4,497 of them in the dataset" was wrong. That number counts
  laps with a usable corner pass; every kept lap has dataset rows.
- **Final read of the report and README:**
  - contribution (ii) and the README introduction now include 2026;
  - "survives a change of car" became "change of team" (what was tested);
  - the 2026 lap counts now use the same definitions as 2023–24 (1,795 kept, 1,764 with
    car data, 1,752 with a usable corner pass, 1,751 with a clean one);
  - "19 2026 sessions" was reworded;
  - the reproducibility paragraph and the README now describe the audit, with numbers
    generated from its record.

**My mistakes today:**
- My first count check assumed the dataset has fewer laps than have car data. It is the
  other way round, so I rewrote the check with one definition per count.
- The 2026 timeline check first found 1 lap table instead of 19, because it looked only at
  each table's first row.
- The first full run rewrote committed results in the working tree, and the local raw-sample
  file. Everything was restored, and the audit now restores what didn't really change and
  keeps fingerprints of what did.
- One of my own new engineering notes quoted a bare section number; the new test caught it.

**Verified:**
- 197 tests pass. Each new test was checked to fail:
  - the public-files test on the 23 lines and the 3 bare section numbers before the fixes;
  - the hand-written-numbers test on three deliberately broken numbers (bytes restored);
  - the 06 guard, with the summary left untouched;
  - the rule switch.
- Audit I passes (`results/30_audit/audit_2026-11-09.json`), and runs 1 and 2 are kept as
  records.
- `docs/preregistration.md` is byte-identical after every regeneration (`bc8c2182…`).
- The audit files contain no personal paths.

---

## 2026-11-10 — Day 18: 2026 in the web app (Lap compare and Corner lab)

**Done:**
- **The export (`16_app_data.py`):**
  - adds the 2026 sessions, raw samples and corners, from `results/final_2026/`;
  - gives each 2026 session its "no value" samples removed, read from the run's `checks.json`;
  - gives every lap its longest hole in the car data;
  - puts the coasting-check numbers into `features.json`, computed as for Part C;
  - adds the 2026 corner passes to the headline counts (37,855 in all).
- **The app:** it reads the 2026 raw-sample and dataset files. The season pickers say
  "held out" for 2025 and 2026.
- **The 2026 notes:**
  - Lap compare has a note on what's different in 2026: the new rules, OpenF1's own
    description of throttle ("percentage of maximum engine power being used", an open
    question), and the markers removed in that session;
  - Corner lab has a note for braking measurements: the errors were simulated on the old cars,
    and the coasting check moved the bias by 3.9–4.7 m, an offset shared by every car at a
    corner.

**Found and fixed: holes in the car data.**
- The first look at 2026 Suzuka showed a gap curve ending at −1.63 s, against the official
  +0.24 s.
- Cause: ANT's lap 14 has a 10.3 s hole where the marker samples were removed, and integrated
  distance lost 86 m across it.
- Measured per season, holes over 2 s: 2023–2024 21 laps (16 over 5 s), 2025 9, 2026 120
  of 1,764 (58 over 5 s, the longest 23 s).
- Fix: such laps get their gap from the position-corrected coordinate (+0.37 s here). The
  gap is masked within 200 m of a hole, and those mini-sectors are marked "no data".
- Lines are not drawn across a hole, and the defaults use each driver's fastest lap without
  one.
- Normal laps are unchanged: the 2024 pilot pair still gives +0.198 s against +0.209 s.
- The research results are not affected: corner features are measured per corner window, and
  a window with a feed gap is excluded.

**Also fixed:** the public-files test from Day 17 flagged its own text once it was committed,
so CI on `48c167a` fails; it now skips itself.

**Seen, not analysed:** at 2026 Suzuka C1, a few laps (PIA, RUS, NOR, HAM) brake about 130 m
earlier than the field median (−212 m against −78 m). That could be lift-and-coast before the
braking zone; it would need its own check.

**My mistakes today:**
- My first version showed the broken 2026 default (wrong gap), because I hadn't thought about
  holes in the 2026 data. Looking at the page caught it.
- The export first rounded hole lengths to one decimal while the app used two, so the lap
  picker and the comparison could disagree near 2 s.
- One new test was too loose: it passed with the hint text broken, because the missing file's
  path contains the same word. It now checks the exact file name.
- Yesterday's public-files test, committed in a state that fails in CI (above).

**Verified:**
- 204 tests pass. Each new test was checked to fail on its broken version:
  - the 2026 raw-file path;
  - the 2026 dataset file;
  - the hint naming the missing file;
  - the hole fallback switched off.
- The app's 2026 numbers equal the report's (test): coasting 4.89 / 8.4 / 3.9–4.7 m, 6,539
  markers, 19 sessions built.
- Synthetic hole: the gap is wrong by more than 1.0 s on integrated distance and right to
  0.909 s with the fallback; the true value is 1.0 s, and the 5 m position offset predicts
  0.917 s.
- I looked at four pages in Edge with no console errors: 2026 Suzuka default pair, the hole
  pair, Corner lab 2026, and the 2024 pilot.
- `docs/preregistration.md` is byte-identical; README and report are unchanged.

---

## 2026-11-12 — Day 19: H5 in the web app

**Done:**
- **New export, `results/app/h5.json`** (`16_app_data.build_h5`). It reads only the frozen
  2026 files:
  - each driver's two distances;
  - who changed team, the run's own decision from `team_changes.csv`, so the rename from
    Kick Sauber to Audi is not counted as a change;
  - the same comparison on 2023→2024 and 2024→2025;
  - the 14 drivers needed, the power at a share of 0.7, the secondary sets and H4 on 2026;
  - the exploratory teammate-relative counts.
  It asserts that its count equals the frozen summary.
- **Driver vs car, new H5 section:**
  - three tiles: 16 of 20, 14 of 16, 13 of 19 with "14 needed";
  - the verdict line;
  - one bar per driver (distance to the 2025 teammate minus distance to the own 2025
    signature; blue = own past closer, grey = teammate closer);
  - what the "no" means, the secondary results, and the exploratory note, labelled.
  It is served by `/api/h5`, and the rest of the page still works without it.
- **Overview:** an H5 row on the results board, from the frozen summary, and the Part C and
  Addendum 1 commits next to Parts A and B.
- **Method page:** the cleaning funnel has a 2026 group (7,496 usable, 7,491 analysed). Its
  separators and highlighted bars now follow the data instead of fixed row numbers.

**Verified:**
- 205 tests pass. Two new tests were checked to fail on their broken versions: the route
  removed, and one driver's answer flipped in the export.
- The export agrees with the frozen test and the report (by test): the count, the
  per-driver answers against the distances, the verdict, the 14 needed, the 47 % power, the
  development counts, and the commits.
- I looked at the H5 section on desktop and phone, the results board and the funnel in Edge,
  with no console errors.
- README and report are unchanged; `docs/preregistration.md` is byte-identical.

---

## 2026-11-12 — Day 20: README screenshots, docs, CI

**Screenshots:** a new `experiments/31_screenshots.py` replaces the hand-taken images of
2026-10-20. It starts the app on a free port, opens each page in Edge through Playwright at
1440 × 1000, waits for the fonts and charts, and stops if a page logs a JavaScript error.
- Lap compare now shows 2026 Mexico City; Driver vs car is scrolled to the H5 section.
- The overview, Corner lab and Method framing is as before.
- The README captions say so.
- Its first run took 21 s on one page: my server was single-threaded, and the browser keeps
  connections open. With `threaded=True` (what `app.run` uses) the whole run takes 14 s. The
  app itself answers the first Corner lab request in 1.4 s, the cold import included.

**CI:**
- GitHub's run list (public API, read-only) shows `48c167a` failed and `7e166a6` and
  `a52a290` passed.
- The failed step was "Run the tests"; the logs need a login, so I reproduced it in a clean
  local clone. At `48c167a` the public-files test fails on its own text, as diagnosed on
  Day 18; at `a52a290` it passes.
- My first reproduction attempt used `git archive` and was not faithful: without a git
  repository the test fails for another reason.
- The runs also warned that `actions/checkout@v4` and `setup-python@v5` use the deprecated
  Node 20, and that `ubuntu-latest` moves to Ubuntu 26 from 2026-10-19.
- The workflow now uses `checkout@v7` and `setup-python@v7`. Their `action.yml` was read at
  the release tags (v7.0.1, v7.1.0): both run on Node 24, and `setup-python` still takes
  `python-version` and `cache`.
- The runner is pinned to `ubuntu-24.04`, so the test environment changes only when we change
  it.
- Not yet run on GitHub: the next push tests the new workflow file.

**Verified:**
- 205 tests pass.
- I looked at all five new images: 1440 × 1000, current numbers, no logos or photos.
- README: only the two captions and the experiment range (00–31) changed;
  `docs/preregistration.md` is byte-identical.
- The CI facts come from GitHub's API and a local clone, not from memory.

---

## 2026-11-13 — Day 21: do corner features add anything on top of whole-lap statistics? (exploratory)

**Instead of a neural network.** The optional Phase 9 model is not built now:
- no unused test season is left (2025 and 2026 are both used);
- 100–250 laps per team is small for a CNN;
- Sadman couldn't explain it yet, and the project's strength is explainability.

Instead, one combined model answers the question H3 left open (decision written first,
`docs/decisions.md` 2026-11-13).

**Done:**
- `experiments/32_combined_inputs.py` uses H3's own machinery: the same team-season pairs, the
  leave-one-weekend-out logistic regression, and balanced accuracy. It compares three inputs:
  whole-lap statistics (5), corner features (30), and both together (35).
- It first reproduces the committed H3 per-team results; it matched within 0.00005.
- New `tests/test_combined_inputs.py`, on known truths:
  - two independent signals add up (+0.056 in the synthetic world);
  - a copied signal adds nothing (−0.014);
  - the words follow the interval.
  The first test fails if "both" is secretly only the whole-lap statistics.

**Results:**

| Data | Whole-lap | Corner | Both | Both − whole-lap [95 %] | Higher |
|---|---|---|---|---|---|
| 2023–2024 | 0.729 | 0.685 | 0.750 | +0.021 [−0.010, +0.052] | 12 of 20 |
| 2025 | 0.680 | 0.662 | 0.705 | +0.025 [+0.001, +0.050] | 6 of 10 |

- By the words fixed in advance, development reads "no clear gain" and 2025 "corner features add
  information". The 2025 interval only just excludes zero.
- Reading: a small gain of about two points, the same in direction in both, uncertain in size.
- The other way round is clear: adding the whole-lap statistics to the corner features gives
  +0.064 [0.038, 0.097] (17 of 20) and +0.043 [0.007, 0.089] (7 of 10).
- So the corner features mostly overlap with the whole-lap statistics, add a little, and their
  value is mainly that they show where drivers differ.
- Seen in the figure, not tested: the gain seems largest for team-seasons where the whole-lap
  statistics alone are weak.

**My mistakes today:**
- The decision-writing script wrote a doubled backslash where a line break was meant (a literal
  `\r\n`, not a line break), so the new entry had LF endings in a CRLF file and an extra blank
  line. Both were fixed; git shows only the 27 new lines.
- A column lookup through `itertuples` would have failed, because it renames columns with
  spaces; it now uses `iterrows`.
- The verdict text first said "both add information"; it now names what was added.

**Verified:**
- 208 tests pass. The new known-truth tests were checked to fail on a broken combined input
  (file restored byte-identical).
- The script stops unless it reproduces H3. It matched within 0.000047 (development) and
  0.000048 (2025).
- I looked at the figure. README and report numbers are generated from
  `results/32_combined_inputs/summary.json`, and `docs/preregistration.md` is byte-identical.

---

## 2026-11-14 — Day 22: Audit II

**Before the run:** the audit's lists were brought up to date.
- `32_combined_inputs` is now re-run.
- `31_screenshots` is listed as not re-run, with its reason: browser pictures whose replay
  frame differs between runs, with no computed result in them.
- New `tests/test_audit.py` fails if any numbered experiment is neither re-run nor listed with
  a reason. Scripts 31 and 32 had slipped past both lists. The test was checked to fail with 32
  left out.
- The report's audit sentence now names the six scripts that are not re-run: the three
  preregistered tests (recomputed in memory instead), two scripts that need OpenF1 online, and
  the screenshots. Before, it called them all "can't be re-run safely", which didn't fit the
  screenshots.

**Result: all checks pass on the first run** (`results/30_audit/audit_2026-11-14.json`).
- 26 experiments were re-run offline, and all 187 output files are unchanged. The only
  exceptions are the documented volatile parts: the build stopwatch, the pilot's cache sizes
  and the 2023 Imola note.
- Part A was recomputed exactly; Part B with the same decisions and numbers within 0.0016;
  Part C exactly.
- Lap counts agree across files, and the 2026 timeline is clean.
- 210 tests pass.

**CI:** GitHub's run list shows Day 20's new workflow (`4d6f99e`) and Day 21 (`4a29751`)
green. The latest run used `ubuntu-24.04` and has no annotations, so the Node 20 warning is gone.

**Verified:**
- The audit file contains no personal paths.
- README and report show the new audit date and counts, generated from the audit file;
  `docs/preregistration.md` is byte-identical.
- The working tree after the audit holds only today's intended changes (the audit restores
  what it rewrote).

## 2026-11-15 — Day 23: a plan for the learned model

**What:** `docs/ml_plan.md`, the optional neural network written as a plan for later, not built
(decisions.md, 2026-11-15). It says what the model is in signals terms (a stack of learned FIR
filters), what it reads, how it would be tested under the same protocol as H3, which baseline it
has to beat ("both together": 0.750 development, 0.705 in 2025), how a fair test on 2027 would
work, and what each outcome would mean. The report (Sections 6.3 and 8) and the README's docs list
now point to it.

**Found while checking the first draft against the code** (all fixed before anything was saved):
- It said H3's cleaning drops corner passes with incomplete data. It doesn't: a pass is unusable
  if any sample interval in its window is longer than 0.6 s (`corners.GAP_S`), and the cleaning
  drops non-dry tyres and minimum speeds below 40 km/h. Single implausible features are set to
  missing, not dropped.
- Because unusable windows already have no gap over 0.6 s, the planned "mask" channel added
  nothing. It was removed: 4 channels, so 873 weights, not 913.
- The grid from −300 to +200 m every 5 m has 101 points, not 100.
- Gear can't be interpolated (4.5 means nothing), so it is held like the brake flag.
- The features are field-relative (minus the median of all drivers at the same corner and
  session). Without the same step on the traces, the network would mostly learn the track.

**Verified:**
- The test `test_ml_plan_numbers` rebuilds every number in the plan from the results files or the
  code. That covers the pairs, the lap and weekend ranges, the baseline table, the sample rate,
  the corners per session, the window, the gap rule, the speed floor, the corner types and the
  weight arithmetic. It also checks that every path the plan names exists.
- Each of 10 deliberate changes to the plan (a baseline, the weight total, a weight formula, the
  grid points, the lap range, the corner range, the gap rule, the sample rate, a results path)
  made the test fail. The file was restored byte-identical.
- The two checks of `test_public_files.py` were run on the plan as if it were committed: there
  are no local-only mentions, and all paths exist.
- README and report were regenerated; `docs/preregistration.md` is byte-identical (SHA-256
  `bc8c2182…`). 211 tests pass.

## 2026-11-16 — Day 25: report v2 after a fresh-eyes review

**What:** a separate reviewer (another AI model, Fable, with only the public files and no
permission to change anything) read `docs/report.md` as a faculty member would. It returned 31
findings (7 must-fix), and found every frozen 2025 and 2026 number, every sign-test p-value and
the power figures correct. Its verdict: the numbers are faithful, but several interpretive
sentences claimed more than the data and the code's own comments support. I checked each
finding against the code and results files before changing anything (decisions.md, 2026-11-16).
All held; the main ones:
- **H1:** the ICCs compare drivers of all teams, so they include the car (experiment 11's own
  docstring says so). Only 2 of 30 lap-level ICCs reach 0.5 and none at the weekend level, so
  "features repeat" became "weakly to moderately repeatable".
- **H1 spread vs error:** the standard deviation is inflated by a few broken laps. The new robust
  spread (`stats.robust_within_group_sd`) gives 1.7 to 15 times the simulated error, not 2.9 to 28
  (brake onset 1.8 to 2.6). It is still above the instrument everywhere, but "the variation is
  the drivers'" was too strong.
- **H3/H4 framing:** what separates teammates is the driver together with their side of the
  garage. The development 17 of 20 predates the fairness rules (16 of 20 with them). The 2025
  "non-changer" check included Colapinto (9 of 10 without him). The stayer control is 8 of 10,
  11 of 20 and 5 of 18 across the three seasons, not just 8 of 10.
- **Measurement and data:**
  - 1.15 m is a split-half noise estimate from the pilot session.
  - The "complementary filter" is one weighted offset per corner window.
  - The usable share of corner passes is 0.77 / 0.84 / 0.66 / 0.61 for 2023–2026.
  - Only 22 of 44 development sessions have a fast braking zone.
- **Missing pieces:**
  - the Part A deviation;
  - three related works (with how little of them was read);
  - definitions of terms used before they were explained;
  - citations for the methods;
  - Holm dropped (never used).

**Also found myself, looking at every figure and the rendered text:**
- The 2025 H3 bar chart started its axis at 0.4, so bar lengths were not proportional. The bars
  now start at chance (0.5), and below-chance results point left.
- Section 6.2 printed code names ("min_speed_kmh"); now plain words.
- A worked example I typed into the new function's docstring had wrong numbers. The real ones
  (pooled SD 1.89 → 25.0 with a broken lap, robust 4.19) came from running it.

**Changed outputs:**
- experiment 11: `icc.csv` and `summary.json` gain two columns;
- experiment 15: `final_h3_teams.png`;
- experiment 16: `headline.json`, one line;
- `docs/images/overview.png`, retaken by `31_screenshots.py`; the other four were restored to the
  committed images.

**Verified:**
- Experiment 11 re-run offline: every old column of `icc.csv` and every old key of `summary.json`
  is identical, and `icc.png` is byte-identical. Experiments 15 and 16 re-run offline: only the
  intended file changed in each.
- The robust spread was checked with tests of its own:
  - the worked example, exactly;
  - SciPy's normal quantile for the 0.9539 constant;
  - a known SD recovered within 5 % with groups of 2 to 6 laps;
  - within 15 % when 5 % of laps are broken (the pooled SD more than triples).
  The tests fail on three broken versions (mean, no conversion, group-median deviations), and the
  file was restored byte-identical after each.
- Every new number in the report comes from a results file or from the code's constants (gap
  rule, window), through `collect_numbers`, with asserts where two files must agree (fast zones
  from the dataset and from the corner list).
- All 31 findings were re-read against the regenerated report. `docs/preregistration.md` is
  byte-identical (SHA-256 `bc8c2182…`). 216 tests pass.

## 2026-11-17 — Day 26: the one-page summary for faculty

**What:** `docs/summary.pdf`, one A4 page for a faculty member: the question, the approach (the
measurement science first), the five hypotheses with their results, what they mean, next steps,
and how the project was made (with an AI coding assistant, every number generated and tested).
It uses the wording of report v2 (the driver together with their side of the garage; repeatability
weak to moderate).
- `docs/templates/summary.html.j2` is rendered by `17_write_docs.py` like README and report, so
  every number comes from the results files and `tests/test_docs.py` fails if it is stale. The
  pilot's lap range (2–4) was the one number first typed by hand; it is now computed.
- `experiments/33_summary_pdf.py` prints it with Edge through Playwright and stops if the page
  count is not 1. It records the SHA-256 of the HTML it printed, and `tests/test_summary_pdf.py`
  fails if the PDF is older than the summary.
- The README's docs list links the PDF. The audit lists 33 as not re-run (a browser-made PDF that
  embeds its creation time). The engineering notes' repository map was stale ("scripts 00-17")
  and is now updated.

**Found while making it:**
- The first draft printed on two pages (1,058 px of text for 1,028 px of page). The script's
  guard caught it. Four lines were shortened and the line spacing tightened (1.36 → 1.32).
- The first "how full is the page" number said 100 % for any page that fits, because a
  document's scroll height can't be smaller than the window. It now measures the bottom edge
  of the text: 96 %.
- The real PDF, rendered to an image, broke the GitHub link across lines, separated "12.5" from
  "m", and left the word "corner." alone on a line. The HTML screenshot had not shown this. Fixed
  with an unbreakable link, non-breaking spaces between numbers and units, and a shorter bullet.

**Verified:**
- The final PDF was rendered to an image (pypdfium2, installed in a scratch folder, not in the
  project) and read in full. It is one A4 page (595 × 842 pt) with the Barlow fonts embedded.
- Every number in it was compared with the report: data counts, estimator errors, H1–H5 results,
  power and the usable shares.
- The PDF has no e-mail address (a test checks the HTML).
- The new tests fail on a stale summary, on a page counter that also counts the page tree, and
  on an e-mail address in the summary. The files were restored byte-identical each time.
- `docs/preregistration.md` is byte-identical (SHA-256 `bc8c2182…`). 219 tests pass.

## 2026-11-18 — Day 27: code review pass (docstrings, dead code, test gaps)

**Inventory:**
- every module was parsed for missing docstrings and for functions that nothing calls;
- coverage was measured over the whole test suite (`coverage`, installed in a scratch folder,
  not in the project);
- `pyflakes` checked for unused imports and undefined names.

Coverage was 83 % overall, but two core modules had almost no unit tests:
- `session_build.py` (19 %): it built every dataset, development, 2025 and 2026;
- `protocol.py` (22 %): it produced every H3 number.

The usable-window functions in `corners.py` (the 0.6 s rule) were not tested at all.

**New tests:**
- `tests/test_session_build.py` runs `build_session` end to end on a synthetic session. The four
  OpenF1 functions are replaced by stand-ins that serve synthetic laps: two corners from
  `synthetic.make_true_corner`, sampled like the feed, each lap with a planted 20–40 m offset
  between integrated distance and position. It checks:
  - the row counts and the reasons for unusable rows;
  - that the reference skips a driver without car data;
  - that the raw table keeps every measured sample;
  - that the measured brake onset of every usable pass is within 15 m of the true onset. The
    fusion recovered every planted offset, and the errors were −2.3 to +5.9 m.
- `tests/test_protocol.py` uses synthetic teams whose drivers differ in one corner feature only.
  It checks:
  - the pair rule (two drivers with most laps, at least 5 shared weekends);
  - that our features find the driver (0.79–0.92);
  - that lap time, whole-lap statistics, shuffled labels and the features without the throttle
    group all score about 0.5;
  - the summary against SciPy's Wilcoxon;
  - a worked weekend-vote example.
  The first version planted too weak a signal (1.5 SD among 29 noise columns, about 50 training
  laps), so teams could not be told apart reliably. It is now 3 SD, and the test was cut from 50 s
  to 6 s with four teams instead of six.
- `tests/test_corners.py` covers the window bounds, the extra sample kept on each side, the gap
  threshold and the corner-type boundaries.

**Found:** an interval of exactly 0.60 s counts as a feed gap or not by floating-point rounding.
`experiments/34_gap_boundary.py` measured it:
- 0.61% of passes in 2023–2024, 1.03% in 2025 and 1.20% in 2026 sit on
  that edge;
- about half of them were kept (92/93,
  64/81, 59/85
  kept/dropped).

The rule is not changed (frozen datasets; decisions.md, 2026-11-18). A test pins the current
behaviour.

**Cleaned up:**
- `events.brake_release_index` removed (never called).
- Two unused imports removed in experiments 07 and 13.
- Docstrings with worked examples for the four `protocol.py` functions, `build_session`,
  `raw_sample_table`, `samples_in_window`, `first_brake_index`, `make_model`,
  `leave_one_session_out` and `mean_difference`, plus every web-app route. Each example was run
  before it was written down.
- The unused import in `h5_protocol.py` (the frozen 2026 test's code) is left as it was.

**Coverage after:** `protocol.py` 98 %, `session_build.py` 95 %, `corners.py` 95 %, overall 89 %.
What stays untested is mainly OpenF1 download code, which needs the network and can't run in CI.

**Verified:**
- The changes to `src/` and `app/` are documentation only. Each file's syntax tree, with
  docstrings removed, is identical to the committed one, apart from the deliberately removed
  unused function.
- Experiments 07 and 13 were re-run offline, and their outputs are byte-identical.
- The new tests fail on these broken versions, with the files restored byte-identical after each:
  - session build: the gap rule off; measuring on integrated distance without fusion; a lap
    without car data allowed as the reference;
  - protocol: 4 shared weekends accepted; a third driver in the pair; an unshuffled control; a
    group removal that removes nothing; wins counted the wrong way round.
- The quick audit passed with today's code (`audit_2026-11-18_quick.json`): Parts A and C exact,
  Part B within 0.0016, counts and the 2026 timeline consistent.
- 239 tests pass. `docs/preregistration.md` is byte-identical (SHA-256 `bc8c2182…`).

## 2026-11-19 — Day 28: the final audit, from a fresh clone of GitHub

**Why:** to show that the published repository alone reproduces every result, with nothing that
exists only on the author's laptop.

**What was done:**
- A fresh `git clone` of GitHub at `9b1d804` (the latest pushed commit) into a temporary folder:
  336 files, and none of the local-only files.
- A new virtual environment from `requirements.txt` only (Python 3.13.2; FastF1 3.8.3, NumPy 2.5.4,
  SciPy 1.18.1, pandas 2.3.3), then `pip install -e .`.
- **239 tests pass in the clone.**
- The only files copied in were the documented local data, which are not on GitHub because of
  their size and the data licence:
  - `cache/` (401 MB of OpenF1/FastF1 downloads);
  - the three `raw_samples*.parquet` files;
  - the four files of the 2024 dry runs of the 2026 test.
  Git in the clone saw no change after the copy, so nothing that came from GitHub was overwritten.
- **The full audit passed** (`results/30_audit/audit_2026-11-19.json`):
  - 27 experiments re-run with the network blocked, and all 189 output files unchanged (apart
    from the documented volatile parts);
  - Part A recomputed exactly, Part B within 0.0016 (3-decimal saved data), Part C exactly;
  - lap counts consistent across files; 239 tests.
- GitHub's CI is green on the last four commits, including `9b1d804`.

**Three things looked at before calling it a pass:**
- **Four documents showed as modified in the clone.** They were identical apart from line endings
  (the generator writes LF; git on Windows checks out CRLF): `git diff` showed nothing, and the
  preregistration's SHA-256 is still `bc8c2182…`.
- **The 2026 timeline check passed only trivially at first.** Copying the cache reset the files'
  dates to the copy time. The cache was copied again with its dates kept (`cp -p`), and the quick
  audit was re-run: the oldest 2026 lap table is from 2026-11-07 08:41:35 UTC, after the first
  allowed moment (08:41:31) (`audit_2026-11-19_quick.json`).
- **That quick run first failed one test:** `test_docs`, because the report quotes the latest full
  audit, and a new one had just been written. After regenerating the documents, the quick audit
  passed in full.

**Found and fixed:**
- **The audit file contained the Windows user name**, in library paths of the last output lines
  (10 lines). The audit now replaces local folders itself (`without_local_paths`; engineering
  notes, 2026-11-19), and the two files were cleaned with the same function before being added.
  None of the earlier audit files contained it.
- **The report's audit sentence said "7 were not re-run"** but named only 6 kinds; the summary PDF
  (17 Nov) was missing. It is now named, and `17_write_docs.py` stops with a message if a recorded
  audit's list ever differs from the scripts the sentence names.

**Verified:**
- The cleaned audit files: no user name or home path left, valid JSON, every section's result
  identical before and after cleaning, and only the 10 path lines changed.
- The new test fails on four broken versions of the cleaning function. The guard in
  `17_write_docs.py` fails when a recorded audit names an extra script.
- In the project: the documents were regenerated, `docs/preregistration.md` is byte-identical
  (`bc8c2182…`), and 240 tests pass.

## 2026-11-20 — Day 30: handover

**State.**
- The project is complete as planned, and the working tree is clean at `5a38e39`, which is
  pushed. GitHub's CI is green on it.
- **Research:** H1–H5, with both one-time held-out tests: 2025 (H3 replicated, H4 not supported)
  and 2026 (H5 not supported).
- **Write-ups and tools:** report v2 after an independent review, the one-page summary
  (`docs/summary.pdf`), and the web app.
- **Checks:** 240 tests; the final audit from a fresh clone of GitHub passed on 2026-11-19.

**Open, in order:**
1. A demo video of the app (link to be added to the README template).
2. A full reading of the closest related work (most entries in `docs/related_work.md` are
   abstract-level). Until then, the report says so.
3. Contact with faculty, using `docs/summary.pdf`.

**Optional research, each under the same rules as before (develop first; write the test down and
commit it before any held-out data):**
- the learned model of `docs/ml_plan.md`;
- 2027 as the next held-out season. Lock it in `FROZEN_SEASONS` before any download, then write a
  preregistration Part D. Candidates for Part D:
  - H5 again, with more drivers;
  - teammate-relative signatures as a confirmatory test;
  - the CNN;
  - an exact clock-tick version of the 0.6 s gap rule;
- the cause of the per-lap position offset (`docs/report.md`, section 6.8);
- the 2026 sessions after the cutoff: exploratory only.

**Rules for anyone continuing:**
- Never re-run `06_pilot_stats.py`, `14_final_2025.py` or `23_final_2026.py`, and never write into
  `results/final/` or `results/final_2026/`.
- Edit `docs/templates/`, never the generated README, report or summary.
- Read `docs/engineering_notes.md` before changing a shared rule.
- Run `experiments/30_audit.py` after any change to shared code.

**Verified:**
- `git status` was clean, and the local branch equals `origin/main` (`5a38e39`), checked after a
  fetch.
- GitHub's Actions API shows the run for `5a38e39` completed with success.
- Every path named above exists.

## 2026-12-24 — E4: H5 on the full 2026 season (exploratory)

**Why:** the 2026 season has ended. The frozen test (Part C) used the sessions up to the 2026-11-06
cutoff; more weekends per driver make each 2026 signature less noisy. The rules (data, code, what is
reported, the words for each outcome) were written in `docs/decisions.md` and committed (`8ee030e`)
before anything new was downloaded; the script was committed (`fbda4df`) before it ran.

**What was done:** `experiments/35_full_season_2026.py` reuses the functions of
`experiments/23_final_2026.py` (download, checks, build, analysis) without its guards, writes only to
`results/35_full_season_2026/`, and runs only with the 2026 switch set for that run.
- 25 sessions listed; the 21 of Part C came from the cache, 4 were new (São Paulo, Las Vegas, Lusail,
  Yas Marina). The feed, team-name and tyre checks passed.
- **Check first: passed.** Restricted to the Part C sessions, the rebuilt data gave exactly the frozen
  table (13 of 19; the same drivers, answers and distances within 0.0001).

**Result (exploratory):** 14 of 19 drivers closer to their own 2025 signature (share 0.74, exact 95 %
interval 0.49–0.91, sign test p = 0.032, for orientation only). By the words fixed in advance: with the
full season the comparison reaches the bar Part C set; the preregistered answer stays "not supported".
- One answer changed: Hamilton, the near tie of the frozen test (teammate closer by 0.005 with 19
  weekends; own past closer by 0.012 with 22).
- The secondary sets stayed at 12, 13 and 12 of 19; the teammate-relative check stayed at 6 of 8 pairs.
- Share 0.74 against 0.68 frozen ("higher") and 0.80 / 0.88 without a rule change ("lower").
- Reading: slightly further towards "weakened, not lost", but through one near tie: a hint, not a result.

**Also:** `docs/report.md`, section 6.7, has a generated paragraph (`collect_full_season` in `17_write_docs.py`); the
audit lists script 35 as not re-run (it opens the 2026 lock and downloads).

**Verified:**
- The reproduction check ran before any full-season number was computed, and passed.
- The new helper functions are tested (`tests/test_full_season_2026.py`); the tests fail when distances
  aren't compared, when the words drift from E4, and when the "about the same" margin changes.
- `results/final_2026/` is unchanged (`git status` shows no change there); the raw samples Parquet stays
  local (ignored by git).
- The report paragraph's numbers come from `results/35_full_season_2026/` through the generator;
  `docs/preregistration.md` is byte-identical (SHA-256 `bc8c2182…`); all tests pass.
