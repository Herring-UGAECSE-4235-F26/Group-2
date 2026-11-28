# PARMCO final check: test results (Tests A–G)

AI-generated (Claude) from the raw logs in `finalProj/Final/Code/logs`, collected Nov 18–19, 2026.
Every number below comes from `analyze_tests.py`, which reads the logs and writes the figures
(`figures/`) and tables (`tables/`). To regenerate everything, run this from this folder:

```
python3 analyze_tests.py ../../Code/logs
```

Graphs: `figures/` holds the summary graphs and summary tables used in the report;
`figures/per_run/` holds one graph per test run (one per log file; two per run for Test G).

**Settings for every test**

- **Step size:** full step, 1.8° (`step_angle_deg = step_count × 1.8`).
- **Logging rate:** 10 ms (100 Hz).
- **Maintain feedback source:** encoder RPM (`enc_rpm`, angle change over a 0.5 s window).

**Values the logs can't supply.** Protractor readings, blade counts and supply currents
come from the run sheet. Each table leaves an empty column for them, and the spec requires
them for Tests A, B, C, D, F and G.

---

## Test A: RPM sensing and sweep

Figure: `figures/testA_rpm.png` (summary) and `figures/per_run/testA/` (one graph per speed) ·
Table: `tables/testA_rpm.csv`

Each value is the mean over that speed's 30 s log. Percent error = (measured − commanded) ÷ commanded × 100.

| Commanded | IR (mean) | Encoder (mean) | App (mean) | Independent | IR error | Encoder error | App error | Independent error |
|---|---|---|---|---|---|---|---|---|
| 10 RPM | 10.00 | 9.99 | 10.00 | pending | +0.00% | -0.11% | +0.00% | pending |
| 20 RPM | 20.00 | 20.00 | 20.00 | pending | +0.00% | +0.01% | +0.00% | pending |
| 30 RPM | 30.00 | 30.01 | 30.00 | pending | +0.00% | +0.03% | +0.00% | pending |
| 40 RPM | 41.83 | 39.99 | 41.83 | pending | +4.57% | -0.02% | +4.57% | pending |
| 50 RPM | 50.00 | 50.01 | 50.00 | pending | -0.00% | +0.01% | -0.00% | pending |
| 60 RPM | 60.00 | 60.01 | 60.00 | pending | -0.00% | +0.01% | -0.00% | pending |
| 70 RPM | 70.00 | 70.00 | 70.00 | pending | -0.00% | -0.00% | -0.00% | pending |
| 80 RPM | 80.00 | 80.00 | 80.00 | pending | +0.00% | +0.00% | +0.00% | pending |
| 90 RPM | 90.00 | 90.00 | 90.00 | pending | +0.00% | +0.00% | +0.00% | pending |
| 100 RPM | 100.00 | 100.00 | 100.00 | pending | +0.00% | +0.00% | +0.00% | pending |

- **Encoder RPM:** within 0.11% of the command at every speed.
- **IR RPM and the app value:** the app shows the IR value, so the two are identical.
  Both are within 0.01% at nine of ten speeds.
- **40 RPM outlier:** one 1.5 s glitch (3.7–5.2 s into the log), where the IR read about
  80 RPM, a double count. It pulls the 40 RPM mean to 41.83 (+4.57%, still inside ±5%);
  the median is exactly 40.0.
- **Independent reference (blade count or video):** enter it in
  `testA_independent_rpm.csv`, one row per speed. Fill in passes and seconds for a blade
  count, video_fps and frames_per_rev for video, or type independent_rpm directly. Then
  re-run the script, and the fourth source appears in the graph and this table.

## Test B: Open-loop missed steps (5 runs)

Figures: `figures/per_run/testB/` (one graph per run) and `figures/testB_missed_steps.png` (run B1) ·
Table: `tables/testB_missed_steps.csv`

Each graph plots step_angle_deg and enc_cum_deg against time on one plot, with the loss of
sync marked. Time is measured from the start of the over-range run.

| Run | Loss of sync | Step rate at loss | Divergence at end | Last enc_angle_deg | Protractor | Difference |
|---|---|---|---|---|---|---|
| B1 | 31.72 s | 285 RPM | 6,170° = 3,428 steps (17.1 rev) | 200.7° | pending | pending |
| B2 | 29.80 s | 270 RPM | 5,256° = 2,920 steps (14.6 rev) | 272.1° | pending | pending |
| B3 | 25.94 s | 300 RPM | 5,711° = 3,173 steps (15.9 rev) | 302.4° | pending | pending |
| B4 | 26.76 s | 299 RPM | 5,059° = 2,811 steps (14.1 rev) | 288.8° | pending | pending |
| B5 | 24.86 s | 300 RPM | 5,102° = 2,834 steps (14.2 rev) | 226.1° | pending | pending |
| **Mean ± sd** | 27.8 ± 2.9 s | 291 ± 13 RPM | 15.2 ± 1.3 rev | | | |

- **Before the stall:** the encoder tracks the step count within a constant encoder delay
  of 22.6 ± 0.8 ms. That's about 30°
  at 270 RPM, but it isn't lost steps: it doesn't build up at a steady speed.
- **Loss of sync:** taken where the gap leaves that delay by more than one step and never
  comes back, i.e. where the motor stalls. It happens at 291
  ± 13 RPM step rate in all five runs.
- **Ignored:** the small fixed offset as the motor starts. That's the rotor settling onto
  its first coil pattern, part of start-up, and not counted.
- **Divergence at end:** step angle minus encoder angle once the motor has stopped and the
  blade has settled.
- **Protractor check:** last enc_angle_deg is the settled encoder angle after the stop.
  Enter each protractor reading in `testB_protractor.csv` (run B1–B5) and re-run the
  script. The table, and each graph's caption, then show the difference.

## Test C: Static angle accuracy (120 trials)

Figures: `figures/testC_angle_accuracy.png` (dot plot of every trial), `figures/testC_summary_table.png`
(summary table) and `figures/per_run/testC/` (one graph per target) · Tables: `tables/testC_summary_table.csv`,
`tables/testC_summary.csv`, `tables/testC_trials.csv`

Six targets × 2 approach directions × 10 trials, in shuffled order, at 30 RPM.

- **Approach direction:** a clockwise approach comes from 30° below the target, a
  counterclockwise approach from 30° above.
- **Settled angle:** the median enc_angle_deg over the last 0.5 s before the next command.
- **Error:** reading minus the nearest reachable full step (137° becomes 136.8°).
  Hysteresis = mean clockwise error − mean counterclockwise error.

**Error source currently shown: encoder.** The spec's error uses the protractor reading.
Enter the 120 readings in `testC_protractor.csv` and re-run the script, and the dot plot
and this table switch to protractor error. The rows are in the order the trials were run,
with the time and settled encoder angle, to make matching to the run sheet easier.

| Target (nearest step) | Trials | Mean error | SD | Worst | Mean CW | Mean CCW | Hysteresis (CW − CCW) |
|---|---|---|---|---|---|---|---|
| 0° (0°) | 20 | -0.01° | 0.09° | +0.09° | -0.09° | +0.07° | -0.16° |
| 45° (45°) | 20 | +0.27° | 0.55° | -1.32° | +0.40° | +0.15° | +0.24° |
| 90° (90°) | 20 | +0.06° | 0.04° | +0.09° | +0.07° | +0.04° | +0.03° |
| 137° (136.8°) | 20 | +0.74° | 0.04° | +0.84° | +0.74° | +0.75° | -0.01° |
| 180° (180°) | 20 | +0.38° | 0.06° | +0.44° | +0.34° | +0.42° | -0.08° |
| 270° (270°) | 20 | -0.52° | 0.07° | -0.62° | -0.57° | -0.48° | -0.09° |
| **All** | 120 | +0.15° | 0.45° | -1.32° | +0.15° | +0.16° | -0.01° |

- **All 120 trials are within ±1 step (1.8°)** on the encoder. Hysteresis is negligible
  (−0.01° overall).
- **Most spread comes from two trials:** counterclockwise approaches to 45° that settled
  1.3° low.
- **Each target has its own small, repeatable offset** (e.g. +0.75° at 136.8°, −0.52° at
  270°). That's the kind of fixed angle-dependent error a magnet that's slightly off-center
  over the encoder produces.
- **Limitation:** the controller closes its loop on this same encoder, and the coils
  stayed energized (hold off), which biases the reading. So the encoder error mainly shows
  repeatability, and the protractor error is the true accuracy.

## Test D: Step response, 0 → 90° (3 runs per speed)

Figures: `figures/testD_step_response.png` (three speeds on one plot, metrics marked on the 30 RPM curve),
`figures/testD_summary_table.png` and `figures/per_run/testD/` (one graph per run) ·
Tables: `tables/testD_summary_table.csv`, `tables/testD_summary.csv`, `tables/testD_runs.csv`

**How each metric is measured** (from enc_angle_deg, with time measured from the moment
cmd_angle_deg changes to 90°):

| Metric | Definition |
|---|---|
| Rise time | from 9° (10%) to 81° (90%) |
| Settling time | from the command until the angle last enters and stays within 90° ± 1 step (1.8°) |
| Overshoot | (peak − 90°) ÷ 90° × 100, or 0 if it never passes 90° |
| Final error | mean angle over the last second − 90° |

**Results: mean of the three runs at each speed**

| Commanded speed | Rise time (9°→81°) | Settling time | Overshoot | Final error (encoder) | Final error (protractor) | Runs |
|---|---|---|---|---|---|---|
| 30 RPM | 400 ms | 650 ms | 2.1% | +0.09° | pending | 3 |
| 60 RPM | 230 ms | 467 ms | 2.1% | +0.09° | pending | 3 |
| 90 RPM | 230 ms | 470 ms | 2.1% | +0.09° | pending | 3 |

- **Repeatability:** the three runs at each speed agree to within one 10 ms log sample,
  which is the time resolution.
- **The overshoot is a deliberate step, not coasting.** Every move lands one full step
  past the target (peak 91.85°, just outside the ±1 step band), holds for the 150 ms
  settle check, then steps back to 90°. The settling time includes that step back.
- **60 and 90 RPM match.** At the 200 RPM/s acceleration limit, a 90° move can't reach
  90 RPM, so the 90 RPM runs peak at about 63 RPM. Their curve is dashed so you can see it
  on top of the 60 RPM curve.
- **Final error is +0.09° on the encoder for every run.** To confirm it on the protractor,
  enter each run's reading in `testD_protractor.csv` (runs 30A–90C) and re-run the script.
- **Logging rate:** the spec asks for 5 ms logging for this test if possible; these logs
  are 10 ms.

## Test E: Disturbance rejection (5 runs per mode)

Figures: `figures/testE_compare_MaintainE_ManualB.png` (Maintain vs Manual overlaid, push shaded),
`figures/testE_summary_table.png` and `figures/per_run/testE/` (one graph per run) · Tables: `tables/testE_summary_table.csv`, `tables/testE_runs.csv`

**RPM column: `enc_rpm`.** That's Maintain's feedback source: encoder RPM over a 0.5 s
window, chosen because the two-blade IR sensor gives only one pulse every 1.5 s at 20 RPM.

**How each number is measured**

- **Push:** between the two mark presses.
- **Lowest RPM:** the minimum enc_rpm during the push.
- **Release:** taken from the data, as the lowest point. That's where the push stops
  slowing the motor and the speed starts to recover. The release mark was pressed by hand
  after letting go, and in 8 of 10 runs it landed after the motor had already recovered.
  Measured from the mark, recovery comes out as 0 s; both numbers are in `testE_runs.csv`.
- **Recovery time:** from release until enc_rpm is back within ±5% of 20 RPM (19–21 RPM)
  and stays there for at least 1 s.

| Mode | Lowest RPM (mean ± SD) | Lowest RPM (range) | Recovery time (mean ± SD) | Recovery time (range) | Runs |
|---|---|---|---|---|---|
| Maintain | 5.7 ± 3.6 | 1.2 – 10.4 | 0.74 ± 0.31 s | 0.51 – 1.25 s | 5 |
| Manual | 10.0 ± 6.1 | 4.6 – 19.3 | 0.46 ± 0.04 s | 0.43 – 0.51 s | 5 |

Per run:

| Run | Lowest RPM | Recovery time | Recovery from release mark | Coil re-syncs |
|---|---|---|---|---|
| Maintain A | 7.8 | 0.61 s | 0.00 s | 0 |
| Maintain B | 1.2 | 0.51 s | 0.00 s | 1 |
| Maintain C | 3.7 | 1.25 s | 0.10 s | 1 |
| Maintain D | 10.4 | 0.83 s | 0.47 s | 0 |
| Maintain E | 5.3 | 0.51 s | 0.00 s | 0 |
| Manual A | 4.6 | 0.49 s | 0.00 s | 0 |
| Manual B | 4.8 | 0.43 s | 0.00 s | 0 |
| Manual C | 19.3 | 0.51 s | 0.00 s | 0 |
| Manual D | 9.5 | 0.45 s | 0.00 s | 0 |
| Manual E | 12.1 | 0.43 s | 0.00 s | 0 |

- **Comparison graph:** `figures/testE_compare_MaintainE_ManualB.png` overlays
  Maintain run E and Manual run B, aligned at the start of each dip. These two pushes were
  about equally strong (lowest 5.3 vs 4.8 RPM). Both recovered in about half a second
  (0.51 s vs 0.43 s), and their curves nearly coincide.
- **Both modes returned to 20 RPM after every push.** Maintain only has to get back to the
  desired speed, not make up the rotation lost during the push.
- **Maintain re-synced the coils twice,** in runs B and C (`maintain_resync` events): the
  push made the rotor slip, so Maintain re-aligned the coils with its actual position.
- **Maintain didn't recover faster than Manual in these runs.** A stepper's step rate never
  changes in Manual, so once the push ends and the rotor catches up, the speed comes back
  on its own.
- **The pushes weren't equal.** The Maintain pushes went lower (mean 5.7 vs. 10.0 RPM), and
  one Manual push barely slowed the motor (19.3 RPM). That limits the comparison between
  the two modes.

## Test F: Feedback hold

Figures: `figures/testF_hold.png` (error from target with the ±1° band, enable column below) and
`figures/testF_summary_table.png` · Table: `tables/testF_summary_table.csv`, `tables/testF_hold.csv`

**How each number is measured**

- **Error from target:** enc_angle_deg minus the step the controller holds: 90°, then 91.8°
  for the 90.9° half-step command. At full step, 90.9° rounds to 91.8°.
- **Peak error:** the largest error from the moment the blade leaves ±1° until the
  correction ends.
- **Time to return:** from leaving ±1° until back inside and staying there.
- **Final error:** the mean of the last 2 s before the next event.
- **Corrections for the half-step target:** enable pulses in the 15 s after the move to it.

| Event | Peak error | Time to return within ±1° | Final error | Corrections (enable pulses) |
|---|---|---|---|---|
| Nudge 1 | +12.0° | 0.21 s | +0.35° | 1 |
| Nudge 2 | +28.9° | 0.55 s | +0.34° | 1 |
| Half-step target 90.9° (held at 91.8°) | – | – | +0.66° | 0 |

| Supply current (from video) | Current |
|---|---|
| Idle (coils off, holding) | pending |
| Correcting (coils on) | pending |

- **Each nudge took one correction.** The blade was back within ±1° in 0.21 s and 0.55 s,
  and settled +0.35° from the target.
- **Half-step target:** zero corrections in 15 s, so the hold doesn't hunt. It settled
  +0.66° from the held step.
- **The peaks were measured with the coils on.** The error was under 1° just before each
  correction switched the coils on (+0.70° and +0.35°). The peak appears after they
  energize, and part of it is the coils' field biasing the encoder (see the note at the
  end).
- **Supply currents:** read them from the video and enter them in `testF_currents.csv`,
  then re-run the script. They're added to the table and the figure caption.

## Test G: Forced desync and return to zero (6 runs)

Figures: `figures/testG_summary_table.png` and `figures/per_run/testG/` (two graphs per run: the over-range run,
and a zoomed Set to Zero with the ±1 step band) · Tables: `tables/testG_summary_table.csv`, `tables/testG_desync.csv`

**How each number is measured**

- **Divergence:** step_angle_deg − enc_cum_deg after the over-range run has stopped and
  settled, both measured from the start of the run.
- **Offset before Set to Zero:** the blade's angle from 0° just before Set to Zero.
- **Final error:** the angle after Set to Zero. Offsets and final angles are given from 0°
  (−180° to +180°).

| Run | Over-range direction | Divergence at end of run | Offset before set to zero (encoder) | Offset before set to zero (protractor) | Final angle (encoder) | Final protractor reading | Final protractor error |
|---|---|---|---|---|---|---|---|
| GCWA | CW | 3,098° (+8.6 rev) | −134.7° | pending | +0.62° | pending | pending |
| GCWB | CW | 2,026° (+5.6 rev) | −163.2° | pending | +0.62° | pending | pending |
| GCWC | CW | 2,207° (+6.1 rev) | −68.3° | pending | +0.62° | pending | pending |
| GCCW | CCW | −3,957° (−11.0 rev) | +82.0° | pending | +0.62° | pending | pending |
| GCCWB | CCW | −2,153° (−6.0 rev) | +175.4° | pending | +0.62° | pending | pending |
| GCCWC | CCW | −2,087° (−5.8 rev) | −4.0° | pending | +0.53° | pending | pending |

- **Every run returned to zero.** After desyncs of 5.6–11.0 revolutions, from starting
  offsets between −163° and +175° on either side of 0°, each run ended at +0.53° to +0.62°
  on the encoder, inside ±1 step.
- **Set to Zero took under 0.7 s.** It uses the absolute encoder, so the lost steps don't
  matter.
- **Protractor readings:** enter the offset before Set to Zero and the final reading for
  each run in `testG_protractor.csv`, then re-run the script. The final protractor error
  column fills in; a reading like 359.5° counts as −0.5°.

---

## Note on the coil-field effect on the encoder

Tests D and F show the same effect diagnosed on the bench on Nov 18: when the coils are
energized, their magnetic field reaches the AS5600 behind the motor and shifts its
reading by several degrees.

- **Test D:** the controller steps one full step too far, then corrects.
- **Test F:** the error jumps when the coils switch on for a hold correction.

These logs were recorded with the full-step controller, which reads the encoder with the
coils energized. The later half-step revision takes every position reading with the coils
off for 0.1 s to avoid this.
