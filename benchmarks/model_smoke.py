"""One bounded smoke test against ephemeral, self-hosted inference; no API key."""

import json
import time

from src.model_provider import OllamaProvider

SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string", "enum": ["OK"]}},
    "required": ["answer"],
    "additionalProperties": False,
}


def main() -> None:
    provider = OllamaProvider.from_env()
    start = time.perf_counter()
    result = provider.generate('Return a JSON object with answer "OK".', schema=SCHEMA)
    if json.loads(result.text) != {"answer": "OK"}:
        raise RuntimeError("Model smoke output did not match expected JSON")
    print(json.dumps({
        "status": "passed",
        "provider": "ollama",
        "model": provider.model,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "elapsed_ms": round((time.perf_counter() - start) * 1000),
    }))


if __name__ == "__main__":
    main()
