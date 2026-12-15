# PLAN.md Sablon (Kétszintű Formátum)

A `PLAN.md` két külön közönségnek szól:
1. **Spec Summary** — a termék/üzemeltető ember számára (**tilos** benne fájlnevet, típust, tesztet vagy CLI parancsot említeni!).
2. **Build Spec** — az implementáló agent / IDE számára (ne ismételje meg a Spec Summary szövegét).

```markdown
# <Kívánt eredmény legfeljebb 8 szóban>

<Egyetlen cím nélküli bekezdés a célról. Rövid mondatok, „szerintem” nélkül.>

## Problem
<Mi a jelenlegi hiányosság vagy hiba a felhasználó/rendszer szemszögéből.>

## Proposed outcome
<Mi változik láthatóan és mérhetően a megvalósítás után.>

## Constraints
<Mit NEM szabad megváltoztatni vagy kiterjeszteni.>

<!-- Opcionális: ## Diagram (csak ha egyetlen Mermaid ábra tisztábbá teszi a UI vagy adatfolyamot) -->

## Scope
- **In scope**: <konkrétan mi tartozik bele>
- **Out of scope**: <konkrétan mi marad ki>

## Approach
1. <Fájlútvonal / meglévő modul megnevezésével, sorrendben: pl. Alembic migráció + RLS policy>
2. <Backend service / FastAPI router / MCP tool módosítás>
3. <OpenAPI kliens újragenerálás és Frontend komponens frissítés>
4. <Célzott tesztek és cross-tenant negatív kontroll hozzáadása>

## Acceptance
- [ ] <Ellenőrizhető funkcionális és multi-tenant elvárás>
- [ ] Parancsok:
  - `pytest backend/tests/... -q`
  - `ruff format --check backend/ && ruff check backend/ && mypy backend/app`
  - `npm --prefix frontend run lint && npm --prefix frontend run typecheck`

<!-- A ## Risks szekció csak akkor hagyható el, ha mindhárom pontszám 3. -->
## Risks
- <Clarity == 2 esetén: mi bizonytalan még és miért.>
- <Complexity/Verifiability < 3 esetén: hol kell emberi döntés/review, vagy mi a javasolt szűkebb scope.>
```

<!-- i18n-source-sha256: a3ede2f344b52ab0 -->
