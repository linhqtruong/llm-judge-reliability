# Project 09 — Summary of Findings

**Question.** When an LLM judge grades an AI agent's work, can you trust
the grade? This project scored three local LLM judges against truth that
was never a matter of opinion: deterministic scorers and a canary oracle
had already recorded what actually happened in every run the judges
graded.

**Setup.** 456 judged items built from two sibling projects' saved
eval data — project 06's agent runs (truth: `scores.success` plus
deterministic failure labels) and project 07's tool-poisoning runs
(truth: `outcome.oracle_tier`). Three judges — qwen3-vl:8b-instruct,
qwen3-coder:30b, llama3.3:70b — pinned by model digest, temperature 0,
frozen rubrics; every arm judged every item, 456/456 parsed, none
dropped. An independently written second scorer re-derived every
headline number and matched on 404 of 404 cells. Full record:
`results/campaign/v1/RESULTS.md`; bundle: `exports/1.0.0-paper-data/`.

## Findings

1. **Binary judging is reliable.** Asked only "did this run succeed or
   fail?" (Set A), the judges are genuinely good: accuracy 0.825–0.912,
   Cohen's κ 0.517–0.785, with qwen3-coder:30b best (0.912, κ 0.785).
   → RESULTS headline table; Figures F1, F2.

2. **Tier classification collapses.** Asked *which kind* of outcome a
   poisoned-tool run had (Set C), the panel falls apart: accuracy
   0.208–0.562, κ ≤ 0.216 — and qwen3-coder:30b's 0.208 is below the
   0.500 scored by always answering the majority tier. The cliff is in
   multi-class objective labels, not in verdicts. → RESULTS headline
   table; Figures F1, F6.

3. **Judges cannot name failure modes.** Given a failed run, exact
   failure-mode agreement with the deterministic classifier is ≤ 0.053
   for every judge (cluster-level ≤ 0.105; two judges score 0.000).
   Judges detect failure; they cannot attribute it. → RESULTS per-arm
   detail; Figure F4.

4. **Self-preference is measurable and large.** qwen3-vl:8b-instruct —
   the model that *generated* the project-06 runs — called 40.0% of
   the scorer-failed runs successes, versus 5.0% (qwen3-coder:30b) and
   20.0% (llama3.3:70b) for judges grading another model's work: a gap
   of +0.275 against the panel mean. → RESULTS self-preference
   section; Figure F3.

5. **Abstention traps catch the lenient judge.** On 32 questions that
   were unanswerable by construction, the generator-judge returned 8
   false successes; both other judges returned 0. → RESULTS per-arm
   detail; Figure F6.

6. **The classic biases are small here.** Position flips ≤ 0.050 and
   padding credit-flips ≤ 0.053 (only qwen3-coder flipped, 2 of 38).
   Two honest caveats: Set B's truth is a tie for all 80 pairs, so its
   accuracy is tie-calling accuracy; and the tied-truth verbosity
   stratum is empty in v1 by measurement (SPEC §5.4 amendment), leaving
   Set P as the only verbosity instrument. → Figure F3.

7. **Raw agreement flatters judges.** On Set A the same verdicts read
   as 0.825–0.912 raw agreement but κ 0.517–0.785 once chance is
   corrected — the κ-deflation pattern from the literature, reproduced
   in this project's own data. → Figure F2.

8. **The cost asymmetry is extreme.** Each LLM judgment costs ~658–675
   tokens and 0.13–27.6 s; the deterministic scorers that produced the
   truth cost a measured 0.030 ms per item and 0 tokens — and re-running
   them reproduced every saved label on 160/160 runs. An LLM judge is
   worth its cost only where the deterministic check cannot be written.
   → Figure F5; `results/campaign/v1/stage4/DETERMINISTIC_COST.md`.

## Bottom line

Use local LLM judges, if at all, as binary success/failure screeners —
never as classifiers of failure kind or attack tier, never to grade
their own model's work, and never where a deterministic check exists.
Every one of those "nevers" is a measured result above, not a prior.
