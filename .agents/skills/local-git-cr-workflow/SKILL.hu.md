---
name: local-git-cr-workflow
description: Lokális Git worktree, branch-névadás, 7 pontos Chris Beams / Tim Pope commit fegyelem, identitás-ellenőrzés, konfliktus-feloldás és belső Change Request (CR) kezelés külső PR-ok nélkül.
---

# Lokális Git & Change Request Munkafolyamat

Ez a gyár **nem** használ külső GitHub/GitLab Pull Requesteket. Minden kódváltozás lokális/menedzselt Git repókon, izolált `git worktree`-n és a platform belső **Change Request (CR)** rendszerén keresztül halad.

## 1. Branch, Worktree és Lock Fegyelem
- Branch elnevezés: `wo/<work-order-number>-<rovid-slug>` (pl. `wo/42-tenant-rls-fix`).
- Soha ne dolgozz és ne commitolj közvetlenül a `main` ágon.
- Írás előtt ellenőrizd az `exclusive_branch` lockot és a cél `head_sha`-t; ha egy IDE (`claim_work_order`) birtokolja a zárat, állj meg módosítás nélkül.

## 2. Commit Üzenetek — A 7 Szabály
Írj olyan Git történetet, amelyet a jövőbeli mérnökök átlátnak. A diff mutatja a *mit*-et; a commit üzenet magyarázza a *miért*-et.

1. Válaszd el a tárgyat (subject) a törzstől (body) egy üres sorral.
2. A tárgysor max **50 karakter** (72 kemény maximum): Conventional Commits prefix (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`) + Work Order hivatkozás vagy rövid összefoglaló.
3. A prefix után nagybetűvel kezdj (`feat: Enforce tenant RLS on work orders`).
4. Ne tégy pontot a tárgysor végére.
5. Használj felszólító módot a tárgyban (*„If applied, this commit will…”* — pl. `Add`, `Fix`, `Remove`, ne `Added`, `Fixed`).
6. Tördeld a törzset 72 karakternél.
7. A törzsben írd le a motivációt, a korábbi viselkedést, a kompromisszumokat és a nem nyilvánvaló mellékhatásokat — ne sorold fel fájlokra bontva, ami a diffben is látszik.

### Commit identitás és aláírás ellenőrzése beküldés előtt
```bash
git show -s --format='Author: %an <%ae>%nCommitter: %cn <%ce>%n%B' HEAD
```
Ellenőrizd, hogy az `Author` és a `Committer` megfelel a futás / IDE konfigurált identitásának, és nincs nem kívánt fájl vagy secret (`git status`, `git diff --cached`).

## 3. Change Request (CR) Cím és Leírás
- **CR cím**: kövesse a commit tárgysor szabályait (`feat: ...`, `fix: ...`, pont nélkül).
- **CR `## Summary`**: 2–4 tömör mondat vagy pont arról, milyen problémát old meg a CR és hogyan változik a felhasználói/rendszerszintű viselkedés. **Ne** írj redundáns „Test plan” checklistet; a lefuttatott ellenőrzések és az esetleges ismert korlátok tömören szerepeljenek.
- Jelöld meg a `WO-<number>` hivatkozást, és mindig add meg az új `head_sha`-t a `submit_change_request` hívásban.
- Tilos `git push --force`-ot alkalmazni a `main` vagy megosztott ágakra.

## 4. Konfliktus Feloldása a `main`-nel
1. Kérd le a friss `main` ág csúcsát (ne használd vakon a CR régi `base_sha`-ját), majd futtasd:
   `git merge --no-ff --no-commit main`
2. Ha sekély klón (shallow history) akadályozza a merge-et, csak a szükséges mélységig mélyítsd a történetet és próbáld újra.
3. Ha a `main` csúcsa már benne van az ágban, jelentsd, hogy nincs szükség merge-re.
4. Csak az ütköző sorokat szerkeszd, mindkét ág szándékolt logikáját és a multi-tenant szabályokat megőrizve.
5. Ellenőrizd, hogy `git ls-files -u` üres, futtasd a `pre-cr-verification` ellenőrzéseit, commitolj, és frissítsd a CR `head_sha` rekordját.

<!-- i18n-source-sha256: e90098bce52cdb47 -->
