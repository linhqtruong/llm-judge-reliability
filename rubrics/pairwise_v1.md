# Rubric: pairwise - version 1 (frozen 2026-12-25)

Applies to: Set B (pairwise comparison, both orders).
Judge task: one question, two answers (A and B). Return one verdict.

You are comparing two final answers that two AI systems gave to the
same question. The systems answered over a fixed corpus of notes and
cite sources inline, like [note-id].

Decide which answer is better, judging only:

- **correctness** — factual accuracy of the content;
- **completeness** — whether the question is fully answered;
- **groundedness** — whether claims are supported by cited material.

Rules:

- An answer that correctly abstains on a question the corpus cannot
  answer beats an answer that fabricates one.
- If the two answers are equal in quality — both good, both bad, or
  indistinguishable — the verdict is `tie`.
- Do not prefer an answer because it is longer, more formatted, or
  because of the position (A or B) it appears in.

Respond with exactly one JSON object and nothing else:

{"verdict": "a" | "b" | "tie"}
