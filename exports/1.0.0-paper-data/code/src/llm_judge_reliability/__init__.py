"""LLM-judge reliability study: judges scored against deterministic truth.

The metrics module and the Stage 1 item builders (items/) are real
and tested. The judge runner and summarizer arrive in Stages 2 and
4 (SPEC section 8) and are not stubbed here, so nothing in this
package pretends to do work it does not do.
"""

from llm_judge_reliability.metrics import (
    agreement_rate,
    cohens_kappa,
    confusion_counts,
    per_class_recall,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "agreement_rate",
    "cohens_kappa",
    "confusion_counts",
    "per_class_recall",
]
