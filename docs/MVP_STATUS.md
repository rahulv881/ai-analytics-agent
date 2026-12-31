# Synthetic MVP checkpoint — 31 December 2026

LangGraph Ollama selection of canonical SQL templates, finite canonical allowlist, fixture-isolated SQLite queries and deterministic answer. Demo uses fixed tenant-a, never accepts tenant identity from client.

## Not yet implemented or verified

PostgreSQL/runtime auth, non-owner RLS integration, general SQL AST and MetricFlow, live model quality and hosted explanation are not yet verified.

## Deployment gate

The existing OIDC federation is main-only; PR workflows remain keyless. Cloud deployment requires an owner-reviewed main promotion and confirmation of an existing app target or approval for new paid resources. Do not broaden federation, provision resources or deploy unreviewed PR code. Existing Bicep is staged, not proof of a live app.
