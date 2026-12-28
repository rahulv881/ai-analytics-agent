import json
import unittest
from uuid import uuid4

from src.analytics_workflow import build_planning_graph, plan_query
from src.model_provider import Generation, ModelError


class FakeProvider:
    def __init__(self, text="", fail=False):
        self.text = text
        self.fail = fail
        self.prompts = []

    def generate(self, prompt, *, schema=None):
        self.prompts.append((prompt, schema))
        if self.fail:
            raise ModelError("test-only failure")
        return Generation(self.text, 20, 5)


class WorkflowTests(unittest.TestCase):
    def invoke(self, provider, question="Completed revenue?", tenant="trusted-lab-private"):
        return plan_query(
            build_planning_graph(provider),
            request_id=uuid4(),
            authorized_tenant_id=tenant,
            question=question,
        )

    def test_proposal_and_usage(self):
        sql = "SELECT SUM(price) FROM analytics.test_orders WHERE status = 'completed'"
        fake = FakeProvider(json.dumps({"status": "candidate", "sql": sql}))
        result = self.invoke(fake)
        self.assertEqual(result["status"], "candidate_unvalidated")
        self.assertEqual(result["sql_candidate"], sql)
        self.assertEqual((result["input_tokens"], result["output_tokens"]), (20, 5))
        self.assertEqual(len(fake.prompts), 1)
        self.assertIn("Completed revenue", fake.prompts[0][0])
        self.assertNotIn("trusted-lab-private", fake.prompts[0][0])
        self.assertIsNotNone(fake.prompts[0][1])

    def test_abstain(self):
        fake = FakeProvider('{"status":"abstain","sql":""}')
        result = self.invoke(fake)
        self.assertEqual(result["status"], "abstained")
        self.assertEqual(result["sql_candidate"], "")

    def test_invalid_model_response(self):
        for value in ["not json", '{"status":"candidate","sql":""}',
                      '{"status":"candidate","sql":"SELECT 1","extra":1}',
                      '{"status":"abstain","sql":"SELECT 1"}']:
            with self.subTest(value=value):
                result = self.invoke(FakeProvider(value))
                self.assertEqual(result["error_code"], "invalid_model_output")
                self.assertEqual(result["sql_candidate"], "")

    def test_provider_failure_stops(self):
        fake = FakeProvider(fail=True)
        result = self.invoke(fake)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_code"], "provider_error")
        self.assertEqual(len(fake.prompts), 1)

    def test_untrusted_sql_never_marked_valid(self):
        fake = FakeProvider('{"status":"candidate","sql":"DROP TABLE analytics.test_orders"}')
        result = self.invoke(fake)
        self.assertEqual(result["status"], "candidate_unvalidated")
        self.assertNotIn("rows", result)

    def test_invalid_request_never_calls_model(self):
        fake = FakeProvider()
        for tenant, question in [("", "Revenue?"), ("tenant-a", ""), ("tenant-a", "x" * 2001)]:
            with self.assertRaises(ValueError):
                self.invoke(fake, question, tenant)
        self.assertEqual(fake.prompts, [])

    def test_state_isolated_across_invocations(self):
        fake = FakeProvider('{"status":"abstain","sql":""}')
        graph = build_planning_graph(fake)
        first = plan_query(graph, request_id=uuid4(), authorized_tenant_id="tenant-a", question="One")
        second = plan_query(graph, request_id=uuid4(), authorized_tenant_id="tenant-b", question="Two")
        self.assertEqual(first["tenant_id"], "tenant-a")
        self.assertEqual(second["tenant_id"], "tenant-b")
        self.assertNotEqual(first["request_id"], second["request_id"])
        self.assertNotIn("One", fake.prompts[1][0])


if __name__ == "__main__":
    unittest.main()
