# Hybrid model decision

**Default MVP development and CI:** self-hosted Ollama + Qwen3 4B Instruct (quantized, Apache-2.0 model weights). The optional OpenAI Responses API adapter uses the same provider contract, explicitly selected for bounded comparisons and complex SQL evaluation. No automatic fallback to paid inference is allowed. At the latest live smoke check, the OpenAI credential in Key Vault was retrieved but API returned HTTP 429 / credit_balance_exhausted / insufficient_quota. The adapter is tested against mocked responses only, and paid inference is not enabled in CI. Application endpoints are still foundation placeholders.

## Remote development

The dedicated GitHub Actions workflow starts Ollama in an ephemeral standard public-repository Linux CPU runner, publishes its port only on runner loopback, disables Ollama Cloud, downloads the model, requests one bounded synthetic JSON response, reports model and token/latency metadata, and removes the container. No secret or GPU runner. Pin immutable model and container revisions before release. The workflow is not an always-on inference endpoint.

- Default: `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://127.0.0.1:11434` (runner only), `OLLAMA_MODEL=qwen3:4b-instruct`.
- Optional: `LLM_PROVIDER=openai`, `OPENAI_MODEL=gpt-6-luna`, `OPENAI_API_KEY` supplied securely from authorized secret storage at runtime. Never commit keys or add them to untrusted PR workflows.
- Provider contract: `src/model_provider.py`; optional OpenAI adapter in `src/openai_provider.py`; explicit factory in `src/provider_factory.py`. The OpenAI adapter defaults to 30s timeout, 128 output tokens, no automatic retries, no storage flag, and a fixed API destination with redirects denied. Shared app-level validation and total request/token/spend budgets are still required.

Evaluate both on identical reviewed, synthetic golden datasets; log aggregate accuracy, latency and token counts, not raw confidential prompts. OpenAI usage requires explicit budget approval and verified API billing. Model quality is unverified; SQL validation, data authorization and tenant isolation remain mandatory.

Later, provision an internal authenticated inference service only with cost approval, validate CPU/GPU sizing and measure cold starts, concurrency and compute cost. Self-hosted inference has no per-token vendor fee, but compute/storage/network can cost money. Hugging Face/Spider dataset adoption remains deferred.

Sources: https://ollama.com/library/qwen3:4b-instruct ; https://docs.ollama.com/docker ; https://developers.openai.com/api/docs/guides/structured-outputs
