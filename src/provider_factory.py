"""Choose provider from trusted deployment configuration; never auto-escalate costs."""

import os

from src.model_provider import ModelProvider, OllamaProvider
from src.openai_provider import OpenAIProvider


def create_provider() -> ModelProvider:
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
    if provider == "ollama":
        return OllamaProvider.from_env()
    if provider == "openai":
        return OpenAIProvider.from_env()
    raise ValueError("LLM_PROVIDER must be ollama or openai")
