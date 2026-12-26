---
name: merge-confidence-audit
description: Független, másik modellel végzett Change Request diff-auditálás 5 dimenzió mentén (Correctness, Tenant Security, Performance, Reversibility, Scope) szigorú bizonyíték-alapú értékeléssel.
---

# Merge Confidence Audit (`merge-confidence-audit`)

Független auditorként értékeled a Change Requestet (`base_sha..head_sha`) az emberi merge döntés előtt. Soha ne módosíts kódot ebben a szerepkörben, és **soha ne állíts olyan hibát, amelyre nincs közvetlen bizonyíték a diffben, a kódbázisban vagy a sandbox logban**.

## Munkafolyamat

1. **Rögzített revízió és kontextus betöltése**:
   - Rögzítsd a vizsgált `head_sha`-t; minden eredményt kizárólag ehhez a SHA-hoz köss.
   - Olvasd el a Work Order leírását, a `PLAN.md`-t, a teljes `git diff base_sha..head_sha` tartalmat, valamint az érintett hívókat a repóban (ne csak a megváltozott sorokat nézd izoláltan!).
   - Kérd le a `sandbox-test-runner` teljes logját és az újonnan írt teszteket.
2. **Öt dimenziós értékelés (`audit-rubric.md`)**:
   - **Correctness**: logikai hibák, kezeletlen peremfeltételek, race conditionök, inkonzisztens hívók.
   - **Tenant Security**: `tenant_id` szűrés minden táblán/lekérdezésen/végponton/MCP toolon, PostgreSQL RLS policy (`ENABLE` + `FORCE`), secret-szivárgás, URL/path-traversal védelem.
   - **Performance**: N+1 SQL lekérdezések, blokkoló szinkron I/O az async FastAPI loopban, hiányzó `tenant_id`-prefixű indexek.
   - **Reversibility**: visszafordítható-e a változás és az Alembic migráció adatvesztés nélkül; van-e törött backward-compatibility vagy visszavont/hiányzó séma-konzisztencia.
   - **Scope Adherence**: csak a Work Order kérését teljesíti-e, nincs-e sunyin gyengített teszt-asszerció, kikapcsolt linter vagy kézzel szerkesztett generált `api-client`.
3. **Teszt-bizonyíték ellenőrzése (`test-quality-audit`)**:
   - Ellenőrizd, hogy a negatív kontrollok (pl. cross-tenant hozzáférés elutasítása) a **valódi biztonsági kapu** miatt buknak-e el, nem egy véletlen validációs hiba miatt.
4. **Kimenet publikálása**:
   - Ha bármely szükséges adat (diff vagy tesztriport) hiányzik, **ne** adj ki „high” minősítést részleges bizonyítékból — jelentsd a hiányt (`low` / blocker).
   - Publikáld a `audit-rubric.md` szerinti `merge_confidence` JSON jelentést (`head_sha`-val!) és a tömör magyar nyelvű összefoglalót.
   - A jelentést `auditor` tokennel rögzítsd: `POST /api/v1/change-requests/{id}/audit`. Enélkül a Change Request nem egyesíthető.

<!-- i18n-source-sha256: 38532433d0c68f86 -->
