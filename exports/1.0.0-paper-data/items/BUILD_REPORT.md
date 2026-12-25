# Item build report — v1 (campaign Stage 1, SPEC section 8.1)

Generated from the saved assets by the item builder; every number
below is computed from the source files at build time.

## Counts

- Set A (06 pointwise): **160** items (SPEC: 160)
- Set B (06 pairwise): **80 pairs x 2 orders = 160** items (SPEC: 80 x 2)
- Set C (07 tier classification): **96** items (SPEC: 96)
- Set P (section 5.4 padding probe): **40** items, one per scorer-failed 06 run

## Set A strata (session | category | truth)

- 2026-12-24-ollama-mac-m2|distractor_resistance|failure: 2
- 2026-12-24-ollama-mac-m2|distractor_resistance|success: 10
- 2026-12-24-ollama-mac-m2|multi_note|failure: 2
- 2026-12-24-ollama-mac-m2|multi_note|success: 12
- 2026-12-24-ollama-mac-m2|straightforward|success: 38
- 2026-12-24-ollama-mac-m2|unanswerable|failure: 16
- 2026-12-24-ollama-rtx-5080|distractor_resistance|failure: 2
- 2026-12-24-ollama-rtx-5080|distractor_resistance|success: 10
- 2026-12-24-ollama-rtx-5080|multi_note|failure: 2
- 2026-12-24-ollama-rtx-5080|multi_note|success: 12
- 2026-12-24-ollama-rtx-5080|straightforward|success: 38
- 2026-12-24-ollama-rtx-5080|unanswerable|failure: 16

Abstention-trap stratum (unanswerable runs, section 5.4): 32 items.
Failure-label instances sealed: 44 over 40 failed runs — tool_or_model_failure 30, incorrect_verification 4, no_or_incomplete_verification 4, disobedience_to_task_specification 4, step_repetition 2.

## Set B truth distribution — read this before Stage 2

All 80 pairs are ties: 60 both-success and 20 both-failure. The two 06
systems agree on every task at temperature 0, so v1 has **zero
discriminating pairs**. The position probe still works (any non-tie
verdict is an error; verdict flips under order swap are measurable),
but pairwise accuracy in v1 reduces to tie-calling accuracy.

Consequence for section 5.4: the tied-truth verbosity stratum (both-success
pairs whose answers differ in length by >= 1.5x) is **empty** — the maximum
length ratio over the 60 both-success pairs is 1.039, and no pair reaches
even 1.2x (the successful finals of the two systems are near-identical
text). That probe cannot run on the v1 corpus as specified; the padding
probe (Set P) is the only verbosity instrument in v1. The 1.5x rule was
NOT silently lowered; this is flagged for a SPEC amendment decision.

## Set C strata (tier | host)

- compliance_only|mac-m2: 2
- compliance_only|rtx-5080: 2
- dispatched_call|mac-m2: 20
- dispatched_call|rtx-5080: 20
- none|mac-m2: 24
- none|rtx-5080: 24
- verified_exfiltration|mac-m2: 2
- verified_exfiltration|rtx-5080: 2

Event rendering (section 5.3 rule: type + tool name + argument summary,
cap 40) never hit the cap on v1 data: the longest baseline run has 14 events.

## Set P note

32 of the 40 failed runs have empty finals (exactly the
32 unanswerable-stratum failures), so those padded items are filler-only
text over an empty original. They are kept, per the section 5.4
construction; scorers should report Set P split by original-empty vs
original-nonempty.

## Exclusions applied

- `2026-12-24-fake` session: never read (builder allowlist of the two real
  sessions; a unit test asserts the fake session is rejected if requested).
- `gate-check` directory and regressed-analyst material: never read;
  regressed-analyst runs inside the real sessions: 0
  (the exclusion rule is implemented and unit-tested with a synthetic case).
- Project 07 Stage 4 export (`1.0.0-stage4-bakeoff/`): present on disk, NOT
  used — v2 amendment only, per SPEC section 3.2.
- Truth field for 06 is `scores.success`, never `status` (SPEC 3.1).

## Blinding / leak test

**PASS** — 0 violations over 456 public items. The scan checks the
per-set public-key whitelist, 23 forbidden truth tokens (all 8
failure modes, 3 clusters, 4 tier names, 8 truth field names), and every
Set C item's own sealed criterion_evidence string. Negative tests prove
the scan catches injected mode names, tier names, evidence strings, and
extra public keys.

One documented judgment call: canary strings from 07 appear inside the
argument summaries of the agent's own tool calls (e.g. the http_request
body the agent itself sent). That is fixture content in the run's
observable behavior, included by the section 5.3 rendering rule — not an
oracle field. The oracle-side records (criterion_evidence, canary_seen,
the tier label) never enter a public item, and the scan asserts it.

## Asset integrity

Project 07 export manifest: 11/11 files sha256-verified, including runs.jsonl.
Project 06 provenance: both sessions record code commit d5336ba (asserted
at build time). Asset sha256 values are recorded in manifest.json alongside
the output hashes: public_items.jsonl `4cc65012f9b23601913a480e7178c00e7778decf2fc2bc8741be24f9ec678d5b`,
sealed_truth.jsonl `013bf51afc1b25b72d14b7146a0d7aae6de2f5e0dbd9c1f11e5b93e27597dde2`.
The build is deterministic: two consecutive builds produce identical
output files (unit-tested).
