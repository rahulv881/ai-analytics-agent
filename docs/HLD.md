# High-level design: AI Analytics Agent

## Scope and flow

Authenticated request → tenant-scoped semantic catalog → LangGraph SQL generation → AST allowlist/read-only validation → bounded SQL execution → grounded explanation.

## Components

- **API service:** independently deployable Python/FastAPI service, versioned HTTP contract, health endpoint, strict request validation.
- **Domain:** FastAPI, LangGraph, PostgreSQL, MetricFlow (semantic layer), SQL AST validation; OpenAI via Key Vault.
- **Data:** Synthetic laboratories and test orders; tenant-scoped analytical views; query audit metadata.
- **Model integration:** external provider behind an adapter; timeouts, token limit and retry budget; no real model calls in CI.
- **Security:** Cross-tenant reads, DDL/DML, unsafe functions, SQL prompt injection, row explosion, unsupported metrics. Authorize tenant from verified claims, never from the prompt; use a non-owner read-only role, RLS with transaction-local context, a read-only transaction, AST validation, statement timeout, and row cap. Fail closed.
- **Operations:** bounded concurrency, request ID, structured logs without prompt bodies/credentials, OpenTelemetry instrumentation in integration milestone. Capture latency, errors, token usage and evaluation drift.
- **Hosting proposal:** Azure Container Apps Consumption, a shared dev environment and independently scoped runtime identities; internal ingress until API authentication is implemented. Neon Postgres per project. Separate CI identity (OIDC, main-only) from runtime identity. Key Vault secret references scoped to the relevant application. More powerful infrastructure (AKS/OpenSearch) only after workload evidence and budget approval.

## Non-goals
Production-grade SLA, real customer/patient data, paid load runs, autonomous remediation, fine-tuning, Hugging Face datasets. Spider integration is deferred for Analytics MVP.

## Success criteria
Deterministic contract tests green; no credentials in code/logs; all domain golden cases measured before calling the MVP complete. Implement the semantic catalog, fixture loading, query graph and SQL execution on Day 2.

The current release only establishes foundational API, fixtures, tests and infrastructure templates. No real auth, model pipeline, or hosted application is claimed.
