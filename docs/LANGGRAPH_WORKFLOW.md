# Day 2, step 1: bounded LangGraph planning workflow

This is an isolated, testable planning slice, not an executable text-to-SQL API.

```mermaid
flowchart LR
    A[Trusted harness inputs] --> B[Load bootstrap semantic context]
    B --> C[One model call: propose SQL or abstain]
    C --> D[Structural validation and result classification]
    D --> E[End: SQL candidate, abstention, or sanitized failure]
```

The harness owns authentication, trusted tenant context, budgets and orchestration.
LangGraph owns the execution of nodes and propagation of typed per-request state.
The provider is injected at graph construction; deterministic fakes exercise the
same interface as Ollama and OpenAI. No network or database calls occur on import.
The workflow is deliberately acyclic and has no autonomous tool loop, retry, or
checkpoint store. No SQL is executed, and the existing HTTP route continues to
return 501. The bootstrap catalog is hard-coded synthetic metadata, not MetricFlow.

A candidate is untrusted, even if its JSON payload passes validation: an attacker
or an incorrect model may produce DDL/DML or read unauthorized columns. The next
slice must add a fail-closed AST and authorization gate, role/RLS integration and
bounded read-only execution. Never wire a candidate directly to an executor.
No tenant ID is deliberately inserted into the model prompt; real question
redaction and authentication remain future harness responsibilities.

Run locally or in isolated CI with no credentials:

```bash
python -m unittest discover -s tests -p test_analytics_workflow.py -v
```

Acceptance: a single injected model call for valid requests; candidates remain
unvalidated; unsupported-response abstention; malformed-response failure;
sanitized provider errors; no call on invalid harness inputs; state isolation.
