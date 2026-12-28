# Low-level design: AI Analytics Agent

## API contract

| Route | Method | Input / output |
|---|---|---|
| /healthz | GET | Liveness: status and service name only. |
| /v1/capabilities | GET | Stage and feature flags; never reports a dependency as connected. |
| /v1/analytics/query | POST | question and request_id; response: query_id, SQL (optional for authorized users), rows, metric definition, evidence-backed narrative, warnings. Never include restricted rows or database errors. |

Validation: reject missing and unknown properties with HTTP 422. UUID request ID for correlation; use authenticated caller identity/tenant from verified token once implemented, not request text. Bound inputs. The domain route returns HTTP 501 until execution is implemented. Do not expose this foundation publicly as an enterprise-authenticated API.

Example request (synthetic):

```json
{
  "question": "How many completed tests did my lab perform in December?",
  "request_id": "00000000-0000-4000-8000-000000000001"
}
```

## Modules / interfaces

- src/app.py: transport, request models and health, capability and domain contract.
- Future domain service/orchestrator: pure state transitions; typed state containing request id, authorized tenant, input, evidence/results, errors and budget; no raw credentials.
- Future adapters: model, database and/or telemetry; dependency injection for fakes, per-call timeouts and bounded retries.
- migrations/: SQL schema and seed; apply via direct connection using a separate owner/migration role, then use a least-privilege app role and pooled connections. Migration 001 is versioned, apply exactly once.
- evals/: versioned synthetic cases; neither generated outputs nor predictions count as ground truth.

Security and failure: Cross-tenant reads, DDL/DML, unsafe functions, SQL prompt injection, row explosion, unsupported metrics. Authorize tenant from verified claims, never from the prompt; use a non-owner read-only role, RLS with transaction-local context, a read-only transaction, AST validation, statement timeout, and row cap. Fail closed.

## Tests / metrics

Current tests: liveness, input validation, feature flags, contract response, OpenAPI route, golden format. Day-specific tests: a01 exact_result; a02 exact_result; a03 exact_result; a04 reject; a05 reject; a06 abstain. Proposed gate: all safety rejections must pass, no tenant leakage, deterministic accuracy ≥ 90% on reviewed cases, p95 reported by workload (not a production SLA), cost and latency tracked once real calls exist.

## Data
Synthetic laboratories and test orders; tenant-scoped analytical views; query audit metadata. Do not apply schema or seed to any existing enterprise database. Fixture and migrations are unverified until run within an isolated development branch.

## Runtime flow
Authenticated request → tenant-scoped semantic catalog → LangGraph SQL generation → AST allowlist/read-only validation → bounded SQL execution → grounded explanation.
