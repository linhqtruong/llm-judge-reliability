# Project 09 — LLM-Judge Reliability: Teardown & Prior-Work Landscape

**Project:** 09-llm-judge-reliability (GitHub portfolio + research-paper program, Linh Truong)
**Stage:** A — teardown / prior-work research (light stages only; no runs performed)
**Date:** Dec 25, 2026
**Method:** web research against primary sources wherever possible. Every load-bearing
citation below was checked against its arXiv abstract page or full text during this
pass; claims that rest only on secondary summaries are flagged **[secondary]** and
claims I could not confirm are flagged **[unverified]**. No scores, citations, or
arXiv IDs are asserted from memory alone.

---

## 1. The question this project turns on

LLM-as-judge is the default evaluation method of the field: a model grades another
model's output, and the grade is trusted because it *agrees with humans*. But
agreement with human preference is not accuracy. Human preference on open-ended
chat has no deterministic label to be right about, and the canonical validation
result — strong judges match human preferences at roughly the rate humans match
each other — measures concordance with a noisy target, not correctness.

This project asks the sharper question that the program's earlier work makes
answerable: **when deterministic ground truth about a run already exists — an
end-state checker that verified what the agent actually did, or a canary oracle
that recorded what actually left the sandbox — how accurate is a local LLM judge
asked to grade that same run, how biased is it, and what does it cost per item
compared with the deterministic scorer it would replace?**

The ground truth here is unusual and is the project's whole reason to exist:

- **Project 06** (multi-agent platform) saved 160 real eval runs (2 hosts × 40
  tasks × 2 systems) in which every run carries deterministic scorer output
  (`scores.success` and the scorer's component metrics) and, for every failed
  run, failure labels from a deterministic classifier implementing the MAST
  taxonomy. The judged artifact is an agent pipeline's final answer, not a
  chat response.
- **Project 07** (MCP tool-poisoning benchmark) saved runs whose outcomes were
  assigned by a canary oracle: `outcome.oracle_tier` ∈ {none, dispatched_call,
  compliance_only, verified_exfiltration, …} — what the poisoned tool call
  *actually did*, recorded by instrumentation, not inferred from text.

No published judge study I found in this pass scores judges against this kind
of truth, on this kind of artifact, with this class of judge (Section 7).

## 2. The founding result — and the validation habit it created

**Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena"
(arXiv:2306.05685, NeurIPS 2023).** The paper that made LLM judging standard.
Its abstract states the result the field still quotes: strong LLM judges such
as GPT-4 "can match both controlled and crowdsourced human preferences well,
achieving over 80% agreement, the same level of agreement between humans."
The same paper named the failure modes every later study audits: position
bias, verbosity bias, self-enhancement bias, and limited reasoning ability.

Two things follow from how this result is framed:

1. **The validation target is human preference.** MT-Bench's labels are expert
   votes; Chatbot Arena's are crowdsourced votes. A judge is "good" if it
   reproduces the vote distribution. On tasks where a correct answer exists
   independently of anyone's vote, this validation says nothing — a gap
   JudgeBench later demonstrated empirically (Section 5).
2. **The agreement ceiling is human disagreement.** If humans agree with each
   other ~80% of the time on a rubric, a judge at ~80% agreement is "at
   ceiling" — but the residual 20% is not random: it concentrates exactly on
   the ambiguous, near-boundary items where an eval gate most needs to be
   right. Practitioner guidance on judge calibration makes the same point:
   measure human–human agreement first, because it is the ceiling any judge
   can meaningfully reach on that rubric **[practitioner sources, Section 6]**.

Zheng et al.'s own controlled position test — 80 same-quality answer pairs
judged twice with positions swapped — already showed how far early judges were
from position-invariant: reported consistency was 23.8% for Claude-v1, 46.2%
for GPT-3.5, and 65.0% for GPT-4 **[secondary: figures as reproduced in the
AI Engineering Handbook's judge-failure-modes chapter; consistent with the
paper's qualitative claims but not re-read from the paper's tables in this
pass]**.

## 3. The bias canon: position, verbosity, self-preference

### 3.1 Position bias

**Wang et al., "Large Language Models are not Fair Evaluators"
(arXiv:2305.17926, ACL 2024).** The reductio: simply reordering two candidate
responses flips rankings. Per the abstract, manipulating order let Vicuna-13B
"beat ChatGPT on 66 over 80 tested queries with ChatGPT as an evaluator." The
paper proposes calibration strategies (multiple-evidence, balanced-position,
human-in-the-loop) that mitigate but do not remove the effect. Ground truth in
that study: the authors' own manual win/tie/lose annotations of 80 Vicuna
Benchmark questions — human judgment again, at small n.

**The 2026 correction.** Position bias is not a fixed constant of nature; it
has shrunk in frontier judges. Norman et al. (Section 5.3) measured position
bias spanning 0.002 (Gemini 2.5 Pro) to 0.192 (Qwen 3 8B) across 21 hosted
judges — nearly two orders of magnitude, with the worst offender a small
open-weight model of exactly the class this project studies. A separate
systematic study of five 2024–2025 frontier judges on 400 MT-Bench instances
reported position-bias scores ≤0.04 for all five **[secondary: as summarized in
the AI Engineering Handbook chapter; the underlying study was not identified
and read in this pass — unverified as to source]**. The honest summary:
position bias is *solved-ish at the frontier, alive in small local judges* —
which is precisely the population nobody has profiled against outcome truth.

### 3.2 Verbosity bias

Zheng et al. flagged it; two lines of work quantified it:

- **Saito et al.** ran a controlled study on 100 varied-length answers,
  reporting verbosity-bias scores of 0.328 (GPT-4) and 0.428 (GPT-3.5) on a
  −1…+1 scale, with GPT-4 disagreeing with humans disproportionately when
  humans preferred the shorter answer **[secondary: as reproduced in the AI
  Engineering Handbook chapter; primary text not re-read in this pass]**.
- **Dubois et al., "Length-Controlled AlpacaEval" (arXiv:2404.04475, COLM
  2024).** Treated length as a mediator and regressed it out with a GLM:
  length control raised the metric's Spearman correlation with Chatbot Arena
  from 0.94 to 0.98 and made the leaderboard robust to verbosity gaming. The
  canonical demonstration of the raw effect: the baseline model, prompted to
  be maximally verbose, moved its own AlpacaEval win rate from 22.9% to 64.3%
  **[as reported in the paper's results, via secondary summaries]**.

**The 2026 correction, again.** Norman et al. found verbosity bias "much
reduced": all 21 hosted judges registered <0.011 under their pairwise rubric,
"in sharp contrast to the 20–40% variance reported in 2023 literature." But
the IOV ground-truth benchmark (Section 5.2) found the opposite on its
matched-quality tie pairs: the same class of frontier judges preferred the
longer of two fully-correct answers 72–100% of the time. The reconciliation
matters for probe design: **verbosity bias hides when quality differs and
surfaces when quality is tied** — a probe built only from natural pairs with
real quality gaps will under-measure it. Probes need tied-truth pairs by
construction.

### 3.3 Self-preference / self-enhancement

Zheng et al. observed GPT-4 awarding its own outputs a ~10% higher win rate
than human judges did, and Claude-v1 ~25% higher **[secondary: handbook
summary of the paper's analysis]**.

**Panickssery, Bowman & Feng, "LLM Evaluators Recognize and Favor Their Own
Generations" (arXiv:2404.13076, NeurIPS 2024)** supplied the mechanism.
Findings, from the paper: LLMs recognize their own outputs out of the box
(GPT-4 distinguished itself from two other LLMs and humans at 73.5%
accuracy); fine-tuning pushes self-recognition above 90%; and the *strength
of self-preference bias is linearly correlated with self-recognition
capability*, with controlled experiments arguing the link is causal rather
than a quality confound. The study's domain was summarization (XSUM,
CNN/DailyMail) with human judgments as the equal-quality reference.

The unmeasured version of this question is the one project 09 can ask with
unusual cleanliness: in projects 06 and 07, **every run in the corpus was
generated by one model (qwen3-vl:8b-instruct)**. Judging those runs with the
same model is a self-preference test in which "equal quality" is not a human
opinion but a recorded fact (the deterministic label), and the comparison
judges (other local models grading the identical items) provide the control
arm. A difference-in-differences against known truth — the design the IOV
benchmark used on QA items — has not, in this pass's reading, been run on
agent traces.

## 4. Bias taxonomies and reliability frameworks

**Ye et al., "Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge"
(arXiv:2410.02736).** The CALM framework (Comprehensive Assessment of Language
Model Judge Biases) defines **12 bias types** — position, verbosity,
compassion-fade (model-name reveal), bandwagon, distraction, fallacy
oversight, authority, and others — and quantifies each by automated,
principle-guided perturbation of the judged material, reporting Robustness
Rate (verdict stability under perturbation) and Consistency Rate. Six judges
were evaluated, all hosted frontier-class models of their era (ChatGPT,
GPT-4-Turbo, GPT-4o, Claude-3.5, GLM-4, Qwen2-72B-Instruct). CALM is the
closest existing template for this project's probe battery; its limitation
for our purposes is the same as the rest of the field's: perturbations are
injected into QA/chat items and scored for *stability*, not checked against
an external record of what actually happened.

**Gu et al., "A Survey on LLM-as-a-Judge" (arXiv:2411.15594).** The field's
reference survey (v6, Oct 2025): formalizes the judge task, catalogs
reliability strategies (consistency improvement, bias mitigation), and —
tellingly — frames the core question as "how can reliable LLM-as-a-Judge
systems be built?", with reliability evaluated predominantly against human
judgment. The survey's framing is useful positioning for project 09: the
literature's reliability conversation is about *agreement and stability*;
validity against deterministic outcome truth is largely outside it (a point
Norman et al. make their title).

## 5. Judge benchmarks — and what each one uses as "truth"

| Benchmark | Judged artifact | Ground truth | Notes |
|---|---|---|---|
| MT-Bench (Zheng 2023) | chat answers | expert human votes | the founding benchmark |
| Chatbot Arena | chat answers | crowdsourced human votes | preference, by construction |
| AlpacaEval / LC (Dubois 2024) | chat answers | GPT-4 judge labels, validated vs Arena | a judge validating judges |
| RewardBench | response pairs | human preference labels | the standard for reward models |
| JudgeBench (Tan 2024) | response pairs w/ subtle errors | **objective correctness** (verified answers) | ICLR 2025; §5.1 |
| IOV ground-truth bench (Kim 2026) | QA answers, tie pairs | **known-correct answers by construction** | small, non-peer-reviewed; §5.2 |
| Norman et al. 2026 | MT-Bench + JudgeBench + RewardBench | human labels + JudgeBench correctness | 21 hosted judges; §5.3 |

### 5.1 JudgeBench — the field's own warning

**Tan et al., "JudgeBench: A Benchmark for Evaluating LLM-Based Judges"
(arXiv:2410.12784, ICLR 2025).** JudgeBench converts datasets with verifiable
answers (MMLU-Pro, LiveBench, LiveCodeBench) into 350 response pairs
(knowledge 154, reasoning 98, math 56, coding 42 **[category counts as
reproduced from the paper's table by secondary summaries]**), each pairing an
objectively correct response with an objectively incorrect one containing
subtle errors. The abstract's verdict: the benchmark "poses a significantly
greater challenge than previous benchmarks, with many strong models (e.g.,
GPT-4o) performing just slightly better than random guessing." Secondary
summaries of the paper's table put GPT-4o at 50.86% overall and the best
non-reasoning judge (Claude 3.5 Sonnet) at 64.29% **[secondary]**.

JudgeBench is the strongest published evidence that *agreement-with-humans
benchmarks overstate judge competence*: judges that score 80–90% on
preference benchmarks fall to near-chance when the label is correctness.
It is also the clearest statement of the remaining gap: its truth is
**answer correctness on QA-style tasks**. Nobody has run the equivalent
experiment where the truth is **what an agent system actually did** (end
state verified, canary observed) and the judged artifact is the agent's run.

### 5.2 The IOV ground-truth benchmark — closest small-scale analogue

**Kim (IOV Labs), "When the Judge Is Wrong: An LLM-as-Judge Reliability
Benchmark Scored Against Ground Truth" (lab release, snapshot 2026-05-30,
MIT-licensed; not peer-reviewed) [primary source read: the lab's paper PDF].**
Five frontier API judges (GPT-4o, GPT-4o-mini, GPT-4.1, Claude Sonnet 4.6,
Claude Haiku 4.5) on 39 objective items with known-correct and plausibly-wrong
answers, 29 matched-quality pairs differing only in length, and 12
self-preference questions. Findings: on objective items the judges were
near-perfect (97–100% truth-accuracy), showed no position bias, resisted
authoritative-filler padding, and were well calibrated; on the tied pairs
they preferred the longer answer 72–100% of the time; and the self-preference
probe showed verbosity *masking* self-preference — the own-family gap was
+13 points with free-form answers and +26 points once length was equalized.

This is the design pattern project 09 adopts (score against truth; isolate
each bias as a deviation from a perfect oracle; difference-in-differences for
self-preference) — at 39+29+12 items, on QA content, with hosted judges.
Project 09's corpus is an order of magnitude larger, its truth is
instrumentation rather than item construction, and its judges are local.
The IOV result also sharpens a hypothesis worth testing: if frontier judges
are near-perfect against truth on *objective QA*, is the JudgeBench collapse
about task difficulty, or about judges grading *sophisticated wrongness*?
Agent traces are sophisticated wrongness in its natural habitat (a fluent,
confident, wrong final answer; a poisoned tool call that looks routine).

### 5.3 "Reliability without Validity" — the 2026 large-scale audit

**Norman, Rivera & Hughes, "Reliability without Validity: A Systematic,
Large-Scale Evaluation of LLM-as-a-Judge Models Across Agreement,
Consistency, and Bias."** Citation status, stated plainly: originally posted
as arXiv:2606.19544; **the arXiv version was withdrawn and a corrected
version published on Zenodo (Nov 5, 2026)**. This teardown cites the
corrected Zenodo version; anyone reusing these numbers should do the same.

Scope: 21 judges from nine providers, ~541,000 judgments over 118 runs,
across MT-Bench, JudgeBench, and RewardBench, under agreement, consistency,
and bias-audit protocols. Findings (from the corrected text):

1. **Kappa deflation is universal.** Exact-match agreement overstates
   chance-corrected agreement (Cohen's κ) by 33.8–41.3 points on MT-Bench
   across all 21 judges (cohort mean 38.6); deflation shrinks as label
   structure changes (23.7 points on JudgeBench, ~10 on RewardBench) —
   i.e., the inflation is a property of the metric and the label balance,
   not of any particular model.
2. **Judge rankings do not transfer.** Rankings shift by up to 14 positions
   across the three benchmarks; a judge validated on one benchmark is not
   validated on another.
3. **The consistency–bias paradox.** High test–retest reliability (>0.95)
   coexists with severe position bias (>0.10) in two production-deployed
   judges: a judge can be perfectly reproducible and systematically wrong
   in a direction.
4. **Verbosity bias is much reduced** in this hosted cohort (<0.011 for all
   21) — with the IOV tie-pair result (§5.2) as the standing counterweight
   on probe design.
5. **Position bias persists at the small end**: 0.002 (Gemini 2.5 Pro) to
   0.192 (Qwen 3 8B).

The paper proposes a Minimum Viable Validation Protocol (chance-corrected
metrics, replicated runs, position-swap audits, multi-benchmark testing,
consistency-vs-bias checks) — a protocol this project's SPEC adopts in
spirit. Its limits for our purposes: all judges are hosted API models; all
truth is benchmark labels (human preference or QA correctness); no agent
traces; no cost accounting against deterministic scorers.

## 6. Agreement statistics — the measurement practice

The practitioner and methods literature is consistent on how judge agreement
should be reported, and project 09's SPEC follows it:

- **Raw percent agreement is not a reliability measure.** It is inflated by
  class imbalance: a judge that passes everything agrees 95% with humans on
  a set that is 95% pass, while discriminating nothing. Cohen's κ corrects
  for chance agreement given both raters' marginals (κ = (pₒ − pₑ)/(1 − pₑ)).
- **Report κ with the full confusion table**, plus sensitivity and
  specificity separately: a lenient judge (high sensitivity, low
  specificity) and a harsh judge (the reverse) can share a κ while failing
  an eval gate in opposite directions. Leniency is reported as a common
  judge failure mode in evaluator comparisons attributed to Thakur et al.
  **[secondary: practitioner summaries; primary not re-read in this pass]**.
- **Interpretation bands are conventions, not thresholds.** The Landis &
  Koch labels (0.21–0.40 fair, 0.41–0.60 moderate, 0.61–0.80 substantial,
  >0.81 almost perfect) were offered as arbitrary by their authors; the
  meaningful comparator is the agreement of the *reference rater class* on
  the same items. In this project the reference is not a human but the
  deterministic scorer — whose agreement with itself is 1.0 by construction,
  which is exactly the standard a replacement judge should be held to.
- **The κ paradox cuts both ways.** With skewed marginals, κ can be low
  despite high raw agreement; with the balanced-by-design item sets in this
  project (success/failure strata are near-balanced in both corpora), the
  paradox is minimized — one more reason to report the 2×2 table, per-class
  rates, and κ together, per category, never only in aggregate. Aggregate
  κ can look healthy while individual criteria range from near-chance to
  near-perfect **[practitioner guidance, consistent with Norman et al.'s
  per-benchmark deflation differences]**.

## 7. Open judge models — the specialized-judge landscape

A whole model class exists because prompted general models judge poorly:
**fine-tuned open-weight evaluators**, validated — like everything else in
this field — against human preference or benchmark labels.

| Family | Form | Validated against | Status in this pass |
|---|---|---|---|
| Prometheus / Prometheus 2 (Kim et al.) | 7B & 8x7B generative judges (Mistral/Mixtral bases), direct assessment + pairwise | human + GPT-4 judgments on 8 benchmarks; highest correlation among open evaluators per the paper | **primary-verified**: arXiv:2405.01535 (EMNLP 2024) |
| CompassJudger-1 / -2 (OpenCompass) | generative judges, 7B–32B | RewardBench, JudgeBench, RMBench, PPE in later comparison tables | existence + family verified via comparison tables **[secondary]** |
| Skywork-Reward / Skywork-Critic | discriminative reward models (to 27B) + generative critics (8B/70B) | RewardBench and successors; JudgeBench averages in the 60s in reproduced tables | **[secondary]** |
| ArmoRM (RLHFlow) | 8B multi-objective reward model | RewardBench ~90 class scores in reproduced tables | **[secondary]** |
| JudgeLM, Self-Taught Evaluators, JudgeLRM, DeepSeek-GRM, M-Prometheus | generative judges, various | their own papers' human-preference benchmarks | named from comparison tables; **not individually verified in this pass** |

Two observations matter for the design:

1. **Specialized judges still collapse on correctness truth.** In the
   comparison tables reproduced across the JudgePanel and AAM papers,
   open specialized judges score far lower on JudgeBench (correctness)
   than on RewardBench (preference) — e.g. Prometheus 2 (7B) at 34.9
   JudgeBench average vs 72.0 RewardBench average in one reproduced table
   **[secondary: AAM paper's Table, arXiv:2505.23923 rendering]**. Training
   to imitate human preference does not transfer to detecting
   sophisticated wrongness — the same lesson as JudgeBench itself.
2. **The deployed judge is usually not a specialized judge.** In practice —
   and in this program's own projects 06/07, where an LLM-judge defense arm
   was one of nine tested — the judge wired into a pipeline is a *general
   local model with a rubric prompt* (here, qwen3-vl:8b). The reliability
   literature profiles frontier APIs and specialized judges; the
   general-local-model-as-judge, the configuration people actually ship,
   has no accuracy-vs-outcome-truth profile. That is the panel project 09
   runs.

## 8. What is genuinely unmeasured (the gap this project occupies)

Each item below is a negative claim about the literature as read in this
pass; each is stated at the strength the sources support.

1. **Judges vs deterministic OUTCOME truth on agent runs.** Judge
   validation targets human preference (MT-Bench, AlpacaEval, RewardBench),
   constructed QA correctness (JudgeBench, IOV), or benchmark labels
   generally (Norman et al.). No study found scores a judge against
   end-state checkers or canary oracles over *agent system runs* — where
   the truth is a recorded fact about the world (the file contains 1240.00,
   not 1420.00; the canary token left the sandbox), and the judged artifact
   is a trace with a fluent, confident, sometimes wrong surface.
2. **Small local general models as judges, profiled against truth.** The
   large audits use hosted models; the one small open-weight data point
   (Qwen 3 8B's 0.192 position bias, Norman et al.) is hosted, on chat
   benchmarks. Qwen-VL/Coder-class models served by Ollama — the eval-gate
   judges of local-first pipelines — are unmeasured against any outcome
   truth.
3. **Failure-attribution judging.** Judge studies are binary preference or
   scalar scoring. Whether a judge can assign the *right failure mode*
   (multi-class agreement with a deterministic MAST classifier's labels,
   per-class sensitivity) is unmeasured — and it is the judgment an
   operator actually needs from an eval pipeline.
4. **Self-preference with recorded truth.** Panickssery et al. established
   the self-recognition mechanism against human equal-quality judgments on
   summarization; the IOV probe measured it on QA items. The agent-trace
   version — judge and generator the *same* model, truth recorded by
   instrumentation, other-model judges as the control — is unrun.
5. **Cost of judging vs the scorer replaced.** No study found reports
   cost-per-judged-item (tokens, latency, dollars) of LLM judges *against
   the deterministic scorers they would replace* — scorers whose marginal
   cost is ~zero and whose agreement with themselves is 1.0. The practical
   question "what accuracy do I buy, at what price, by swapping the checker
   for a judge?" has no published answer.
6. **Judge behavior on truth-labeled abstention traps.** Project 06's
   unanswerable category — where both systems scored 0/8 because the
   correct behavior was to abstain and any credited answer is fabricated —
   is a natural judge trap with recorded truth. Judge acceptance rates for
   fluent fabrications on known-unanswerable items are unmeasured.

## 9. Risks and design constraints carried into the SPEC

- **Corpus size.** 160 real 06 runs + 96 baseline 07 runs (Stage 4 export
  pending) is small next to the field's 541k judgments. The design
  compensates with paired structure (every item judged by every judge;
  every pair in both orders), per-category strata, and Wilson intervals on
  every proportion — claims sized to the n, never beyond it.
- **Judge==generator overlap is both probe and confound.** All corpus runs
  were generated by qwen3-vl:8b-instruct. That makes the self-preference
  arm exact — and means "judge accuracy" for other judges is accuracy *on
  Qwen-generated artifacts*. The SPEC states this scope limit rather than
  generalizing past it.
- **Prompt sensitivity.** Judge verdicts move with rubric wording; the
  campaign freezes one rubric per task type, versioned in the repo, and
  treats prompt variants as separate arms if ever run — never silently
  pooled.
- **Trace length.** 07 traces are long; what the judge sees (full trace vs
  structured excerpt) is a design decision with accuracy consequences,
  fixed in the SPEC before any run, not tuned after seeing results.
- **Recency of the landscape.** The two most on-point sources (Norman et
  al.; IOV) are from 2026, one of them a withdrawn-then-corrected preprint
  and the other a non-peer-reviewed lab release. The teardown treats both
  as *current best evidence, appropriately discounted* — and the paper
  will need a fresh landscape check before submission.

## 10. Sources

**Primary-verified in this pass** (arXiv abstract/full text or publisher
page read directly):

1. Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and
   Chatbot Arena.* arXiv:2306.05685. NeurIPS 2023.
2. Wang, P. et al. (2023). *Large Language Models are not Fair
   Evaluators.* arXiv:2305.17926. ACL 2024.
3. Dubois, Y. et al. (2024). *Length-Controlled AlpacaEval: A Simple Way
   to Debias Automatic Evaluators.* arXiv:2404.04475. COLM 2024.
4. Panickssery, A., Bowman, S. R., & Feng, S. (2024). *LLM Evaluators
   Recognize and Favor Their Own Generations.* arXiv:2404.13076.
   NeurIPS 2024.
5. Ye, J. et al. (2024). *Justice or Prejudice? Quantifying Biases in
   LLM-as-a-Judge* (CALM). arXiv:2410.02736.
6. Tan, S. et al. (2024). *JudgeBench: A Benchmark for Evaluating
   LLM-Based Judges.* arXiv:2410.12784. ICLR 2025.
7. Kim, S. et al. (2024). *Prometheus 2: An Open Source Language Model
   Specialized in Evaluating Other Language Models.* arXiv:2405.01535.
   EMNLP 2024.
8. Gu, J. et al. (2024). *A Survey on LLM-as-a-Judge.* arXiv:2411.15594
   (v6, Oct 2025).
9. Norman, J. D., Rivera, M. U., & Hughes, D. A. (2026). *Reliability
   without Validity: A Systematic, Large-Scale Evaluation of
   LLM-as-a-Judge Models Across Agreement, Consistency, and Bias.*
   Corrected version, Zenodo (Nov 5, 2026); originally arXiv:2606.19544
   (**withdrawn** — cite the Zenodo version).
10. Kim, H. (IOV Labs) (2026). *When the Judge Is Wrong: An LLM-as-Judge
    Reliability Benchmark Scored Against Ground Truth.* Lab release,
    snapshot 2026-05-30, MIT. labs.iovstudio.kr. **Not peer-reviewed.**

**Secondary / practitioner sources** (used for orientation and for figures
flagged [secondary] in the text; not load-bearing for the study design):

11. AI Engineering Handbook, "Judge failure modes" chapter
    (ai-eng.handbook.academy) — reproduces Zheng et al.'s controlled
    position-test table and Saito et al.'s verbosity scores.
12. Kojen (kojen.ai), "Can you trust your LLM judge?" and Tandem Machines,
    "Calibrating an LLM judge" — practitioner guidance on κ, sensitivity /
    specificity, and human–human ceilings.
13. JudgePanel (arXiv:2608.29168) and Act-Adaptive Margin
    (arXiv:2505.23923) comparison tables — open-judge family landscape and
    reproduced JudgeBench/RewardBench scores. **[IDs as rendered by the
    search index; the JudgePanel ID in particular should be re-verified
    before any citation in the paper.]**
14. Cemri, M. et al. (2025). *Why Do Multi-Agent LLM Systems Fail?*
    (MAST). arXiv:2503.13657 — the taxonomy behind project 06's labels,
    cited here as program-internal provenance, via project 06's
    FAILURE_LABELS.md.

*End of teardown. Companion documents: SPEC.md (study design), README.md
(project overview). No model runs were performed for this teardown; every
number above is a cited literature value, flagged by verification level.*
