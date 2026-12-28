"""Day 1 foundation: no external service or secret access on import."""
from uuid import UUID

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

SERVICE = "ai-analytics-agent"
app = FastAPI(title="AI Analytics Agent", version="0.1.0", description="Portfolio foundation; synthetic data only.")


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
        "stage": "foundation",
        "external_dependencies_enabled": False,
        "domain_execution_enabled": False,
    }


@app.post("/v1/analytics/query", status_code=501)
def planned_endpoint(request: AnalyticsQuery) -> None:
    # The contract is testable; no agent or data access is enabled yet.
    raise HTTPException(status_code=501, detail="Agent execution is not implemented in the foundation release.")
