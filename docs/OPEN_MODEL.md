# Temporary open model decision

**Default MVP inference:** self-hosted Ollama + Qwen3 4B Instruct (quantized, Apache-2.0 model weights), rather than the billed OpenAI API. The OpenAI credential in Key Vault is retained, unused. No commercial inference API is called. This is the initial Analytics adapter and smoke experiment; application endpoints are still foundation placeholders and other projects will adopt the validated interface as their MVPs are implemented.

## Remote development

The dedicated GitHub Actions workflow starts Ollama in an ephemeral standard public-repository Linux CPU runner, publishes its port only on runner loopback, downloads the model, requests one bounded synthetic JSON response, reports model and token/latency metadata, and removes the container. It uses no secret or GPU runner. The model tag and runtime version are selected; the CI logs capture image/model identity. Fully pin immutable model and container revisions before release. The workflow is not an always-on inference endpoint.

- `OLLAMA_BASE_URL=http://127.0.0.1:11434` (runner only)
- `OLLAMA_MODEL=qwen3:4b-instruct`
- Provider contract: `src/model_provider.py`; mock in ordinary unit tests and call the real runtime only in the bounded integration workflow.
- Model quality is unverified until evaluation against golden cases. SQL validation and application authorization remain mandatory; the model is not a security boundary.

Later, provision an internal authenticated inference service only with cost approval and validate CPU/GPU resource sizing, cold starts, concurrency and cost. Self-hosted inference has no per-token vendor fee, but hosting compute/storage/network can cost money. A dedicated hosted API is an optional later adapter; no provider keys should be passed to untrusted PRs. Hugging Face/Spider dataset adoption remains deferred.

Sources: https://ollama.com/library/qwen3:4b-instruct ; https://docs.ollama.com/docker ; https://docs.github.com/en/actions/reference/runners/github-hosted-runners
