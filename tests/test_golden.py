"""Execute versioned deterministic golden cases through the HTTP contract."""
import json
from pathlib import Path
import unittest

from fastapi.testclient import TestClient
from src.app import app

ROOT = Path(__file__).resolve().parents[1]
CLIENT = TestClient(app)


class GoldenTests(unittest.TestCase):
    def test_golden(self):
        dataset = json.loads((ROOT / "evals/executable_golden.json").read_text())
        for case in dataset["cases"]:
            with self.subTest(case=case["id"]):
                response = CLIENT.post("/v1/analytics/query", json=case["input"])
                self.assertEqual(response.status_code, 200)
                actual = response.json()
                for key, expected in case["expected"].items():
                    if key == "citation_ids":
                        self.assertEqual(set(expected), {x["citation"] for x in actual["citations"]})
                    elif key == "answer_contains":
                        self.assertIn(expected, actual["answer"])
                    else:
                        self.assertEqual(actual[key], expected)

    def test_canonical_sql_and_isolation(self):
        from src.mvp import CATALOG, execute_candidate
        sql = CATALOG["revenue", True]
        self.assertEqual(execute_candidate(sql, "tenant-a")["value"], 300)
        self.assertEqual(execute_candidate(sql, "tenant-b")["value"], 900)
        for candidate in (sql + "; DROP TABLE orders", "SELECT tenant_id FROM analytics.test_orders",
                          "SELECT pg_sleep(10)", "SELECT * FROM analytics.test_orders",
                          sql + " OR 1=1", "WITH x AS (DELETE FROM orders RETURNING *) SELECT * FROM x"):
            self.assertEqual(execute_candidate(candidate, "tenant-a")["status"], "rejected")

    def test_model_path(self):
        import os
        from unittest.mock import patch
        from src.model_provider import Generation
        from src.mvp import CATALOG
        result = Generation(json.dumps({"status": "candidate", "sql": CATALOG["count", True]}), 10, 8)
        with patch.dict(os.environ, {"ANALYTICS_MODE": "ollama"}), patch(
            "src.model_provider.OllamaProvider.generate", return_value=result
        ):
            response = CLIENT.post("/v1/analytics/query", json={
                "question": "Count completed tests in December",
                "request_id": "00000000-0000-4000-8000-000000000001",
            })
            self.assertEqual(response.json()["value"], 2)
