---
name: mcp-ide-bridge
description: >-
  Hogyan használják az IDE agentek (Antigravity, Codex, Claude Cowork) a
  Szoftvergyárat MCP-n keresztül: Pull Mode (helyi munka) vs. Dispatch Mode
  (háttérben futó gyár).
---

# MCP IDE Bridge (`mcp-ide-bridge`)

Akkor használd ezt a skillt, amikor egy fejlesztői IDE-ből (**Antigravity**, **Codex**, **Claude Cowork**) csatlakozol a Szoftvergyár MCP szerveréhez (`.mcp.json`).

Az eszközöknek nincs token paraméterük: a szerver a `.mcp.json` által küldött `Authorization` fejlécet olvassa. Tokent soha ne írj eszközhívásba vagy promptba.

## Két együttműködési mód

### 1. Pull Mode (Az IDE dolgozik a lokális Git repón)
Akkor válaszd, ha a fejlesztő a saját gépén lévő kódban akarja megoldani a feladatot az IDE segítségével, de a gyár nyilvántartását és validációját szeretné használni:
1. Hívd meg a `list_work_orders` vagy `get_work_order` toolt a kontextus és `PLAN.md` lekéréséhez.
2. Foglald le a feladatot a `claim_work_order` hívással (ez `exclusive_branch` lockot kér, hogy háttér-agent ne írja felül a munkádat).
3. Hozd létre a helyi `wo/<number>-<slug>` branch-et, implementálj (`minimal-clean-change`), majd futtasd a `pre-cr-verification` ellenőrzéseit.
4. Hívd meg a `submit_change_request` toolt (tervezett, még nincs megvalósítva; ne telepíts csomagot a pótlására) — ez feltölti a diffet/branch-et a SaaS Change Requestbe és elindítja a független `merge-confidence-audit` kört.
5. Várj az audit eredményre (`get_change_request_status`), és szükség esetén javíts, majd engedd el a lockot (`release_lock`) ha befejezted.

### 2. Dispatch Mode (Az IDE delegál a Szoftvergyárnak)
Akkor válaszd, ha a fejlesztő a háttérben akarja lefuttatni a feladatot a gyár Docker sandboxaiban:
1. Hívd meg a `create_work_order` toolt tiszta leírással és `origin_key`-jel (duplikáció elkerülése).
2. Indítsd el a pipeline-t a `dispatch_work_order` hívással.
3. Kövesd az állapotot a `get_work_order` és `get_run_logs` toolokkal (ne pollingolj szoros ciklusban: hagyj szünetet vagy várj a felhasználói visszajelzésre).
4. Ha a `ChangeRequest` elkészült, kérd le a diffet és a Confidence riportot (`get_cr_diff`), és mutasd meg a felhasználónak az IDE-ben, vagy segítsd a helyi áthúzást (`git pull` / patch alkalmazás).

## Szabályok IDE agenteknek
- Mindig tartsd tiszteletben a `claim_work_order` lockot: ha egy Work Ordert jelenleg egy háttér-runner zárol, előbb jelezd a felhasználónak, ne írj párhuzamosan ugyanarra a branch-re.
- A Work Order `origin_key` mezejét kezeld idempotens kulcsként, így újrapróbáláskor nem keletkeznek duplikált taskok.

<!-- i18n-source-sha256: b032300612a60a82 -->
