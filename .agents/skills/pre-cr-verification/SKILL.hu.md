---
name: pre-cr-verification
description: >-
  Gyors Change Request előtti minőségi és helyességi felülvizsgálat: diff
  elemzés, újrafelhasználás ellenőrzése, útvonal-alapú gyors ellenőrzések
  (lint, typecheck, célzott teszt) és strukturált riport.
---

# Pre-CR Felülvizsgálat és Ellenőrzés (`pre-cr-verification`)

Vizsgáld át a jelenlegi diffet helyesség, újrafelhasználás és multi-tenant megfelelőség szempontjából, majd futtasd **csak** az érintett útvonalakhoz tartozó gyors ellenőrzéseket ([`checks-matrix.md`](checks-matrix.md)). Cél: minden formázási, lint, típus- és nyilvánvaló regressziós hibát kiszűrni a `ChangeRequest` beküldése előtt, a lassú teljes suite-ok megvárása nélkül.

## Munkafolyamat

```text
Pre-CR Review:
- [ ] 1. Diff lehatárolása (`git status`, `git diff --name-only main...HEAD`)
- [ ] 2. Kód-felülvizsgálat a Review Bar alapján (helyesség, újrafelhasználás, RLS)
- [ ] 3. Érintett útvonalak leképezése gyors parancsokra (checks-matrix.md)
- [ ] 4. Formázás, majd gyors ellenőrzések futtatása
- [ ] 5. Hibák javítása és újrafuttatása (amíg zöld vagy valós blokkoló)
- [ ] 6. Strukturált riport készítése
```

## Review Bar (Mit kötelező kiszűrni?)

- **Kritikus (Beküldést blokkoló)**:
  - Hibás vagy hiányzó üzleti viselkedés, kezeletlen peremfeltételek, inkonzisztens hívók.
  - Hiányzó `tenant_id` szűrés, RLS policy vagy cross-tenant negatív teszt új táblán/végponton/MCP toolon.
  - Kézzel szerkesztett generált fájlok (`frontend/src/api-client/`): mindig a FastAPI/Pydantic OpenAPI sémából generáld újra!
  - Kézzel írt SQL fájl Alembic migráció helyett.
  - Linter/típus/teszt-megkerülés (`# noqa`, `eslint-disable`, indoklás nélküli `# type: ignore`, törölt asszerció).
- **Javaslat (Ha olcsó, javítsd; nem blokkoló)**:
  - Duplikált segédfüggvény: keresd meg előtte a `backend/app/services/`, `backend/app/core/` és `frontend/src/components/`, `frontend/src/hooks/` mappákat, van-e már létező megoldás.
  - Túl hosszú függvények, gyenge elnevezések (`minimal-clean-change`).

## Időkorlát és Javítási Szabály
- Használd a [`checks-matrix.md`](checks-matrix.md) sorrendjét (előbb formázás, utána lint/typecheck, végül célzott teszt).
- Ha egy tesztfuttatás **60 másodpercnél tovább** tart, állítsd le, szűkítsd a scope-ot az érintett modulra, és hagyd a teljes suite-ot a `verify` fázis `sandbox-test-runner` lépésére.

## Strukturált Riport Formátum

```markdown
## Review
### Critical
- ... (vagy "Nincs")
### Suggestions
- ... (vagy "Nincs")

## Checks
| Parancs | Eredmény |
| --- | --- |
| `ruff check backend/` | pass / fail / skipped (ok) |

## Blockers
- ... (vagy "Nincs")
```

<!-- i18n-source-sha256: caa23ec7d187672a -->
