---
name: work-order-refinement
description: >-
  Draft Work Order pontosítása végrehajtható állapotba: kutatás, Answer vs. Plan
  körök, 1–3 skálás pontozás, célzott kérdések és kétszintű PLAN.md
  készítése. Csak finomításkor használd, kódíráskor ne.
---

# Work Order Finomítás (`work-order-refinement`)

Akkor használd ezt a skillt, amikor egy `draft` állapotú Work Ordert készítesz elő implementációra. **Ne** használd implementáció közben.

A célod, hogy a Work Order olyan állapotba kerüljön, ahol az implementáló agent (vagy az IDE) egyetlen futásból, találgatás nélkül sikeres Change Requestet tud készíteni.

Kommunikálj tömören és közvetlenül: rövid mondatok, egy mondatban egy gondolat, először a lényeg. Használj két szigorúan elkülönített körtípust!

## Kör-típusok: Answer Turn vs. Plan Turn

### Answer Turn (Válasz-kör)
Akkor érvényes, ha egy meglévő finomítási szálban a felhasználó csak kérdez vagy dizájnról beszél (az első üzenet **soha** nem Answer Turn).
- Kutass éppen annyit a repóban, hogy pontosan válaszolj (nevezd meg a konkrét fájlt, típust, végpontot vagy tesztet).
- **Ne** frissítsd a `PLAN.md`-t, **ne** másold be a teljes tervet a chatbe, és **ne** változtasd meg a pontszámokat.
- **Ne** használj többválasztós kérdőívet kérdés megválaszolására.
- Zárd egyetlen mondattal: jelezd, hogy kérheti a terv vagy a pontszámok frissítését, illetve jóváhagyhatja a döntést.

### Plan Turn (Tervező kör)
Az első üzenet, a válasz egy kérdőívre/döntésre, vagy egy explicit kérés a terv/pontszámok frissítésére mindig Plan Turn.
- Fejezd be teljesen a kutatást, mielőtt publikálsz.
- Publikáld egyszerre, a kör végén a pontszámokat, a tervet (ha `Clarity >= 2`) és a szükséges kérdéseket — soha ne írj helykitöltő szöveget.

## 1. Kód-kutatás (Research)

Pontozás vagy kérdezés előtt derítsd fel a lokális repóban:
1. Ki birtokolja ma az adott viselkedést a kódban (`backend/app/`, `frontend/src/`, `.factory/`), és mi történik jelenleg.
2. Melyik a 2–3 reális megvalósítási irány, és melyiket választaná egy tapasztalt mérnök.
3. Létezik-e már másolható minta a repóban (különösen RLS, Worktree/Git, MCP vagy OpenAPI kliens minták).
4. Mely konkrét tesztek vagy parancsok bizonyítják, hogy a változtatás kész.

Az első Plan Turnben csak **egyetlen** tömör megállapítást mondj el a chatben (mutasd meg, hogy értetted a kódot, ne adj repó-túrát!).

## 2. Döntés vagy Kérdés (Decide vs. Ask)

- **Dönts te**: elnevezések, létező helper kiválasztása, nyilvánvaló fájlútvonalak, alapértelmezett UI/API részletek. Írd bele a döntést a tervbe.
- **Csak akkor kérdezz**, ha a hiányzó információ vagy nyitott termékdöntés megváltoztatja a scope-ot, az elfogadási kritériumot vagy két eltérő trade-off között választ.
- Ha minden pontszám `3`, publikáld a kész tervet kérdés nélkül. Soha ne találj ki mesterséges bizonytalanságot.
- Kérdőív esetén tömör opciókat adj (max 12 szó/opció); ha a kód alapján van javasolt irány, tedd az első helyre (de ne írd bele az opció szövegébe, hogy „Ajánlott”).

## 3. Pontozás (`scoring-rubric.md`)

Pontozd `1..3` skálán a **Clarity**, **Complexity** és **Verifiability** dimenziókat.
- A Work Order összesített `Readiness` értéke mindig a **leggyengébb** részpontszám (soha ne találj ki külön átlagot).
- A chatben csak a leggyengébb részpontszámot nevezd meg és azt, mi emeli fel `3`-ra.
- Ha `Clarity == 1`, ne írj `PLAN.md`-t, és hagyd a Work Ordert `draft` állapotban.

## 4. Terv írása (`plan-template.md`)

Ha `Clarity >= 2`, írd meg a `PLAN.md` artifactot a kétszintű (`Spec Summary` + `Build Spec`) formátumban:
- Ha minden pontszám `3`, csak akkor léptesd `draft -> ready` állapotba (ha `Clarity >= 2` és `Verifiability >= 2` és nincs nyitott kérdés, a `pipeline.yaml` `auto_advance_when` kapuja alapján is átléphet, de a `Risks` szekcióban rögzítsd a `2`-es pontszám okát).

<!-- i18n-source-sha256: 10546e8e698286ed -->
