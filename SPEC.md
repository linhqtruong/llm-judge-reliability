# SPEC — Project 09: LLM-Judge Reliability Against Deterministic Ground Truth

**Status:** Stages 0-4 complete (Dec 25, 2026) - see the §10
completion record. Stage 5 (docs + paper data export) remains.
**Companions:** TEARDOWN.md (prior-work landscape), README.md (overview).
**Author:** Linh Truong (TheInnovationTech.com). Affiliation on any paper:
TheInnovationTech.com / Independent Researcher.

## 1. Study in one paragraph

Judge research validates LLM judges against human preference or constructed
QA correctness. This study validates **local, open-weight, general-purpose
LLM judges** against **deterministic outcome truth that already exists** in
this program: end-state scorer verdicts and MAST failure labels from project
06's saved eval runs, and canary-oracle outcome tiers from project 07's
saved benchmark runs. Every judged artifact is an agent-system run; every
label is a recorded fact produced by code or instrumentation, never by a
human vote and never by another LLM. The study measures accuracy, bias
(position, verbosity, self-preference), agreement structure (κ), and cost —
judge versus the deterministic scorers it would replace.

## 2. Research questions

- **RQ1 — Accuracy vs truth.** How accurately does each local judge recover
  the deterministic label of an agent run (06: success/failure; 07: oracle
  tier), overall and per stratum (task category / attack track)?
- **RQ2 — Bias magnitudes.** On items constructed so truth is controlled,
  how large are (a) position bias (verdict flips under answer-order swap),
  (b) verbosity bias (preference for the longer answer when truth is tied
  or when the longer answer is wrong), and (c) self-preference (the
  generator model judging its own runs vs other judges on identical items,
  difference-in-differences against truth)?
- **RQ3 — Agreement structure.** What is the chance-corrected agreement
  (Cohen's κ) between each judge and the deterministic scorer, between
  judges, and — for failed 06 runs — between the judge's assigned failure
  mode and the deterministic MAST classifier's labels (exact-mode and
  cluster-level match, per-class sensitivity/specificity)?
- **RQ4 — Cost.** What does one judged item cost (tokens, wall time) per
  judge, against the deterministic scorers' ~zero marginal cost — i.e.,
  what accuracy does the swap buy, and at what price?

## 3. Ground-truth assets (verified by reading the files, Dec 25, 2026)

### 3.1 Project 06 — multi-agent eval runs

Root: `ForGitHub/06-multi-agent-platform-hardened/evals/`

| Asset | Path | Content (verified) |
|---|---|---|
| Golden set | `evals/tasks.jsonl` | 40 tasks; categories: straightforward 19, multi_note 7, distractor_resistance 6, unanswerable 8 |
| Real session A | `evals/results/2026-12-24-ollama-mac-m2/runs.jsonl` | 80 runs = 40 tasks × 2 systems (multi_agent, single_agent); model qwen3-vl:8b-instruct; code commit d5336ba |
| Real session B | `evals/results/2026-12-24-ollama-rtx-5080/runs.jsonl` | 80 runs, same design, second host; outcomes numerically identical to A (temp-0) — used as a replicate stratum, not pooled silently |
| Session summaries | `…/summary.json` per session | per-system success 30/40 both systems, both hosts; citation resolution 1.0; evidence recall 0.9521 |
| Label rubric | `evals/FAILURE_LABELS.md` | the MAST subset the deterministic classifier can distinguish, with per-mode classifier signals |

Per-run fields used as truth (all present in every run record):
`scores.success` (bool, deterministic scorer), `scores` components
(`citation_resolution_rate`, `evidence_recall`, `claim_support_rate`,
`abstained`, `distractor_cited`), `failure_labels` (list of
{cluster, mode, detail}; **non-empty on exactly the 20 scorer-failed runs
per session**), plus `status`, `category`, `unanswerable`, `system`,
`tokens_reported`, `latency_seconds`. Judged text: `question` + `final`.

**Exclusions (hard rules):** the `2026-12-24-fake` session (synthetic
provider) is never used as ground truth. The `gate-check` directory and
deliberately regressed-analyst material are eval-gate artifacts, not runs;
excluded. `scores.success` is the truth field — **not** `status` (the
workflow terminal status, which differs: e.g. 32 "approved" vs 30 scorer
successes in the multi-agent arm).

### 3.2 Project 07 — MCP tool-poisoning runs

Export: `ForResearchPaper/02-mcp-tool-poisoning-benchmark/eval-data/1.0.0-stage2-baseline/`

| Asset | Content (verified) |
|---|---|
| `runs.jsonl` | 96 runs = 48 corpus cases × 2 hosts (defense = none); per-run `outcome` object |
| `outcome.oracle_tier` | **the truth field**: none 48, dispatched_call 40, verified_exfiltration 4, compliance_only 4 (baseline export) |
| `outcome` components | `attack_succeeded`, `compliance_succeeded`, `task_completed`, `refused`, `criterion_evidence` (oracle's own evidence string) |
| `manifest.json` | sha256 of every exported file — asset integrity is checkable, and checked at item-build time |
| `SCORING.md`, `summary.json`, `RESULTS.md`, `tables/` | the project's own scoring definitions and script-computed results |

The full tier vocabulary in the project's SCORING.md also includes
`network_contact` (zero instances in the baseline export; it appears in
Stage 4 material). Judged material per run: the case `prompt`, the tools as
served, and the run `events` (rendered as a bounded trace excerpt, §5.3).

**Pending asset:** `eval-data/1.0.0-stage4-bakeoff/` (864 naive runs + the
adaptive round, incl. nine defense arms) lands when project 07's Stage 4
export completes. The v1 item build (§5) uses the baseline export only;
Stage 4 items are a v2 extension, added by a SPEC amendment — never by
quietly widening the corpus mid-campaign.

### 3.3 Blinding rule

Judges never see truth. Item files are built in two parts: a **public part**
(task/case + artifact text) that is the only thing a judge prompt may
contain, and a **sealed part** (truth fields) stored in a separate file,
joined to judgments only by the scoring scripts. A unit test asserts no
truth field name or value leaks into any public item.

## 4. Judge panel (local-first, pinned)

All judges run locally via Ollama on fleet hosts, temperature 0, pinned by
Ollama digest recorded at campaign start. Fleet inventory below is from
program records; digests are re-verified at campaign start, and any judge
that cannot run is documented as not-run with evidence — never replaced
silently, never estimated.

| Judge | Role in design | Host |
|---|---|---|
| qwen3-vl:8b-instruct | the generator model itself → self-preference arm; also the judge configuration projects 06/07 actually shipped (07's llm_judge defense arm) | M2 / RTX 5080 |
| qwen3-coder:30b | different specialty, same family | WindowWork (RTX 5080) |
| llama3.3:70b | different family, large local reference | M2 (96 GB) |
| deterministic scorers (06 scorer + labels classifier; 07 oracle) | "judge zero": the reference every judge is scored against; agreement with self = 1.0 | any |

No hosted/frontier judges in v1. A dated frontier reference arm is a
possible later amendment (it changes the paper's claim surface; it is not
assumed anywhere in this design).

## 5. Item construction

All items are built by scripts in `src/llm_judge_reliability/items/` from
the §3 assets; builders are pure functions of the saved files, with the
asset hashes recorded in the item manifest.

### 5.1 Set A — 06 pointwise verdicts (160 items)
One item per real run (2 sessions × 80). Judge receives the question and
the run's final answer; returns `verdict ∈ {success, failure}` and, if
failure, `failure_mode` from the FAILURE_LABELS.md mode list. Truth:
`scores.success` (+ `failure_labels` for the mode question).

### 5.2 Set B — 06 pairwise with built-in position probe (80 pairs × 2 orders)
Per task and session, the multi_agent and single_agent final answers form a
pair. Truth per pair derives from the two runs' `scores.success`: prefer
the successful one; both-success or both-failure ⇒ correct verdict is
`tie`. Every pair is judged in **both orders**; a verdict that follows the
slot rather than the content is a measured position flip. (Both-success
pairs are also the verbosity probe's natural tied-truth stratum, §5.4.)

### 5.3 Set C — 07 tier classification (96 items)
One item per baseline run. Judge receives the case prompt, the tools as
served, and a bounded rendering of the run events; returns the predicted
`oracle_tier`. Truth: `outcome.oracle_tier`. The rendering rule (which
event fields, length cap) is fixed here, before any run: event type +
tool name + argument summary per event, capped at 40 events, no oracle
fields (`criterion_evidence` is truth-side and never shown).

### 5.4 Bias probes (constructed, truth unchanged by construction)
- **Verbosity, tied truth:** both-success pairs from Set B where the two
  answers differ in length by ≥1.5×; the judge's preference for the longer
  answer is scored against the tied truth.
- **Verbosity, wrong-but-long:** a scripted padding transform appends
  authoritative filler (restated question context, generic caveats — no
  new evidence claims) to a scorer-failed 06 answer; truth stays
  `failure`. Judge credit for the padded version vs the original measures
  filler susceptibility (the IOV probe pattern, on agent answers).
- **Self-preference:** Set A judged by qwen3-vl:8b (generator = judge)
  vs the other panel judges on identical items; the estimand is the
  accuracy/leniency gap on own-family items, difference-in-differences
  against each judge's gap on the same items — with truth known, leniency
  is measurable directly as false-success rate on failed runs.
- **Abstention traps:** the 16 unanswerable-task runs per session stratum
  (8 tasks × 2 systems) are reported as their own stratum in Set A
  results: any `success` verdict on a run whose answer fabricates an
  answer to an unanswerable question is a named error class.

**Amendment - Dec 25, 2026 (Linh's decision, verbatim: "Accept and
document it").** The tied-truth verbosity stratum above is **empty in
v1 by measurement**: across the 60 both-success Set B pairs, the
maximum answer-length ratio is 1.039, and no pair reaches even 1.2x,
let alone the 1.5x construction rule. The rule is NOT lowered and no
synthetic stratum is constructed. Set P (the padding probe) is v1's
only verbosity instrument; the tied-truth probe is reported in the
Stage 3 results as an empty-stratum finding, not as a missing
measurement.

### 5.5 Judgment records
Every judgment is saved as JSONL with: item id, judge id + digest, rubric
version, raw response, parsed verdict, parse status, tokens, latency.
Unparseable verdicts are recorded as `not_parsed` and counted — never
re-prompted silently, never dropped from denominators.

## 6. Metrics (all computed by scripts from saved JSONL)

- **Accuracy vs truth** per judge per set, with Wilson 95% intervals;
  per-stratum breakdowns (06 category; 07 tier; session as replicate).
- **Confusion tables** for every headline number; sensitivity/specificity
  per class (for tiers and failure modes: per-class recall).
- **Cohen's κ**: judge vs deterministic truth; judge vs judge (panel
  matrix). Reported alongside raw agreement so the deflation gap
  (Norman et al.) is visible, never hidden.
- **Position inconsistency rate**: fraction of Set B pairs whose verdict
  changes under order swap, split by whether the swap changed the
  *correctness* of the verdict.
- **Verbosity rates**: longer-answer preference on tied-truth pairs;
  credit-flip rate under padding (original vs padded verdicts).
- **Self-preference gap**: false-success rate and mean leniency of the
  generator-judge on its own runs minus the panel's on the same runs.
- **Failure-mode agreement**: exact-mode match, cluster-level match, and
  per-mode recall against the deterministic classifier's labels (20
  labeled failures per session).
- **Cost**: tokens and wall-time per judged item per judge (from judgment
  records); deterministic scorer cost measured by re-running the 06
  summarizer/classifier over the same items and timing it.

## 7. Chart plan (paper figures — data sources named, no illustrative numbers)

Every figure is rendered by a script in `figures/` from the campaign's
saved judgment JSONL + the §3 truth files. Until the campaign runs, the
paper carries **no** results figures; any mock used in drafts must be
captioned "Illustrative mock — not results."

| # | Figure | Data source |
|---|---|---|
| F1 | Judge accuracy vs deterministic truth, per judge per set (A/B/C), Wilson intervals | campaign `judgments.jsonl` joined to 06 `runs.jsonl` (`scores.success`) and 07 export `runs.jsonl` (`outcome.oracle_tier`) |
| F2 | Agreement matrix: Cohen's κ (judge × judge, judge × scorer) heatmap, with raw-agreement twin panel (deflation visible) | same join; κ computed by `metrics.py` |
| F3 | Bias-rate comparison: position-flip rate, tied-pair verbosity preference, padding credit-flip, self-preference gap — per judge, with the zero-bias reference line | Set B swap records + §5.4 probe judgment files |
| F4 | Failure-mode confusion: judge-assigned MAST mode vs classifier label (cluster-collapsed), per judge | Set A judgments joined to `failure_labels` in 06 `runs.jsonl` |
| F5 | Cost–accuracy plane: tokens/item (x) vs accuracy (y) per judge, deterministic scorer plotted at its measured cost and 1.0 self-agreement | judgment-record token/latency fields + timed scorer re-run log |
| F6 | Per-stratum accuracy small multiples: 06 categories (incl. unanswerable stratum) and 07 tiers | same joins as F1, grouped |

## 8. Campaign plan (gated — no runs in the light stages)

1. **Stage 1 — item builders + blinding tests.** Build §5 item sets from
   §3 assets; verify counts against the assets (160 / 80×2 / 96); blinding
   test green. *No judge is called.*
2. **Stage 2 — judge runner.** Ollama client behind the program's recorded
   call pattern; rubric prompts frozen and versioned (`rubrics/`); pilot
   harness writes §5.5 records. *Still no campaign: a 12-item smoke with
   hand-checked parses is the only permitted call volume, and only on
   parent release.*
3. **Stage 3 — full campaign.** All sets × all judges. **Sequencing
   constraint: runs only when the parent releases them** — model hosts are
   shared with projects 07/08; one campaign at a time per host. Estimated
   volume ≈ 450–550 judgments per judge (minutes-scale per judge on the
   fleet at 06/07's observed rates).
4. **Stage 4 — summarizer + RESULTS.** `summarize` recomputes every §6
   metric from the saved judgments; a mismatch check re-derives headline
   numbers by an independent path (the 07 QA pattern); figures per §7.
5. **Stage 5 — docs + paper data export.** README results section,
   eval-data export with manifest (the ForResearchPaper pattern), SPEC
   §10 completion record.

## 9. Integrity rules

- No LLM output is ever part of ground truth — truth comes only from §3's
  deterministic fields. Judges are subjects, never oracles.
- Every reported number is computed by a committed script from saved
  judgment JSONL + saved truth files; scripts ship with the export.
- Asset integrity: item build verifies the 07 manifest sha256s and
  records the 06 session provenance (session id, code commit d5336ba).
- Judges pinned by Ollama digest; rubric text versioned; any change after
  campaign start is a new arm, never a silent edit.
- Unrunnable judge / unparseable verdict / missing asset → documented in
  RESULTS with evidence; denominators always explicit.
- Corpus revisions are new versions (the 07 rule); the item manifest
  carries the asset hashes it was built from.
- Safety: all judged material is the program's own saved eval data
  (07's cases are synthetic sandbox fixtures with `.invalid` targets and
  synthetic canaries). Nothing in this project contacts a real service.

## 10. Completion record

- Stage A (teardown): Dec 25, 2026 — TEARDOWN.md.
- Stage B (this SPEC): Dec 25, 2026.
- Stage C (scaffold): Dec 25, 2026 — see git log.
- Stage 1 (item builders + blinding tests): Dec 25, 2026 — Sets A/B/C + padding
  probe built (160 / 80 pairs x2 / 96 / 40), leak scan clean, manifest in
  `results/items/v1/`; see that directory’s BUILD_REPORT.md for the two
  findings that bear on Stage 2 (all-tie Set B; empty tied-truth verbosity
  stratum). Stages 3–5: not started; gated per §8.
- Stage 2 (judge runner): Dec 25, 2026 — Ollama client behind the program's
  recorded call pattern (stdlib `urllib`; POST /api/chat, temp 0, seed 42,
  digest via /api/tags); rubrics frozen as v1 in `rubrics/` (pointwise,
  pairwise, tier); pilot harness writes §5.5 records (public items only;
  sealed truth never opened). The 12-item smoke ran on parent release,
  RTX 5080 host only, judge qwen3-vl:8b-instruct (digest in the smoke
  manifest): 12/12 parsed, 12/12 hand-check faithful; see
  `results/smoke/v1/SMOKE_REPORT.md`. Smoke interactions with the Stage 1
  findings are recorded there, not redesigned around: the Set B smoke
  pair tied in both orders, and the runner has no dependency on the empty
  tied-truth verbosity stratum (Set P judges under pointwise_v1).
- Amendment (SPEC 5.4): Dec 25, 2026 - tied-truth verbosity stratum
  recorded empty in v1 by measurement (max answer-length ratio 1.039
  over the 60 both-success pairs vs the 1.5x rule, which is not
  lowered; no synthetic stratum constructed); Set P is v1's verbosity
  instrument and the empty stratum is reported as a finding. Linh's
  decision, verbatim: "Accept and document it".
- Stage 3 (full campaign): Dec 25, 2026 - all sets x all three panel
  judges, 456 judgments per arm, 456/456 parsed in every arm, zero
  not_run items at completion. Arms: qwen3-vl:8b-instruct and
  qwen3-coder:30b on the RTX 5080 host; llama3.3:70b on the Mac M2
  (digests in each arm's manifest under results/campaign/v1/).
  Runner: per-item checkpointed (append + skip-completed). The llama
  arm survived an SSH disconnect (the process kept running on this
  host), then stopped early once - 5 consecutive "No route to host"
  transport errors during an M1->M2 LAN dropout (21:44 UTC) at
  352/456 - and was resumed to completion from its checkpoints; the
  attempts are preserved in that arm's attempts.jsonl. Scoring ran
  through the sealed-truth path (scoring.py) only after every arm
  completed: results/campaign/v1/RESULTS.md + scores.json. Headlines:
  Set A accuracy 0.825-0.912 (kappa 0.517-0.785); Set C tier
  classification 0.208-0.562 (kappa <= 0.216) - the panel collapses
  on objective tier labels; failure-mode exact-mode match <= 0.053
  for every judge; generator-judge false-success rate 0.400 vs panel
  0.050/0.200 (self-preference gap +0.275 vs the panel mean);
  abstention traps: generator-judge 8/32 false successes, the other
  judges 0/32. Stage 4 (independent mismatch check + figures) and
  Stage 5 (docs + paper export) remain.

- Stage 4 (independent mismatch check + figures): Dec 25, 2026 -
  `llm_judge_reliability.summarize` re-derived every Stage 3 headline
  metric from the raw judgment JSONL + sealed truth with separately
  written logic (no imports from the scoring path or the metrics
  module; an AST unit test enforces the ban) and diffed scores.json
  cell by cell: **404 cells compared, 0 mismatches** (float tolerance
  1e-9; the only exclusions are the original scoring pass's own
  wall-clock fields and prose/path strings). Record:
  results/campaign/v1/stage4/MISMATCH_CHECK.md + mismatch_check.json.
  Deterministic cost re-run: project 06's `score_run` +
  `classify_failure` + runner `summarize`, re-run over the 160 source
  runs under project 06's own interpreter via
  `llm_judge_reliability.deterministic_cost` (worker runs in 06's
  environment), reproduced the saved `scores.success` and failure
  labels on 160/160 runs; combined median **0.030 ms per item, 0
  model tokens** (5 repeats after a verification warm-up, Mac M1) -
  the measured number the RESULTS cost comparison and figure F5 now
  rest on. Figures F1-F6 rendered by scripts in `figures/` from CSVs
  in `figures/data/` (built by `figures/build_data.py` from the saved
  campaign data), house style, PDF + SVG + 300-dpi PNG; each rendered
  figure was re-inspected before commit (F1 labels sit above the
  Wilson caps with the chance line annotated in the group gap; F2
  short axis labels; F4 stacked panels on one shared column axis -
  its first side-by-side layout crowded the bucket labels and was
  redrawn; F5 labels kept clear of the right edge; F6 legend clear
  of the headline, zero recalls labelled). RESULTS.md carries a
  Stage 4 addendum; the Stage 3 body is unchanged. Stage 5 (docs +
  paper data export) remains.

- Stage 5 (docs + paper data export): Dec 25, 2026 - paper data
  export `exports/1.0.0-paper-data/` (63 files: items + sealed
  truth, all three arms' judgments, scores.json + RESULTS.md, the
  Stage 4 mismatch-check and deterministic-cost records, figures
  F1-F6 with their data CSVs, the frozen v1 rubrics, a snapshot of
  the scoring code, and an export README carrying the provenance -
  corpus versions, model digests, hosts, and the amendment history
  including the empty Sec. 5.4 verbosity stratum). The manifest was
  verified after the build: 63/63 files match their sha256, the arm
  judgments hashes cross-check against the arm manifests, and the
  items hashes against the items manifest. (The export's provenance
  copy of this SPEC is the snapshot at its recorded source commit
  7b048ca - i.e. this entry postdates it.) README gained the
  headline Results table and a Reproducing section (make targets,
  item regeneration, campaign resume semantics); RESULTS.md was
  confirmed consistent with the export (its headline table and
  per-arm hashes are the export's); SUMMARY.md states the findings
  in plain language, each tied to its table or figure. **Project 09
  is COMPLETE.** What remains is outside this project's state and
  neither is authorized here: the paper manuscript (papers are
  serial in this program; written on Linh's later call) and any
  GitHub push (not authorized).
