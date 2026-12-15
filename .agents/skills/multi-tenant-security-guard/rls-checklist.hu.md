# PostgreSQL RLS & Multi-Tenant Ellenőrzőlista

Minden új Alembic migráció és SQLAlchemy modell esetén pipáld ki:

- [ ] A tábla rendelkezik `tenant_id UUID NOT NULL REFERENCES tenants(id)` oszloppal.
- [ ] A `tenant_id` szerepel az elsődleges lekérdezési indexek elején (pl. `(tenant_id, status, created_at)`).
- [ ] A migráció tartalmazza:
  ```sql
  ALTER TABLE <table_name> ENABLE ROW LEVEL SECURITY;
  ALTER TABLE <table_name> FORCE ROW LEVEL SECURITY;
  CREATE POLICY tenant_isolation_policy ON <table_name>
      USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
      WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid);
  ```
- [ ] Háttérworker (`Taskiq` / `ARQ`) csak a job payloadban kapott `tenant_id` beállítása után nyit DB műveletet.
- [ ] Létezik integrációs teszt, amely `Tenant A` tokenjével megpróbálja elérni `Tenant B` erőforrását és `403`/`404` választ kap.

<!-- i18n-source-sha256: 5e7f985211ad1681 -->
