"""Optional PostgreSQL execution; trusted DSN only, read-only restricted role."""
import os

import psycopg

from src.mvp import CATALOG, METRICS


def execute_postgres(candidate: str, tenant: str) -> dict:
    key = next((key for key, template in CATALOG.items() if candidate.strip() == template), None)
    if key is None or tenant not in {"tenant-a", "tenant-b"}:
        return {"status": "rejected", "reason": "unsafe_or_unsupported_sql"}
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        return {"status": "failed", "reason": "database_configuration_missing"}
    metric, december = key
    query = f"SELECT {METRICS[metric]} FROM analytics.test_orders WHERE tenant_id = %s AND status = %s"
    params = [tenant, "completed"]
    if december:
        query += " AND ordered_on >= %s AND ordered_on < %s"
        params.extend(["2026-12-01", "2027-01-01"])
    try:
        with psycopg.connect(dsn, connect_timeout=5, prepare_threshold=None) as conn:
            with conn.cursor() as cursor:
                cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute("SET LOCAL statement_timeout = '2000ms'")
                cursor.execute("SET LOCAL lock_timeout = '500ms'")
                cursor.execute("""
                    SELECT r.rolsuper OR r.rolbypassrls OR pg_has_role(c.relowner, 'MEMBER'),
                           c.relrowsecurity AND c.relforcerowsecurity
                    FROM pg_roles r, pg_class c
                    WHERE r.rolname = current_user AND c.oid = 'analytics.test_orders'::regclass
                """)
                role = cursor.fetchone()
                if role is None or role[0] or not role[1]:
                    return {"status": "failed", "reason": "unsafe_database_role"}
                cursor.execute("SELECT set_config('app.tenant_id', %s, true)", (tenant,))
                cursor.execute("EXPLAIN (FORMAT JSON) " + query, params)
                if cursor.fetchone()[0][0]["Plan"]["Total Cost"] > 10000:
                    return {"status": "rejected", "reason": "query_cost_limit"}
                cursor.execute(query, params)
                value = cursor.fetchone()[0]
    except (psycopg.Error, ValueError, TypeError, KeyError, IndexError):
        return {"status": "failed", "reason": "database_error"}
    # Pydantic/FastAPI otherwise serializes Decimal as a string in some contexts.
    numeric = float(value) if value is not None and metric != "count" else value
    return {"status": "answered", "metric": metric, "value": numeric,
            "sql_template": CATALOG[key], "answer": f"Completed order {metric}: {numeric}.",
            "data_source": "postgresql", "period": "December 2026" if december else "all fixture dates"}
