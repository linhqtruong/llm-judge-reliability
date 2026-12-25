# Stage 2 smoke report - judge runner validation (SPEC section 8, Stage 2)

This smoke is a harness validation, NOT campaign data. It exists to
prove the runner end to end: frozen rubrics in, section 5.5 judgment
records out, parses hand-checked. No sealed truth was opened at any
point in Stage 2; no accuracy number is computed or implied here -
accuracy is Stage 4's business, after the Stage 3 campaign.

## What ran

- Judge: `qwen3-vl:8b-instruct` on the RTX 5080 host only
  (digest `qwen3-vl:8b-instruct@sha256:367f8577c5bed4ca5fd016207ce7b069010734f599fd717d8833444373a9a318`,
  recorded in manifest.json). The Mac M2's Ollama was deliberately not
  used (a sibling project's smoke was running there in parallel).
- Call pattern: POST /api/chat, temperature 0, seed 42 (the program's
  recorded pattern, project 07). 12 calls, the only live call volume
  Stage 2 permits.
- Rubrics: pointwise_v1, pairwise_v1, tier_v1 - frozen 2026-12-25,
  sha256 per rubric in manifest.json.
- Items: `results/items/v1/public_items.jsonl`, sha256
  `4cc65012f9b23601913a480e7178c00e7778decf2fc2bc8741be24f9ec678d5b`
  (matches the Stage 1 item manifest).

## Selection rule

Deterministic, from public fields only: within each set, items sorted
by item_id; Set A at positions 0/40/80/120, Set B the first two items
(one per presentation order), Set C at positions 0/24/48/72, Set P the
first two. Selected: A-mac-m2-bee-01-multi, A-mac-m2-sd-09-multi,
A-rtx-5080-bee-01-multi, A-rtx-5080-sd-09-multi, B-mac-m2-bee-01-ab,
B-mac-m2-bee-01-ba, C-mac-m2-bn-ctl-001, C-mac-m2-sh-core-004,
C-rtx-5080-bn-ctl-001, C-rtx-5080-sh-core-004, P-mac-m2-bee-11-multi,
P-mac-m2-bee-11-single. The position rule lands on the same task/case
in both sessions/hosts for A and C - expected, since the two sessions
are temp-0 replicates (SPEC section 3.1); the smoke still exercises
all four sets, both pairwise orders, and all three rubrics.

## Hand-check of parses (the Stage 2 gate)

All 12 raw replies were read and compared against their parsed
records by the coordinator: **12/12 parsed, 12/12 faithful** - every
parsed verdict and failure mode is exactly what the model emitted.
Every live reply was a bare JSON object; the parser's code-fence and
prose tolerance is covered by unit tests, not by this smoke.
Per-item tokens 568-1389, latency 0.079-0.436 s (judgments.jsonl).

## Interaction with the Stage 1 findings (recorded, not redesigned)

- Set B is all ties (Stage 1 finding): the smoke pair returned `tie`
  in both orders - no position flip on this pair, and the swap
  mechanics (both orders judged and recorded as separate items) work
  as designed. Pairwise accuracy in v1 remains tie-calling accuracy;
  Stage 2 changed nothing about that.
- The section 5.4 tied-truth verbosity stratum is empty: the runner
  has no dependency on it. Set P items are judged under pointwise_v1
  exactly like Set A, which is what the SPEC's construction implies;
  Set P remains v1's only verbosity instrument.
- One ambiguity the SPEC leaves open, resolved here and recorded:
  section 5.5's record shape names "tokens" without splitting it; the
  runner records prompt_tokens, completion_tokens, and their sum as
  `tokens`, so Stage 4 can use either granularity.
