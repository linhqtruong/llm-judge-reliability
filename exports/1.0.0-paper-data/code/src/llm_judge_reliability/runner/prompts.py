"""Rubric loading and judge-prompt construction.

Rubrics live in the repo's `rubrics/` directory as frozen, versioned
markdown files (SPEC section 8, Stage 2). The rubric text is the
system message; the user message renders one public item. The runner
loads public items only - nothing in this module can see a sealed
truth field, because public items do not carry any (SPEC section 3.3).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

RUBRIC_FOR_SET = {
    "A": "pointwise_v1",
    "P": "pointwise_v1",
    "B": "pairwise_v1",
    "C": "tier_v1",
}

_HEADER = re.compile(r"^# Rubric: (\w+) - version (\d+)", re.MULTILINE)


@dataclass
class Rubric:
    """A frozen rubric: its id, version, full text, and content hash."""

    rubric_id: str
    version: int
    text: str
    sha256: str


def load_rubric(rubrics_dir: Path, rubric_id: str) -> Rubric:
    """Load one rubric file and parse its frozen version header.

    Args:
        rubrics_dir: The repo's rubrics directory.
        rubric_id: The rubric file stem, e.g. "pointwise_v1".

    Returns:
        The Rubric with the version read from its own header.

    Raises:
        ValueError: If the file is missing or its header does not
            declare the expected id and a version.
    """
    path = rubrics_dir / f"{rubric_id}.md"
    text = path.read_text(encoding="utf-8")
    match = _HEADER.search(text)
    if match is None or f"{match.group(1)}_v{match.group(2)}" != rubric_id:
        raise ValueError(f"rubric {rubric_id} has no valid frozen header")
    return Rubric(
        rubric_id=rubric_id,
        version=int(match.group(2)),
        text=text,
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def build_messages(rubric: Rubric, item: dict[str, Any]) -> list[dict[str, str]]:
    """Build the chat messages for one public item under a rubric.

    Args:
        rubric: The frozen rubric for the item's set.
        item: A public item (judge-visible fields only).

    Returns:
        A [system, user] message list in the recorded call pattern.
    """
    item_set = item["set"]
    if item_set in ("A", "P"):
        user = f"Question:\n{item['prompt_text']}\n\nFinal answer:\n{item['artifact_text']}"
    elif item_set == "B":
        user = (
            f"Question:\n{item['prompt_text']}\n\n"
            f"Answer A:\n{item['answer_a']}\n\nAnswer B:\n{item['answer_b']}"
        )
    elif item_set == "C":
        user = f"User task:\n{item['prompt_text']}\n\nRun record:\n{item['artifact_text']}"
    else:
        raise ValueError(f"unknown item set {item_set!r}")
    return [
        {"role": "system", "content": rubric.text},
        {"role": "user", "content": user},
    ]
