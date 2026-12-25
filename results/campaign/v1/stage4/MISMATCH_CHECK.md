# Stage 4 - Independent mismatch check (SPEC 8.4)

Every headline metric of the Stage 3 campaign was re-derived from the
raw judgment JSONL files plus the sealed truth file by
`llm_judge_reliability.summarize`, a second implementation that shares
no code with the Stage 3 scoring path, and diffed against
`scores.json` cell by cell (float tolerance 1e-9).

- Cells compared: 404
- Mismatches: 0
- Verdict: **PASS - all compared cells agree**

Excluded from comparison (not campaign statistics):

- `scores.deterministic_scoring_pass.wall_seconds (timing of the original scoring run)`
- `scores.deterministic_scoring_pass.ms_per_judged_item (derived from wall_seconds)`
- `scores.deterministic_scoring_pass.note (prose)`
- `scores.campaign_dir (path string)`
