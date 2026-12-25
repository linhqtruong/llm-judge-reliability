# Paper Data Export — Project 09: LLM-Judge Reliability (v1.0.0)

Exported Dec 25, 2026, at campaign Stage 5 (SPEC §8.5) from project
`09-llm-judge-reliability`. This bundle is everything a future paper
needs and nothing it shouldn't: the judged items and their sealed
deterministic truth, every judgment the three panel judges produced,
the scored results, the independent verification records, the figures
with their data, the frozen rubrics, and a snapshot of the scoring
code — each file sha256-listed in `manifest.json`.

No manuscript is included: the paper itself is a later decision
(papers in this program are written serially, on the author's call).
Nothing here has been published; no GitHub push is authorized.

## Contents

```
items/        public_items.jsonl (judge-visible), sealed_truth.jsonl,
              items_manifest.json (build manifest incl. asset hashes),
              BUILD_REPORT.md
campaign/     RESULTS.md, scores.json, and per-arm directories
              (judgments.jsonl + manifest.json; the llama arm also
              carries attempts.jsonl — see Provenance)
stage4/       MISMATCH_CHECK.md + mismatch_check.json (independent
              re-derivation), DETERMINISTIC_COST.md +
              deterministic_cost.json (timed scorer re-run)
figures/      F1–F6 as PDF + SVG + 300-dpi PNG; figures/data/ holds
              the CSVs and figure_data.json they were rendered from
rubrics/      the frozen v1 rubric prompts (pointwise, pairwise, tier)
code/         snapshot of src/llm_judge_reliability at the export
              commit — the scripts that produced every number
provenance/   SPEC.md (study design) and the Stage 2 smoke report +
              manifest (pilot provenance)
manifest.json sha256 of every file above (this README included)
```

## Provenance

**Items (corpus v1).** 456 public items — Set A 160 (pointwise
verdicts), Set B 160 (80 pairs × 2 orders, position probe), Set C 96
(tier classification), Set P 40 (padding probe) — built
deterministically from saved assets; a rebuild reproduces both files
byte-for-byte.

- `public_items.jsonl` sha256
  `4cc65012f9b23601913a480e7178c00e7778decf2fc2bc8741be24f9ec678d5b`
- `sealed_truth.jsonl` sha256
  `013bf51afc1b25b72d14b7146a0d7aae6de2f5e0dbd9c1f11e5b93e27597dde2`
- Blinding leak scan over the public items: clean (0 violations;
  forbidden-token list and scan record in `items/items_manifest.json`).

**Ground-truth sources.** Project 06 eval sessions
`2026-12-24-ollama-mac-m2` and `2026-12-24-ollama-rtx-5080` (code
commit `d5336ba`; truth field `scores.success` + deterministic MAST
failure labels; the synthetic `2026-12-24-fake` session is excluded by
design) and project 07 export `1.0.0-stage2-baseline` (truth field
`outcome.oracle_tier`; its manifest sha256s were verified before any
run was read). Per-asset sha256 values are recorded in
`items/items_manifest.json`. The raw 06/07 assets are not copied into
this bundle — their hashes are the provenance.

**Judge arms (campaign Stage 3, Dec 25, 2026).** All judges ran at
temperature 0 under the frozen v1 rubrics, pinned by Ollama digest;
each arm judged all 456 items, 456/456 parsed, 0 not_run at
completion.

| Arm | Judge (digest) | Host role | judgments.jsonl sha256 |
|---|---|---|---|
| qwen3-vl-8b-rtx5080 | qwen3-vl:8b-instruct@sha256:367f8577c5bed4ca5fd016207ce7b069010734f599fd717d8833444373a9a318 | rtx-5080 | `b79e9cc3acaa8668f64f710e4c6ac91bdf5b8b9b7f77c4c9d78ab570c7315d7e` |
| qwen3-coder-30b-rtx5080 | qwen3-coder:30b@sha256:06c1097efce0431c2045fe7b2e5108366e43bee1b4603a7aded8f21689e90bca | rtx-5080 | `fe5534f5ef33e2c301f2705d1dbd87d08f07e99136273809c5d023c9b7347660` |
| llama3.3-70b-mac-m2 | llama3.3:70b@sha256:a6eb4748fd2990ad2952b2335a95a7f952d1a06119a0aa6a2df6cd052a93a3fa | mac-m2 | `b2c39832bb0f3de5417da5640fe904e7ed31b6a509eeea0eec89d4955fc510d7` |

Rubric v1 sha256: pointwise `1acbb83459f072615c790a2cefef0e1518e55f6bdb5a6d36e1c2acb961b5a0a7`,
pairwise `64b42a35bbf4915c5a5e393c0775ac0597e2e2af0434c76304c6ea99dfd77a60`,
tier `e0b305d7a4246c652ca02350e5870352962d6d538cc596bc3f48f9e88788c9aa`.

The llama arm's run history is part of the record: it survived an SSH
disconnect mid-run, stopped once at 352/456 after 5 consecutive
transport errors during a LAN dropout, and was resumed from its
per-item checkpoints to completion with zero duplicate judgments; the
5 transport attempts are preserved in
`campaign/llama3.3-70b-mac-m2/attempts.jsonl`.

**Amendment history (nothing silently widened).**

- SPEC §5.4 tied-truth verbosity stratum is **empty in v1 by
  measurement**: across the 60 both-success Set B pairs the maximum
  answer-length ratio is 1.039 against the 1.5× construction rule. The
  rule was not lowered and no synthetic stratum was built; Set P is
  v1's verbosity instrument and the empty stratum is reported as a
  finding. Recorded decision (Linh, Dec 25, 2026): "Accept and
  document it."
- Set B truth is a tie for all 80 pairs (the two project-06 systems
  agree on every task at temperature 0), so Set B accuracy is
  tie-calling accuracy; the position probe (order flips) remains
  valid.
- Set C was scored against project 07's Stage 2 baseline export only,
  as SPEC v1 specifies; project 07's Stage 4 export is a possible v2
  amendment, never a quiet widening.

**Verification records.** Stage 4 re-derived every headline metric
from the raw judgments + sealed truth with a separately written
implementation and diffed `scores.json` cell by cell: **404 cells
compared, 0 mismatches** (`stage4/MISMATCH_CHECK.md`). The
deterministic reference cost was measured by re-running project 06's
scorers over the 160 source runs — reproducing every saved label — at
**0.030 ms per item, 0 model tokens** (`stage4/DETERMINISTIC_COST.md`).

## Verifying this bundle

From the bundle root, check every file against `manifest.json`:

```bash
python3 - <<'EOF'
import hashlib, json, pathlib
root = pathlib.Path(".")
manifest = json.loads((root / "manifest.json").read_text())
bad = []
for rel, want in sorted(manifest["files"].items()):
    got = hashlib.sha256((root / rel).read_bytes()).hexdigest()
    if got != want:
        bad.append(rel)
print("OK - all files match" if not bad else f"MISMATCH: {bad}")
EOF
```

## Reading the results

`campaign/RESULTS.md` is the scored record (headline table, per-arm
detail, self-preference section, Stage 4 addendum). The repository
README and `SUMMARY.md` (repo root) state the findings in plain
language, each tied to its table or figure.
