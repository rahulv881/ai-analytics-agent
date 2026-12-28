CREATE SCHEMA IF NOT EXISTS analytics;
CREATE TABLE IF NOT EXISTS analytics.test_orders (
  tenant_id text NOT NULL, order_id text NOT NULL, ordered_on date NOT NULL,
  status text NOT NULL CHECK (status IN ('completed','pending','cancelled')),
  price numeric(12,2) NOT NULL CHECK (price >= 0), PRIMARY KEY (tenant_id, order_id)
);
ALTER TABLE analytics.test_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE analytics.test_orders FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON analytics.test_orders USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
