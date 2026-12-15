---
name: minimal-clean-change
description: >-
  Tiszta kódolási és minimális diff-elvek (Clean Code + Ponytail/YAGNI):
  olvasható nevek, kis függvények, réteg-szétválasztás, test-first TDD és
  nulla felesleges absztrakció.
---

# Minimális és Tiszta Kód (`minimal-clean-change`)

A legjobb kód az, amelyet nem kellett megírni — miközben minden szükséges részlet (hívók, tesztek, RLS-védelem, hibakezelés) hiánytalanul elkészül. Ha gyorsaság és tisztaság ütközik, válaszd a tiszta megoldást; ha kikerülhetetlen rövidítés kell, szigeteld el és jelöld így: `shortcut: <korlát>, <mikor kell kiváltani>`.

## 1. Mielőtt írsz (Scope felmérése)
- Olvasd el a Work Ordert, a `PLAN.md`-t és az érintett kódot.
- Listázd az összes hívót, tesztet, fixture-t, sémát és exportot, amit a változás érint — ez a valódi scope.
- Használd az első működő, legegyszerűbb opciót:
  1. Keresd meg, van-e már kész helper, service vagy UI komponens a repóban.
  2. Használd a Python/TS standard könyvtárat vagy a meglévő keretrendszert; ne vegyél fel új csomagot pár sor miatt.
  3. Kerüld az egyszer használatos wrapper osztályokat, felesleges típuskonverziókat és „jövőre jó lesz” opciókat.

## 2. Alapvető mérnöki szabályok
1. **Hagyd tisztábban a kódot**: javíts a gyenge elnevezéseken, bontsd szét a túl hosszú metódusokat és töröld az érintett területen maradt holt kódot.
2. **Olvasóra optimalizálj**: egyértelmű kontrollfolyam a trükkös egysorosok helyett.
3. **Beszédes nevek**: kerüld a `data`, `info`, `helper`, `util`, `handle`, `temp` neveket; a logikai változók legyenek predikátumok (`is_locked`, `has_tenant_access`), a gyűjtemények többes számúak.
4. **Kis, egyfeladatú függvények**: egy metódus egy absztrakciós szinten dolgozzon; 3 paraméter felett fontolj meg domain/value objektumot; ne kapcsolgass viselkedést boolean flag paraméterrel, ha két külön függvény tisztább.
5. **Absztrakciós szintek szétválasztása**: ne keverd az üzleti szabályt az SQL/Git/HTTP mechanikával (`router` → `service` → `model/git`).
6. **Explicit mellékhatások**: egy lekérdező függvény ne módosítson állapotot; a mutáció legyen egyértelmű a névből és a helyből.
7. **Sekély elágazások**: használj korai visszatérést (guard clause) mély `if/else` ágyazás helyett; a bonyolult feltételeket nevezd el predikátumként.
8. **A hibakezelés a dizájn része**: fail-fast érvénytelen állapotnál; soha ne nyeld el a kivételeket némán; válaszd szét a validációs (`422`), domain (`403`/`409`) és infrastruktúra-hibákat.
9. **Test-first (TDD) alapértelmezés**: hibajavításnál és új viselkedésnél először reprodukáló/bukó tesztet írj a valódi határon (lásd `test-quality-audit`), majd javíts; ha valami akadályozza a szigorú TDD-t, jelezd explicit módon.
10. **Biztonságból soha ne engedj**: a `tenant_id` / PostgreSQL RLS ellenőrzést, `Pydantic` határ-validációt, lock-kezelést és tranzakciós hibavédelmet tilos megkerülni.
11. **Kommentek**: csak a nem nyilvánvaló *miért*-et írd le egy sorban; a *mit* látszódjon a kódból.

## 3. Definition of Done (és őszinte zárás)
A feladat csak akkor kész, ha:
- a változás helyes, tiszta és a repó konvencióit követi,
- nincs duplikált logika vagy holt kód az érintett részen,
- minden új nem-triviális elágazás, állapotátmenet vagy biztonsági szabály teszttel fedett és zöld,
- a válaszod végén 1–2 sorban megnevezed, mit hagytál ki / nem ellenőriztél és milyen kockázat maradt.

<!-- i18n-source-sha256: 46d1e2a7a28b207d -->
