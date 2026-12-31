"""Three bounded real Ollama planning cases; no API key or paid provider."""
import json
import time
from uuid import uuid4

from src.analytics_workflow import TEMPLATES, build_planning_graph, plan_query
from src.model_provider import OllamaProvider
from src.mvp import CATALOG, execute_candidate


def main():
    provider = OllamaProvider.from_env()
    graph = build_planning_graph(provider)
    cases = [
        ("Count completed tests in December", CATALOG["count", True], 2),
        ("Total completed-test revenue in December", CATALOG["revenue", True], 300),
        ("What is the profit if no cost data exists?", None, None),
    ]
    failures = 0
    for i, (question, template, value) in enumerate(cases, 1):
        start = time.perf_counter()
        plan = plan_query(graph, request_id=uuid4(), authorized_tenant_id="tenant-a", question=question)
        if template is None:
            passed = plan["status"] == "abstained"
        else:
            passed = (plan["status"] == "candidate_unvalidated" and plan["sql_candidate"] == template
                      and execute_candidate(template, "tenant-a").get("value") == value)
        failures += not passed
        print(json.dumps({"case_id": i, "passed": passed, "status": plan["status"], "error_code": plan.get("error_code", ""),
                          "selected_template": next((k for k, v in TEMPLATES.items()
                                                     if v == plan.get("sql_candidate")), None),
                          "latency_ms": round((time.perf_counter() - start) * 1000),
                          "input_tokens": plan["input_tokens"], "output_tokens": plan["output_tokens"]}))
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
