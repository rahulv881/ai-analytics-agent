"""Provider-neutral text-generation contract and self-hosted Ollama implementation."""

from dataclasses import dataclass
import json
import os
from typing import Any, Protocol
from urllib.error import URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Generation:
    text: str
    input_tokens: int
    output_tokens: int


class ModelProvider(Protocol):
    def generate(self, prompt: str, *, schema: dict[str, Any] | None = None) -> Generation: ...


class ModelError(RuntimeError):
    """Sanitized provider failure; do not log model prompts or raw responses."""


@dataclass(frozen=True)
class OllamaProvider:
    base_url: str = "http://127.0.0.1:11434"
    model: str = "qwen3:4b-instruct"
    timeout_seconds: int = 90
    max_output_tokens: int = 128

    @classmethod
    def from_env(cls) -> "OllamaProvider":
        return cls(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
            model=os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct"),
        )

    def generate(self, prompt: str, *, schema: dict[str, Any] | None = None) -> Generation:
        if not prompt or len(prompt) > 12000:
            raise ValueError("Prompt must contain 1–12000 characters")
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "keep_alive": "1m",
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": self.max_output_tokens},
        }
        if schema is not None:
            payload["format"] = schema
        req = Request(
            f"{self.base_url.rstrip('/')}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req, timeout=self.timeout_seconds) as response:
                result = json.loads(response.read(1_000_001))
        except (URLError, OSError, ValueError):
            raise ModelError("Ollama request failed") from None
        try:
            text = result["message"]["content"]
            if result["done"] is not True or not isinstance(text, str) or not text.strip():
                raise ValueError("Incomplete response")
            if result.get("done_reason") == "length":
                raise ValueError("Output token bound reached")
            input_tokens = result.get("prompt_eval_count", 0)
            output_tokens = result.get("eval_count", 0)
            if not all(type(n) is int and n >= 0 for n in (input_tokens, output_tokens)):
                raise ValueError("Invalid token count")
            return Generation(text, input_tokens, output_tokens)
        except (KeyError, ValueError, TypeError, AttributeError):
            raise ModelError("Ollama response was invalid or incomplete") from None
