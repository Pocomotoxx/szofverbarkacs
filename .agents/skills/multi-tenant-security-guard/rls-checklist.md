# PostgreSQL RLS & Multi-Tenant Checklist

> Hungarian: [`rls-checklist.hu.md`](rls-checklist.hu.md)

For every new Alembic migration and SQLAlchemy model, tick:

- [ ] The table has a `tenant_id UUID NOT NULL REFERENCES tenants(id)` column.
- [ ] `tenant_id` leads the primary query indexes (e.g. `(tenant_id, status, created_at)`).
- [ ] The migration contains:
  ```sql
  ALTER TABLE <table_name> ENABLE ROW LEVEL SECURITY;
  ALTER TABLE <table_name> FORCE ROW LEVEL SECURITY;
  CREATE POLICY tenant_isolation_policy ON <table_name>
      USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
      WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid);
  ```
- [ ] Background workers (`Taskiq` / `ARQ`) open DB operations only after setting the `tenant_id` from the job payload.
- [ ] An integration test exists where a `Tenant A` token tries to reach a `Tenant B` resource and gets `403`/`404`.
