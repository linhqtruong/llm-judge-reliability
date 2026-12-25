# Stage 4 - Deterministic scorer cost re-run (SPEC 8.4)

Project 06's deterministic scorers (`score_run` + the MAST
`classify_failure` classifier, plus the runner's `summarize`
aggregation) were re-run over the 160 saved real-session runs
that project 09's Set A/B/P items were built from, timed with
5 repeats after one warm-up/verification pass,
under project 06's own interpreter on the Mac M1.

- Runs re-scored: 160
- Saved `scores.success` reproduced: 160/160
- Saved failure labels reproduced: 160/160
- Scoring pass: median 0.0046s (0.029 ms/run)
- Summarize pass: median 0.0002s (0.001 ms/run)
- **Combined deterministic cost: 0.030 ms per judged item, 0 model tokens**

Against the judges' measured costs (see the RESULTS headline
table: ~660-675 tokens per item and mean latencies from 0.13s to
27.6s per item), the deterministic reference costs orders of
magnitude less wall time per item and no tokens at all. Its
labels are the sealed truth, so its agreement with itself is
1.0 by construction; the cost figure is the measured quantity.
