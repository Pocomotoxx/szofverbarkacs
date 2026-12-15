---
name: multi-tenant-security-guard
description: Kötelező biztonsági és izolációs szabályok multi-tenant Python (FastAPI + PostgreSQL RLS), Docker sandbox, Tenant LLM Proxy és MCP végpontok fejlesztésekor vagy auditálásakor.
---

# Multi-Tenant Biztonsági Őr (`multi-tenant-security-guard`)

Mivel a Szoftvergyár külső ügyfelek számára nyújtott **multi-tenant SaaS** termék, egyetlen bérlőközi adatszivárgás vagy sandbox-kitörés kritikus hiba. Használd ezt a skillt minden adatmodell, API, MCP tool, WebSocket és runner módosításánál.

## 5 Alapszabály

1. **Adatbázis & RLS (`rls-checklist.md`)**:
   - Minden üzleti tábla tartalmazzon `tenant_id` (`UUID`, `NOT NULL`, indexelt) oszlopot.
   - Minden új táblához kötelező az Alembic migrációban az `ENABLE ROW LEVEL SECURITY` és a `CREATE POLICY` beállítása.
   - Kéréskezeléskor a DB session elején állítsd be a `SET LOCAL app.current_tenant_id = :tid` értéket, és ellenőrizd az explicit `WHERE tenant_id = ...` szűrést is (defense-in-depth).
2. **API, WebSocket & MCP Végpontok**:
   - A `tenant_id` **mindig** a hitelesített JWT/OAuth/API-tokenből származzon, **soha** ne fogadj el kliens által küldött `tenant_id` override-ot jogosultság-ellenőrzés nélkül.
   - WebSocket csatornák (`ws://.../tenants/{tenant_id}/...`) és Redis Pub/Sub kulcsok mindig tartalmazzák a `tenant_id`-t.
   - Minden új végpont és MCP tool legyen lefedve cross-tenant hozzáférést elutasító teszttel (`Tenant A` nem érheti el `Tenant B` Work Orderét, CR-jét vagy Artifactját még UUID ismeretében sem!).
3. **Sandbox & Lokális Git Izoláció**:
   - A runner konténerek kizárólag az adott `tenant_id` + `repo_id` egyetlen `worktree`-jét lássák; más repók kötetei ne legyenek mountolva.
   - A `git` műveleteknél ellenőrizd a path-traversal elleni védelmet (ne követhesse a szimlink a worktree-n kívülre).
   - Kötelező erőforrás-korlátok: CPU, RAM, PID limit, futási timeout.
4. **Titkok és Tenant LLM Proxy**:
   - Soha ne adj át nyers LLM master API-kulcsot vagy admin tokent a sandbox környezeti változóiba.
   - A sandbox csak egy egyszeri, futáshoz kötött `Run Token`-t kapjon, amellyel a belső LLM Proxy-n keresztül kommunikál.
5. **Biztonságos URL-ek és Artifactok**:
   - Ha egy artifact vagy CR linket tárol, csak `http://` vagy `https://` séma engedélyezett (tilos a `javascript:`, `data:`, `file:` séma a React UI XSS ellen).

<!-- i18n-source-sha256: 003d6bb2b9d19055 -->
