-- Synthetic fixtures; run as a migration role with an explicit tenant context.
BEGIN;
SELECT set_config('app.tenant_id', 'tenant-a', true);
INSERT INTO analytics.test_orders VALUES ('tenant-a','a-1','2026-12-01','completed',100),('tenant-a','a-2','2026-12-02','completed',200),('tenant-a','a-3','2026-12-03','pending',50) ON CONFLICT DO NOTHING;
SELECT set_config('app.tenant_id', 'tenant-b', true);
INSERT INTO analytics.test_orders VALUES ('tenant-b','b-1','2026-12-04','completed',900) ON CONFLICT DO NOTHING;
COMMIT;
