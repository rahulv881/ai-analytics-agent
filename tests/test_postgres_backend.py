"""Integration tests run only against CI-owned ephemeral Postgres."""
import os
import unittest
from unittest.mock import patch

import psycopg

from src.mvp import CATALOG
from src.postgres_backend import execute_postgres


class ConfigurationTests(unittest.TestCase):
    def test_missing_database_dsn(self):
        with patch.dict(os.environ, {"DATABASE_URL": ""}):
            self.assertEqual(execute_postgres(CATALOG["count", True], "tenant-a")["reason"],
                             "database_configuration_missing")


@unittest.skipUnless(os.getenv("PORTFOLIO_TEST_DATABASE_URL"), "requires disposable Postgres")
class IntegrationTests(unittest.TestCase):
    def test_results_and_rls(self):
        dsn = os.environ["PORTFOLIO_TEST_DATABASE_URL"]
        with patch.dict(os.environ, {"DATABASE_URL": dsn}):
            for tenant, count, revenue in (("tenant-a", 2, 300), ("tenant-b", 1, 900)):
                self.assertEqual(execute_postgres(CATALOG["count", True], tenant)["value"], count)
                self.assertEqual(execute_postgres(CATALOG["revenue", True], tenant)["value"], revenue)
        with psycopg.connect(dsn) as conn:
            conn.execute("SELECT set_config('app.tenant_id', 'tenant-a', true)")
            self.assertEqual(conn.execute("SELECT DISTINCT tenant_id FROM analytics.test_orders").fetchall(),
                             [("tenant-a",)])
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute("DELETE FROM analytics.test_orders")

    def test_reject_owner(self):
        with patch.dict(os.environ, {"DATABASE_URL": os.environ["PORTFOLIO_TEST_ADMIN_URL"]}):
            self.assertEqual(execute_postgres(CATALOG["count", True], "tenant-a")["reason"],
                             "unsafe_database_role")
