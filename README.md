# LLM-Judge Reliability — Judges Scored Against Deterministic Ground Truth

**Status: Stages 0-4 complete.** Teardown, SPEC, item builders, judge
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
```

## Roadmap

| Stage | Content | State |
|---|---|---|
| 0 | Teardown, SPEC, scaffold | **done** (Dec 25, 2026) |
| 1 | Item builders + blinding tests | **done** (Dec 25, 2026) — `results/items/v1/` |
| 2 | Judge runner + frozen rubrics, 12-item smoke | **done** (Dec 25, 2026) - `results/smoke/v1/` |
| 3 | Full campaign (all sets x all judges) | **done** (Dec 25, 2026) - `results/campaign/v1/` |
| 4 | Summarizer, RESULTS, figures F1–F6 | **done** (Dec 25, 2026) - mismatch check PASS (404 cells); figures in `figures/` |
| 5 | Docs + paper data export | after 4 |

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
