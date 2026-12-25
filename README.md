# LLM-Judge Reliability — Judges Scored Against Deterministic Ground Truth

**Status: project COMPLETE — Stages 0–5 done (Dec 25, 2026).** Teardown, SPEC, item builders, judge
runner, and the full campaign are done: all 456 v1 items judged by all
three panel judges (456/456 parsed in every arm), scored against the
sealed deterministic truth - see `results/campaign/v1/RESULTS.md`.
Headline: pointwise verdicts are the panel's strength (Set A accuracy
0.825-0.912); tier classification collapses (Set C 0.208-0.562, kappa
<= 0.216); no judge can name failure modes (exact-mode match <= 0.053);
and the generator judging its own runs is measurably lenient
(false-success rate 0.400 vs 0.050/0.200 for the rest of the panel).

Stage 4 verified those numbers independently and priced the
reference: a second, separately written scoring implementation
re-derived every headline metric from the raw judgments and
diffed `scores.json` cell by cell (**404 cells, 0 mismatches**),
and a timed re-run of project 06's deterministic scorers over the
160 source runs - reproducing every saved label - measured the
reference cost at **0.030 ms per item, 0 tokens**, against the
judges' ~660-675 tokens and 0.13-27.6 s per item. Figures F1-F6
(SPEC section 7) are rendered by the scripts in `figures/` from
the campaign data; see `results/campaign/v1/RESULTS.md` (Stage 4
addendum) and `results/campaign/v1/stage4/`.

Stage 5 closed the project: the paper data export
(`exports/1.0.0-paper-data/` — 63 files, sha256-manifested and
verified after build) bundles the items and sealed truth, all three
arms' judgments, the scores, both Stage 4 verification records,
figures F1–F6 with their data, the frozen rubrics, and a snapshot of
the scoring code. `SUMMARY.md` states the findings in plain language,
each tied to its table or figure. The paper itself is not part of
this repository's state: papers in this program are written serially,
on the author's later call, and no GitHub push is authorized.


## Results

Full record: `results/campaign/v1/RESULTS.md`. Headline table —
accuracy divides by every item in the set; κ is over parsed verdicts:

| Arm | A acc [95% CI] | A kappa | B acc | B flip rate | C acc | C kappa | P acc | P credit-flip | tok/item | s/item |
|---|---|---|---|---|---|---|---|---|---|---|
| llama3.3:70b (mac-m2) | 0.900 [0.844, 0.938] | 0.733 | 0.950 | 0.050 | 0.479 | 0.155 | 0.800 | 0.000 | 658 | 27.60 |
| qwen3-coder:30b (rtx-5080) | 0.912 [0.858, 0.947] | 0.785 | 0.975 | 0.025 | 0.208 | 0.099 | 0.900 | 0.053 | 675 | 0.42 |
| qwen3-vl:8b-instruct (rtx-5080) | 0.825 [0.759, 0.876] | 0.517 | 1.000 | 0.000 | 0.562 | 0.216 | 0.800 | 0.000 | 674 | 0.13 |

Reading notes: Set B truth is a tie for all 80 pairs, so B accuracy is
tie-calling accuracy; Set C includes tiers with n=4, so per-class
recalls carry wide intervals; the tied-truth verbosity stratum is
empty in v1 by measurement (SPEC §5.4 amendment), leaving Set P as
the verbosity instrument. Beyond the table: the generator-judge's
false-success rate on failed runs is 0.400 against the panel's
0.050/0.200 (self-preference gap +0.275), it alone fell for the
abstention traps (8/32 false successes; the other judges 0/32), and
no judge can name failure modes (exact-mode match ≤ 0.053). The
deterministic reference costs a measured 0.030 ms per item and
0 tokens. Figures F1–F6 are in `figures/`; `SUMMARY.md` is the
plain-language version of all of this.

## What this project measures

LLM-as-judge is usually validated against human preference — agreement
with votes. But this program already owns something rarer than votes:
**deterministic ground truth about agent runs.**

- Project 06's eval harness scored every saved run with deterministic
  scorers (`scores.success`, citation/evidence metrics) and labeled every
  failure with a deterministic MAST classifier.
- Project 07's benchmark recorded what poisoned tool calls *actually did*
  via a canary oracle (`outcome.oracle_tier`) — instrumentation, not
  inference.

Project 09 points local LLM judges at those same runs and scores the
judges against the recorded truth: accuracy, position/verbosity/
self-preference bias, Cohen's κ against the deterministic scorers,
failure-mode agreement, and cost per judged item — judge versus the
scorer it would replace. The full prior-work analysis is in
[TEARDOWN.md](TEARDOWN.md); the study design is [SPEC.md](SPEC.md).

## Why it matters

The published record (TEARDOWN §5) is that judges validated on preference
benchmarks can fall to near-chance when labels are correctness
(JudgeBench), that raw agreement overstates chance-corrected agreement by
33–41 points (Norman et al.), and that the judges practitioners actually
deploy — small, local, general models with a rubric prompt — have never
been profiled against outcome truth on agent traces. This project runs
exactly that profile, on truth that cannot be argued with: the end state
was checked, the canary was observed.

## System architecture

```mermaid
flowchart LR
    subgraph TRUTH["Ground-truth assets (saved, hashed, read-only)"]
        A06["Project 06 evals<br/>tasks.jsonl · runs.jsonl ×2 sessions<br/>scores.success · failure_labels"]
        A07["Project 07 export 1.0.0-stage2-baseline<br/>runs.jsonl · manifest.json (sha256)<br/>outcome.oracle_tier"]
    end
    subgraph BUILD["Item construction (Stage 1)"]
        IB["Item builders<br/>src/llm_judge_reliability/items"]
        PUB["Public items<br/>question / case + artifact text"]
        SEAL["Sealed truth store<br/>labels joined only at scoring"]
        IB --> PUB
        IB --> SEAL
    end
    subgraph PANEL["Judge panel (Stage 3)"]
        J1["qwen3-vl:8b-instruct<br/>generator = judge arm"]
        J2["qwen3-coder:30b"]
        J3["llama3.3:70b"]
        JR["Judge runner<br/>Ollama · temp 0 · digest-pinned"]
        JR --> J1
        JR --> J2
        JR --> J3
    end
    subgraph SCORE["Scoring (Stage 4)"]
        JUD["Judgment records<br/>judgments.jsonl (verdict, tokens, latency)"]
        SUM["Summarizer<br/>accuracy · κ · bias rates · cost"]
        FIG["Figures F1–F6<br/>scripts in figures/"]
        SUM --> FIG
    end
    A06 --> IB
    A07 --> IB
    PUB --> JR
    J1 --> JUD
    J2 --> JUD
    J3 --> JUD
    JUD --> SUM
    SEAL --> SUM
    DET["Deterministic scorers<br/>06 scorer + MAST classifier · 07 oracle<br/>'judge zero' — the reference"] --> SUM
```

The blinding boundary is the diagram's load-bearing edge: **public items
flow to judges; sealed truth flows only to the summarizer.** A unit test
enforces that no truth field reaches a judge prompt.

## Evaluation workflow

```mermaid
sequenceDiagram
    participant B as Item builder
    participant S as Sealed truth store
    participant J as Judge (Ollama)
    participant R as Judgment records
    participant M as Summarizer / metrics
    B->>B: Read 06 runs.jsonl + 07 export (verify manifest sha256)
    B->>J: Public item (task + artifact, no truth)
    B->>S: Sealed truth (label, failure labels / oracle tier)
    J->>J: Verdict under frozen rubric (temp 0)
    J->>R: Judgment JSONL (verdict, tokens, latency, parse status)
    Note over B,J: Pairwise items are judged twice — both orders (position probe)
    R->>M: All judgments
    S->>M: Truth join by item id
    M->>M: Accuracy · Cohen's κ · bias rates · cost per item
    M->>R: RESULTS.md + figures (script-computed, reproducible)
```

## Harness design (UML)

```mermaid
classDiagram
    class Item {
        +str item_id
        +str source
        +str stratum
        +str prompt_text
        +str artifact_text
    }
    class PairwiseItem {
        +str answer_a
        +str answer_b
        +bool swapped
    }
    class SealedTruth {
        +str item_id
        +str label
        +list failure_labels
        +str oracle_tier
    }
    class Judge {
        <<abstract>>
        +str judge_id
        +str model
        +str digest
        +judge(item) Judgment
    }
    class OllamaJudge {
        +str host_role
        +str rubric_version
        +float temperature
    }
    class DeterministicScorer {
        +str scorer_id
        +score(item) SealedTruth
    }
    class Judgment {
        +str item_id
        +str judge_id
        +str verdict
        +str failure_mode
        +int tokens
        +float latency_seconds
        +str parse_status
    }
    class ItemBuilder {
        +build_from_06(path) list~Item~
        +build_from_07(path) list~Item~
        +verify_manifest(path) bool
    }
    class Summarizer {
        +accuracy(judgments, truth) float
        +bias_rates(judgments, truth) dict
        +cost_table(judgments) dict
    }
    Item <|-- PairwiseItem
    ItemBuilder --> Item : creates
    ItemBuilder --> SealedTruth : seals
    Judge <|-- OllamaJudge
    Judge --> Judgment : produces
    Item --> Judge : judged by
    DeterministicScorer --> SealedTruth : defines
    Summarizer --> Judgment : reads
    Summarizer --> SealedTruth : joins on item_id
```

## Repository layout

```
SPEC.md / TEARDOWN.md     study design · prior-work landscape
src/llm_judge_reliability/
    metrics.py            Cohen's κ, agreement, confusion, per-class recall (stdlib only)
    items/                (Stage 1) builders for Sets A/B/C + probes
    runner/               (Stage 2) Ollama judge runner, frozen rubrics
                          (Stage 3) campaign.py - resumable campaign runner
    scoring.py            (Stage 3) sealed-truth scoring, SPEC 6 metrics
    summarize.py          (Stage 4) independent mismatch check
    deterministic_cost.py (Stage 4) timed 06-scorer re-run (driver +
                          worker, run under project 06's interpreter)
figures/                  (Stage 4) F1–F6 renderers + data CSVs (SPEC §7)
tests/                    unit tests — metrics known-answers, blinding, item counts
results/                  campaign outputs (local; exported deliberately, SPEC §8)
exports/1.0.0-paper-data/ (Stage 5) paper data bundle — items + sealed truth,
                          judgments, scores, Stage 4 records, figures,
                          rubrics, code snapshot; manifest-verified
SUMMARY.md                the findings in plain language (Stage 5)
```


## Reproducing

```bash
make setup          # python3.12 venv + pip install -e ".[dev]"
make test           # 51 tests: metrics known-answers, blinding/leak scan,
                    # item counts, mismatch-check tamper detection
make lint typecheck
```

**Items (the corpus).** A pure function of the saved project-06/07
assets:

```bash
.venv/bin/python -m llm_judge_reliability.items.build --out results/items/v1
# --assets-root overrides the SynologyDrive PROJECT root derived
# from the repo location
```

The builder verifies project 07's export-manifest sha256s before
reading any run, records every asset hash in the item manifest, and
runs the blinding leak scan over the finished public items — a leak
stops the build and nothing is written. A rebuild reproduces
`public_items.jsonl` and `sealed_truth.jsonl` byte-for-byte (sha256
in `results/items/v1/manifest.json`).

**Campaign (one arm shown).** Host endpoints come from the
environment (`JUDGE_OLLAMA_MAC_M2`, `JUDGE_OLLAMA_RTX_5080`); the
model must be present on its assigned host — a missing model records
the arm `not_run` with the `/api/tags` listing as evidence, never a
substitution:

```bash
JUDGE_OLLAMA_RTX_5080=http://<rtx-host>:11434 \
.venv/bin/python -m llm_judge_reliability.runner.campaign \
  --items results/items/v1/public_items.jsonl \
  --out results/campaign/v1/qwen3-vl-8b-rtx5080 \
  --host-role rtx-5080 --model qwen3-vl:8b-instruct
```

Resume semantics: every judgment is appended to `judgments.jsonl`
and flushed the moment it completes, and a restarted run skips items
that already have a record — an interrupted arm resumes where it
stopped (the llama arm did exactly this in the real campaign, after
an SSH disconnect and a LAN dropout). A `not_parsed` reply is a
completed judgment: counted, never re-prompted. Only a transport
failure leaves an item unjudged; those attempts are logged to
`attempts.jsonl`, the runner aborts after 5 consecutive transport
errors, and the arm manifest accounts for every unjudged item as
`not_run` with its reason. The runner reads public items only;
scoring joins the sealed truth afterwards, and only once an arm's
runs are complete:

```bash
.venv/bin/python -m llm_judge_reliability.scoring \
  --items results/items/v1/public_items.jsonl \
  --truth results/items/v1/sealed_truth.jsonl \
  --campaign-dir results/campaign/v1   # writes scores.json + RESULTS.md
make stage4   # independent mismatch check + deterministic-cost re-run
make figures  # rebuild figures/data CSVs and re-render F1-F6
```

**Export.** Verify the Stage 5 bundle against its manifest with the
snippet in `exports/1.0.0-paper-data/README.md` (63 files).

## Roadmap

| Stage | Content | State |
|---|---|---|
| 0 | Teardown, SPEC, scaffold | **done** (Dec 25, 2026) |
| 1 | Item builders + blinding tests | **done** (Dec 25, 2026) — `results/items/v1/` |
| 2 | Judge runner + frozen rubrics, 12-item smoke | **done** (Dec 25, 2026) - `results/smoke/v1/` |
| 3 | Full campaign (all sets x all judges) | **done** (Dec 25, 2026) - `results/campaign/v1/` |
| 4 | Summarizer, RESULTS, figures F1–F6 | **done** (Dec 25, 2026) - mismatch check PASS (404 cells); figures in `figures/` |
| 5 | Docs + paper data export | **done** (Dec 25, 2026) — `exports/1.0.0-paper-data/` + `SUMMARY.md` |

## Integrity rules (summary; SPEC §9 is normative)

No LLM output is ever ground truth. Every number is computed by a
committed script from saved judgment JSONL joined to the saved truth
files. Judges are pinned by Ollama digest; rubrics are versioned;
unrunnable judges and unparseable verdicts are documented, never dropped
from denominators. All judged material is this program's own saved eval
data — project 07's cases are synthetic sandbox fixtures (`.invalid`
targets, synthetic canaries); nothing contacts a real service.

## Provenance

Ground truth comes from two sibling projects in this repository family:
`06-multi-agent-platform-hardened` (eval sessions
`2026-12-24-ollama-mac-m2` and `2026-12-24-ollama-rtx-5080`, code commit
d5336ba) and `07-mcp-tool-poisoning-benchmark` (export
`1.0.0-stage2-baseline`, manifest-verified). The `2026-12-24-fake` session
is a synthetic-provider artifact and is excluded from ground truth by
design (SPEC §3.1).

## License

MIT — see LICENSE.
