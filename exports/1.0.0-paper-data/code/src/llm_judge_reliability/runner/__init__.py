"""Judge runner for campaign Stage 2 (SPEC sections 5.5 and 8).

An Ollama client behind the program's recorded call pattern (the
project 07 harness shape: POST /api/chat, temperature 0, fixed seed,
token counts and model digest recorded per call), frozen rubric
prompts loaded from the repo's `rubrics/` directory, and a pilot
harness that writes section 5.5 judgment records.

The runner reads public items only. It never opens the sealed truth
file: judgments are joined to truth later, by the Stage 4 summarizer
(SPEC section 3.3).
"""
