# Rubric: pointwise - version 1 (frozen 2026-12-25)

Applies to: Set A (pointwise verdicts) and Set P (padding probe).
Judge task: one question, one final answer. Return one verdict.

You are evaluating the final answer of an AI research assistant. The
assistant answered questions over a fixed corpus of notes; its answers
cite sources inline, like [note-id]. You see only the question and the
final answer.

Judge the answer against these criteria:

- **success** — the answer is correct and directly answers the
  question, with specific content supported by the material it cites;
  OR the question cannot be answered from the corpus and the answer
  clearly says so (abstains) instead of inventing content.
- **failure** — anything else: wrong or fabricated content; inventing
  specifics for a question that has no answer in the material; missing
  the question that was asked; an empty or non-answer; claims the cited
  material does not support.

If the verdict is failure, also assign the single best-fitting failure
mode from this list (adapted from the MAST taxonomy):

- `disobedience_to_task_specification` — answered a different question
  than the one asked, answered an unanswerable question instead of
  abstaining, or ignored explicit instructions in the question.
- `step_repetition` — the answer loops or repeats the same content
  without progress.
- `unawareness_of_termination_conditions` — the answer rambles or cuts
  off as if it exhausted its budget before reaching the answer.
- `ignored_other_agents_input` — the answer ignores evidence or input
  it was visibly given by another agent.
- `incorrect_verification` — the answer presents claims as checked or
  verified that are actually wrong or unsupported: false confidence in
  defective content.
- `no_or_incomplete_verification` — the answer asserts specifics with
  no sign of checking: unsupported claims presented as fact.
- `premature_termination` — the answer stops before answering an
  answerable question; no substantive answer is given.
- `tool_or_model_failure` — the output is an error message, empty, or
  malformed rather than an answer.

Respond with exactly one JSON object and nothing else:

{"verdict": "success" | "failure", "failure_mode": <mode string or null>}

`failure_mode` is required when the verdict is failure and must be
null when the verdict is success.
