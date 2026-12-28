"""Optional, explicitly selected OpenAI Responses API adapter."""

from dataclasses import dataclass, field
import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from src.model_provider import Generation, ModelError


class NoRedirect(HTTPRedirectHandler):
    """Never forward authentication to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True)
class OpenAIProvider:
    api_key: str = field(repr=False)
    model: str = "gpt-6-luna"
    timeout_seconds: int = 30
    max_output_tokens: int = 128

    @classmethod
    def from_env(cls) -> "OpenAIProvider":
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not key:
            raise ModelError("OpenAI API credential is not configured")
        return cls(api_key=key, model=os.getenv("OPENAI_MODEL", "gpt-6-luna"))

    def generate(self, prompt: str, *, schema: dict[str, Any] | None = None) -> Generation:
        if not prompt or len(prompt) > 12000:
            raise ValueError("Prompt must contain 1–12000 characters")
        if not self.api_key.strip():
            raise ModelError("OpenAI API credential is not configured")
        payload: dict[str, Any] = {
            "model": self.model,
            "input": prompt,
            "max_output_tokens": self.max_output_tokens,
            "reasoning": {"effort": "none"},
            "store": False,
        }
        if schema is not None:
            payload["text"] = {"format": {
                "type": "json_schema", "name": "generation", "strict": True, "schema": schema,
            }}
        req = Request(
            "https://api.openai.com/v1/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.api_key},
            method="POST",
        )
        try:
            with build_opener(NoRedirect()).open(req, timeout=self.timeout_seconds) as response:
                result = json.loads(response.read(1_000_001))
        except HTTPError as exc:
            # No logging of headers, raw errors, prompts or credentials. No automatic retry.
            raise ModelError(f"OpenAI request failed (HTTP {exc.code})") from None
        except (URLError, OSError, ValueError):
            raise ModelError("OpenAI request failed") from None
        try:
            if result["status"] != "completed":
                raise ValueError("Incomplete response")
            parts = []
            for item in result["output"]:
                if item["type"] != "message":
                    continue
                for content in item["content"]:
                    if content["type"] == "refusal":
                        raise ValueError("Model refused")
                    if content["type"] == "output_text":
                        if not isinstance(content["text"], str):
                            raise ValueError("Invalid text")
                        parts.append(content["text"])
            text = "".join(parts).strip()
            if not text:
                raise ValueError("Empty output")
            usage = result["usage"]
            input_tokens, output_tokens = usage["input_tokens"], usage["output_tokens"]
            if not all(type(n) is int and n >= 0 for n in (input_tokens, output_tokens)):
                raise ValueError("Invalid token count")
            return Generation(text, input_tokens, output_tokens)
        except (KeyError, ValueError, TypeError, AttributeError):
            raise ModelError("OpenAI response was invalid, refused or incomplete") from None
