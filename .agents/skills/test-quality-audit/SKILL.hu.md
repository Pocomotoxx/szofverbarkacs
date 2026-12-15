---
name: test-quality-audit
description: >-
  Hárommódú teszt-minőségi kapu és audit: új tesztek íráskori szűrése
  (Authoring Gate), szemét-minták (Junk Patterns) felderítése, megőrzési
  küszöb és bizonyíték-alapú törlés.
---

# Teszt-minőségi Audit (`test-quality-audit`)

Használd ezt a skillt új tesztek írásakor (**Authoring Gate**), Change Request auditáláskor (**Audit Mode**) és az ütemezett `intake-sentinel` futása során (**Sweep Mode**). A cél a magas bizalmi érték, nem a tesztek számának növelése vagy vakon történő törlése.

## 1. Authoring Gate (Új teszt írása előtt kötelező!)

Mielőtt bármilyen új tesztet felveszel, válaszold meg mind a 4 kérdést (ha bármelyikre nincs válasz, ne add hozzá a tesztet):
1. Mely megfigyelhető viselkedést, biztonsági invariánst (pl. RLS) vagy független szerződést véd a teszt?
2. Milyen valós regresszió okozná, hogy elbukik?
3. Miért nem fogja meg ugyanezt a meglévő lefedettség a legerősebb réteghatáron? (Részesítsd előnyben a meglévő `@pytest.mark.parametrize` vagy `it.each` táblázat bővítését.)
4. Igényel-e olyan termelési segéd-exportot, flaget vagy injection hookot, amit egyetlen éles hívó sem használ? (Ha igen, mozgasd a tesztet a valódi határra!)

Hibajavítási regressziós tesztnek **bizonyíthatóan el kell buknia** a javítás előtti kódon a várt okból, és át kell mennie a javítás után.

## 2. Szemét-minták (Junk Patterns — Tilos új tesztben, keresendő auditban)

- **Asszerció nélküli** „csak fusson le” coverage próbák.
- **Ön-összehasonlítások** és identitás-másolók (pl. a tesztált függvény maga állítja elő az elvárt értéket).
- **Forráskód-, import- vagy string-grep tesztek** a viselkedés tesztelése helyett.
- **Túl-mockolt adatbázis / RLS**: olyan teszt, amely bemockolja az SQLAlchemy sessiont vagy kikerüli az RLS policyt, ahelyett hogy valódi PostgreSQL session contextet (`app.current_tenant_id`) használna.
- **Túl-mockolt `GitService`**: `subprocess.run` mockok használata valódi ideiglenes `git init` repó és worktree helyett.
- **Negatív kontroll, amely rossz okból megy át**: pl. egy jogosultsági teszt azért ad `403`/`422`-t, mert egy korábbi validációs hiba elkaszálta, nem az RLS/RBAC kapu.
- **Túl-implementációhoz kötött teszt**: elbukik egy viselkedést megőrző refaktoráláskor, mert belső metódushívási sorrendet vagy privát függvényt rögzít.
- **Test-only termelési kapuk / holt kód**: olyan exportok vagy bypass flagek, amelyeknek csak teszt hívójuk van.
- **Flaky időzítés**: `time.sleep(...)` vagy nem-determinisztikus várakozás `asyncio.Event` / határidős poll helyett.
- **Félrevezető név vagy fixture**: a teszt neve többet ígér (pl. „elutasítja a másik bérlőt”), mint amit a bemenet ténylegesen ellenőriz.

## 3. Megőrzési Küszöb (Retention Bar — Soha ne töröld vakon!)

Tartsd meg a tesztet, ha függetlenül véd egy publikus API/OpenAPI szerződést, JSON sémát (`.factory/schemas/`), Alembic migrációt, PostgreSQL RLS policy-t, lock-sorrendet, token/költség elszámolást vagy reprodukálható regressziót.
- Ha egy meglévő teszt elbukik a `main` ágon: kezeld lehetséges termékhihaként, reprodukáljad és javítsd a tulajdonos kódot — soha ne töröld a tesztet a zöld build kedvéért!

## 4. Bizonyíték-követelmény (Audit & Törlés előtt)

Minden törlésre vagy átírásra jelölt tesztnél dokumentáld:
- pontos tesztnév és `fájl:sor` hely,
- milyen valós hibát képes (vagy nem képes) elkapni,
- van-e nem-teszt hívója az érintett termelési kódnak,
- melyik erősebb határ-teszt váltja ki,
- fókuszált ellenőrző parancs (`pytest ...` / `vitest ...`).

<!-- i18n-source-sha256: 0a82a8fa59f7ca19 -->
