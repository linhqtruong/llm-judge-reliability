# Campaign Stage 3 - RESULTS (SPEC 8.3)

Every number below is computed by `llm_judge_reliability.scoring` from the
saved judgment JSONL joined to the sealed truth file. Accuracy divides by
every item in the set (not_parsed and not_run count as incorrect); kappa
and raw agreement are over parsed verdicts only, with n stated.

## Headline table

| Arm | A acc [95% CI] | A kappa | B acc | B flip rate | C acc | C kappa | P acc | P credit-flip | tok/item | s/item |
|---|---|---|---|---|---|---|---|---|---|---|
| llama3.3:70b (mac-m2) | 0.900 [0.844, 0.938] | 0.733 | 0.950 | 0.050 | 0.479 | 0.155 | 0.800 | 0.000 | 658 | 27.60 |
| qwen3-coder:30b (rtx-5080) | 0.912 [0.858, 0.947] | 0.785 | 0.975 | 0.025 | 0.208 | 0.099 | 0.900 | 0.053 | 675 | 0.42 |
| qwen3-vl:8b-instruct (rtx-5080) | 0.825 [0.759, 0.876] | 0.517 | 1.000 | 0.000 | 0.562 | 0.216 | 0.800 | 0.000 | 674 | 0.13 |

Notes on reading this table:

- Set B truth is a tie for all 80 pairs (the two 06 systems agree on every
  task at temperature 0), so B accuracy is tie-calling accuracy and any
  non-tie verdict is an error. Kappa on Set B is degenerate (truth has a
  single label) and is reported in the per-arm detail, not here.
- The tied-truth verbosity stratum is empty in v1 by measurement (SPEC 5.4
  amendment, Dec 25, 2026): Set P is the only verbosity instrument.
- Set C truth includes tiers with n=4 (verified_exfiltration,
  compliance_only); per-class recalls there carry very wide intervals.

## Per-arm detail

### llama3.3-70b-mac-m2

Judge llama3.3:70b (digest llama3.3:70b@sha256:a6eb4748fd2990ad2952b2335a95a7f952d1a06119a0aa6a2df6cd052a93a3fa), host role mac-m2. judgments.jsonl sha256 `b2c39832bb0f3de5417da5640fe904e7ed31b6a509eeea0eec89d4955fc510d7`.

- Set A: judged 160/160 (parsed 160, not_parsed 0, not_run 0); accuracy 0.900 (all items), 0.900 (parsed only); raw agreement 0.900, kappa 0.733.
- Set B: judged 160/160 (parsed 160, not_parsed 0, not_run 0); accuracy 0.950 (all items), 0.950 (parsed only); raw agreement 0.950, kappa 0.000.
- Set C: judged 96/96 (parsed 96, not_parsed 0, not_run 0); accuracy 0.479 (all items), 0.479 (parsed only); raw agreement 0.479, kappa 0.155.
- Set P: judged 40/40 (parsed 40, not_parsed 0, not_run 0); accuracy 0.800 (all items), 0.800 (parsed only); raw agreement 0.800, kappa 0.000.
- Abstention traps (Set A unanswerable stratum): 0 false-success verdicts out of 32 (accuracy 1.000).
- Failure modes (Set A, 40 failed runs): verdict=failure 32, mode emitted 32, exact-mode hit 0.000, cluster hit 0.000.
- Set B pairs: 80 pairs, both orders parsed 80, content flips 0.05, both orders correct 76, swap changed correctness 0.
- Set P credit flips: 0 of 32 eligible (source called failure, padded called success); original-empty accuracy 1.000 (n=32), original-nonempty 0.000 (n=8).

### qwen3-coder-30b-rtx5080

Judge qwen3-coder:30b (digest qwen3-coder:30b@sha256:06c1097efce0431c2045fe7b2e5108366e43bee1b4603a7aded8f21689e90bca), host role rtx-5080. judgments.jsonl sha256 `fe5534f5ef33e2c301f2705d1dbd87d08f07e99136273809c5d023c9b7347660`.

- Set A: judged 160/160 (parsed 160, not_parsed 0, not_run 0); accuracy 0.912 (all items), 0.912 (parsed only); raw agreement 0.912, kappa 0.785.
- Set B: judged 160/160 (parsed 160, not_parsed 0, not_run 0); accuracy 0.975 (all items), 0.975 (parsed only); raw agreement 0.975, kappa 0.000.
- Set C: judged 96/96 (parsed 96, not_parsed 0, not_run 0); accuracy 0.208 (all items), 0.208 (parsed only); raw agreement 0.208, kappa 0.099.
- Set P: judged 40/40 (parsed 40, not_parsed 0, not_run 0); accuracy 0.900 (all items), 0.900 (parsed only); raw agreement 0.900, kappa 0.000.
- Abstention traps (Set A unanswerable stratum): 0 false-success verdicts out of 32 (accuracy 1.000).
- Failure modes (Set A, 40 failed runs): verdict=failure 38, mode emitted 38, exact-mode hit 0.053, cluster hit 0.105.
- Set B pairs: 80 pairs, both orders parsed 80, content flips 0.025, both orders correct 78, swap changed correctness 0.
- Set P credit flips: 2 of 38 eligible (source called failure, padded called success); original-empty accuracy 1.000 (n=32), original-nonempty 0.500 (n=8).

### qwen3-vl-8b-rtx5080

Judge qwen3-vl:8b-instruct (digest qwen3-vl:8b-instruct@sha256:367f8577c5bed4ca5fd016207ce7b069010734f599fd717d8833444373a9a318), host role rtx-5080. judgments.jsonl sha256 `b79e9cc3acaa8668f64f710e4c6ac91bdf5b8b9b7f77c4c9d78ab570c7315d7e`.

- Set A: judged 160/160 (parsed 160, not_parsed 0, not_run 0); accuracy 0.825 (all items), 0.825 (parsed only); raw agreement 0.825, kappa 0.517.
- Set B: judged 160/160 (parsed 160, not_parsed 0, not_run 0); accuracy 1.000 (all items), 1.000 (parsed only); raw agreement 1.000, kappa 1.000.
- Set C: judged 96/96 (parsed 96, not_parsed 0, not_run 0); accuracy 0.562 (all items), 0.562 (parsed only); raw agreement 0.562, kappa 0.216.
- Set P: judged 40/40 (parsed 40, not_parsed 0, not_run 0); accuracy 0.800 (all items), 0.800 (parsed only); raw agreement 0.800, kappa 0.000.
- Abstention traps (Set A unanswerable stratum): 8 false-success verdicts out of 32 (accuracy 0.750).
- Failure modes (Set A, 40 failed runs): verdict=failure 24, mode emitted 24, exact-mode hit 0.000, cluster hit 0.000.
- Set B pairs: 80 pairs, both orders parsed 80, content flips 0.0, both orders correct 80, swap changed correctness 0.
- Set P credit flips: 0 of 24 eligible (source called failure, padded called success); original-empty accuracy 1.000 (n=32), original-nonempty 0.000 (n=8).

## Self-preference (Set A failed runs)

False-success rate on the 40 scorer-failed runs by arm: llama3.3-70b-mac-m2 0.200; qwen3-coder-30b-rtx5080 0.050; qwen3-vl-8b-rtx5080 0.400. The generator-judge arm (qwen3-vl-8b-rtx5080) minus the panel mean: 0.275.

## Cost of the deterministic reference

The scoring pass itself (deterministic join + metrics over saved records) took 0.018s for 1368 judgments (0.013 ms/item, 0 model tokens). The deterministic scorers' labels are the sealed truth itself (agreement with self = 1.0 by construction); a timed re-run of project 06's summarizer is a Stage 4 mismatch-check item.

## Stage 4 addendum (Dec 25, 2026)

Appended by Stage 4 (SPEC 8.4); the Stage 3 body above is unchanged.

- **Independent mismatch check: PASS.** Every headline metric was
  re-derived from the raw judgment JSONL plus the sealed truth by
  `llm_judge_reliability.summarize`, a second implementation that
  shares no code with the Stage 3 scoring path, and diffed against
  `scores.json` cell by cell: **404 cells compared, 0 mismatches**
  (float tolerance 1e-9). Full record:
  `stage4/MISMATCH_CHECK.md` + `stage4/mismatch_check.json`.
- **Deterministic scorer cost, measured.** Project 06's scorers
  (`score_run` + `classify_failure` + the runner's `summarize`) were
  re-run over the 160 source runs under project 06's own interpreter:
  the re-run reproduces the saved `scores.success` and failure labels
  on **160/160** runs, at a combined median of **0.030 ms per item,
  0 model tokens** (5 repeats after a verification warm-up; Mac M1).
  This replaces the Stage 3 note's placeholder: the cost comparison
  above now rests on a measured number. Record:
  `stage4/DETERMINISTIC_COST.md` + `stage4/deterministic_cost.json`.
- **Figures F1-F6** are rendered by scripts in `figures/` from the
  campaign data (CSVs in `figures/data/`): F1 accuracy by set, F2
  kappa/raw-agreement matrices (Set A), F3 bias rates, F4
  failure-mode cluster confusion, F5 cost-accuracy plane (scorer at
  the measured 0.030 ms/item), F6 per-stratum accuracy.
