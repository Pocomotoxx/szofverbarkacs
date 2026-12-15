# Work Order Pontozási Rubrika (1–3 skála)

Minden részpontszám egész szám `1`-től `3`-ig (`3` = jó, `2` = részleges, `1` = blokkoló).

## 1. Clarity (Tisztaság)
A cél, a scope és a kész-definíció egyértelműsége (nem azonos azzal, hogy az agent meg tudja-e csinálni — az a Complexity).
- **3**: A cél, a scope és a kész-kritérium eldöntött. A terv valós fájlokra és viselkedésre hivatkozik, nincs nyitott választás.
- **2**: A cél világos, de 1–2 választás nyitott (scope határ, hiba-viselkedés vagy jogosultsági szabály). Írj első vázlat `PLAN.md`-t, és kérj pontosítást.
- **1**: Nem egyértelmű, minek kell változnia. **Ne írj `PLAN.md`-t**; csak a pontszámokat és a tisztázó kérdéseket publikáld.

## 2. Complexity (Egyfutásos megvalósíthatóság)
A kódbázisban látottak alapján ítéld meg, befér-e egyetlen 25 perces sandbox futásba irányítás nélkül:
- **3**: Jól behatárolt változás, létező minta található a repóban, kevés érintett réteg.
- **2**: Egy futásba befér, de több réteget érint (pl. Alembic RLS migráció + FastAPI + React UI), vagy egy ízlés-/termékdöntés még határterület.
- **1**: Túl nagy egy futáshoz, íratlan kontextust igényel, vagy nagy kockázatú/visszafordíthatatlan (auth, RLS átalakítás, számlázás) emberi jóváhagyási lépés nélkül.

### Kalibráció
- Indulj `3`-ról egy körülhatárolt, létező mintájú feladatnál; csak konkrét, kódban talált okkal csökkentsd.
- Ne a leírás hosszát, hanem az érintett határfelületeket (seams) számold.
- Ha `Complexity == 1`, légy egyenes: nevezd meg a szűkebb scope-ot ennél a Work Ordernél, és kérj jóváhagyást (ne bontsd szét új Work Orderekre önhatalmúlag).

## 3. Verifiability (Ellenőrizhetőség)
Igazolható-e automatikusan a sandboxban, hogy a változás teljesíti az elfogadási kritériumokat:
- **3**: A sandboxban futtatható tesztek (`pytest`, `vitest`, `ruff`, `mypy`) lefedik az összes elfogadási kritériumot.
- **2**: A meglévő/írható tesztek csak részben fedik le; nevezd meg pontosan, mi igényel emberi ellenőrzést.
- **1**: Nincs elérhető ellenőrzés a lényegi viselkedésre.

*(Megjegyzés: önmagában egy hiányzó meglévő teszt nem rontja a pontszámot, ha az implementáló agent meg tudja írni és futtatni a sandboxban.)*

## Pontszám-emelő lépések
- Vágd le a kockázatos, nem kért mellékfunkciót a scope-ból.
- Alakíts át egy nyitott döntést explicit specifikációs döntéssé.
- Írj elő reprodukáló bukó tesztet első lépésként bugfixhez.
- Tedd a kockázatos lépést emberi kapu mögé, a többit tartsd meg az agentnek.

## Pontszám-összefoglaló szabályok
- Minden dimenzióhoz **egyetlen mondat, legfeljebb 14 szóban**, amely megnevezi az egyetlen döntő tényt.
- Ne láncolj listákat, ne ismételd a számot, és ne keverd a dimenziókat (Clarity = hiányzó döntés; Complexity = méret/kockázat; Verifiability = bizonyítás).

<!-- i18n-source-sha256: ee5ac4f1583078ac -->
