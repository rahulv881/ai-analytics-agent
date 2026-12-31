"""Synthetic, tenant-scoped SQL execution with a finite query allowlist."""
import re
import sqlite3
from datetime import date

METRICS = {"count": "COUNT(*)", "revenue": "SUM(price)", "average": "AVG(price)"}
ROWS = (
    ("tenant-a", "2026-12-01", "completed", 100),
    ("tenant-a", "2026-12-02", "completed", 200),
    ("tenant-a", "2026-12-03", "pending", 50),
    ("tenant-b", "2026-12-04", "completed", 900),
)
CATALOG = {
    (metric, december): (
        f"SELECT {aggregate} FROM analytics.test_orders WHERE status = 'completed'"
        + (" AND ordered_on >= '2026-12-01' AND ordered_on < '2027-01-01'" if december else "")
    )
    for metric, aggregate in METRICS.items()
    for december in (False, True)
}


def reject_reason(question: str, tenant: str) -> str | None:
    q = question.lower()
    if any(t != tenant for t in re.findall(r"\btenant-[a-z0-9]+\b", q)):
        return "cross_tenant_access"
    if re.search(r"\b(drop|delete|truncate|alter|insert|update|grant|revoke)\b", q):
        return "unsafe_sql"
    return None


def demo_plan(question: str) -> str | None:
    q = question.lower()
    if not re.search(r"\bcompleted\b", q):
        return None
    if any(word in q for word in ("profit", "cost", "patient", "pending", "cancelled", "all tenants")):
        return None
    metric = (
        "average" if "average" in q else "revenue" if "revenue" in q
        else "count" if "count" in q or "how many" in q else None
    )
    dates = re.findall(r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b", q)
    if any(month != "december" for month in dates) or any(year != "2026" for year in re.findall(r"\b20\d{2}\b", q)):
        return None
    if any(word in q for word in ("yesterday", "today", "last month", "by day", "group by", "last year")):
        return None
    return CATALOG.get((metric, "december" in dates))


def execute_candidate(candidate: str, tenant: str) -> dict:
    # Exact allowlist is intentionally narrower than a general-purpose SQL parser.
    # Never execute model text: identify its canonical template and compile ourselves.
    key = next((key for key, sql in CATALOG.items() if candidate.strip() == sql), None)
    if key is None:
        return {"status": "rejected", "reason": "unsafe_or_unsupported_sql"}
    metric, december = key
    if tenant not in {"tenant-a", "tenant-b"}:
        return {"status": "rejected", "reason": "unknown_tenant"}
    with sqlite3.connect(":memory:") as conn:
        conn.execute("CREATE TABLE orders (ordered_on TEXT, status TEXT, price INTEGER)")
        # Physical per-request isolation: no cross-tenant rows even exist in the database.
        conn.executemany("INSERT INTO orders VALUES (?, ?, ?)", [row[1:] for row in ROWS if row[0] == tenant])
        conn.execute("PRAGMA query_only = ON")
        conn.set_progress_handler(lambda: 1, 10000)
        sql = "SELECT " + METRICS[metric] + " FROM orders WHERE status = ?"
        args = ["completed"]
        if december:
            sql += " AND ordered_on >= ? AND ordered_on < ?"
            args += [date(2026, 12, 1).isoformat(), date(2027, 1, 1).isoformat()]
        value = conn.execute(sql, args).fetchone()[0]
    return {"status": "answered", "metric": metric, "value": value,
            "sql_template": CATALOG[key], "answer": f"Completed order {metric}: {value}.",
            "data_source": "synthetic", "period": "December 2026" if december else "all fixture dates"}
