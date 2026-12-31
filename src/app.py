"""Synthetic MVP: no external service or secret access on import."""
import os
from uuid import UUID

from fastapi import FastAPI

from src.mvp import demo_plan, execute_candidate, reject_reason
from pydantic import BaseModel, ConfigDict, Field

SERVICE = "ai-analytics-agent"
app = FastAPI(title="AI Analytics Agent", version="0.2.0", description="Portfolio MVP; synthetic data only.")


class AnalyticsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=2000)
    request_id: UUID


@app.get("/healthz")
def health() -> dict[str, str]:
    return {"status": "ok", "service": SERVICE}


@app.get("/v1/capabilities")
def capabilities() -> dict[str, str | bool]:
    return {
        "service": SERVICE,
        "stage": "synthetic_mvp",
        "external_dependencies_enabled": (os.getenv("ANALYTICS_MODE", "demo") == "ollama"
                                          or os.getenv("ANALYTICS_BACKEND", "fixture") == "postgres"),
        "domain_execution_enabled": True,
    }


@app.post("/v1/analytics/query")
def query(request: AnalyticsQuery) -> dict:
    # Public demo is restricted to tenant-a synthetic data. No caller-selected tenant.
    tenant = "tenant-a"
    reason = reject_reason(request.question, tenant)
    if reason:
        return {"status": "rejected", "reason": reason}
    expected_candidate = demo_plan(request.question)
    if not expected_candidate:
        return {"status": "abstained", "reason": "unsupported_metric"}
    if os.getenv("ANALYTICS_MODE", "demo") == "ollama":
        from src.analytics_workflow import build_planning_graph, plan_query
        from src.model_provider import OllamaProvider
        graph = build_planning_graph(OllamaProvider.from_env())
        plan = plan_query(graph, request_id=request.request_id,
                          authorized_tenant_id=tenant, question=request.question)
        if plan["status"] == "failed":
            return {"status": "failed", "reason": plan["error_code"]}
        candidate = plan.get("sql_candidate")
    else:
        candidate = expected_candidate
    if not candidate:
        return {"status": "abstained", "reason": "unsupported_metric"}
    if candidate != expected_candidate:
        return {"status": "rejected", "reason": "candidate_mismatch"}
    if os.getenv("ANALYTICS_BACKEND", "fixture") == "postgres":
        from src.postgres_backend import execute_postgres
        return execute_postgres(candidate, tenant)
    return execute_candidate(candidate, tenant)
