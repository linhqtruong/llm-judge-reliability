"""Model clients for the judge runner.

One interface, two implementations, mirroring the program's recorded
call pattern (project 07's harness): a chat completion is a POST to
``/api/chat`` with ``stream`` off and ``options`` carrying temperature
0 and the fixed seed; the reply records the response text plus the
prompt/completion token counts Ollama reports. The judge's pinned
identity is the model digest served by ``/api/tags`` (SPEC section 4).

This package is standard-library only (the project scaffold rule), so
HTTP is `urllib` rather than project 07's `httpx`; the wire pattern is
identical.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Protocol

DEFAULT_TEMPERATURE = 0.0
DEFAULT_SEED = 42
DEFAULT_TIMEOUT = 180.0


@dataclass
class ModelReply:
    """One model reply: text plus the token counts the server reported."""

    text: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class ModelClient(Protocol):
    """The completion interface every judge transport implements."""

    def complete(self, messages: list[dict[str, str]]) -> ModelReply:
        """Return the model's reply to a chat message list."""
        ...


class OllamaClient:
    """Chat completion against a local Ollama endpoint (env-configured)."""

    def __init__(
        self,
        base_url: str,
        model: str,
        temperature: float = DEFAULT_TEMPERATURE,
        seed: int = DEFAULT_SEED,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        """Store the endpoint, pinned model tag, and call options."""
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.seed = seed
        self.timeout = timeout

    def complete(self, messages: list[dict[str, str]]) -> ModelReply:
        """POST the messages to /api/chat and wrap the reply."""
        payload = {
            "model": self.model,
            "stream": False,
            "messages": messages,
            "options": {"temperature": self.temperature, "seed": self.seed},
        }
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        return ModelReply(
            text=data.get("message", {}).get("content", ""),
            prompt_tokens=data.get("prompt_eval_count"),
            completion_tokens=data.get("eval_count"),
        )

    def snapshot(self) -> str | None:
        """Return the pinned weights digest for the model tag, if listed."""
        try:
            with urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=10.0) as response:
                data = json.loads(response.read().decode("utf-8"))
        except Exception:
            return None
        for entry in data.get("models", []):
            if entry.get("name") == self.model:
                return f"{self.model}@sha256:{entry.get('digest', '')}"
        return None


@dataclass
class FakeJudge:
    """A scripted judge for tests and dry runs.

    ``steps`` is a list of replies; each entry is either a raw string
    (returned verbatim) or a callable receiving the message list and
    returning the reply text. An exhausted script returns an empty
    reply, which the parser records as not_parsed - a fake can never
    silently invent a verdict.
    """

    steps: list[Any]
    _index: int = field(default=0, init=False)

    def complete(self, messages: list[dict[str, str]]) -> ModelReply:
        """Return the next scripted reply."""
        if self._index >= len(self.steps):
            return ModelReply(text="", prompt_tokens=0, completion_tokens=0)
        step = self.steps[self._index]
        self._index += 1
        text = step(messages) if callable(step) else str(step)
        return ModelReply(text=text, prompt_tokens=0, completion_tokens=0)
