# Merge Confidence Audit Rubrika

## Összesített szintek
- **HIGH (Zöld — Merge-re kész)**: Nincs `critical` találat, a sandbox tesztek zöldek, minden dimenzió rendben van, esetleg csak minor `info` észrevétel van.
- **MEDIUM (Sárga — Emberi figyelem ajánlott)**: Nincs `critical` hiba, de van `warning` (pl. hiányzó edge-case teszt, nem triviális migráció vagy enyhe scope-bővülés).
- **LOW (Piros — Blokkolva)**: Legalább 1 `critical` hiba (pl. hiányzó RLS/`tenant_id` védelem, blokkoló bug, adatvesztés kockázat, gyengített teszt-asszerció vagy bukó kötelező ellenőrzés).

## Kötelező JSON kimeneti séma

```json
{
  "head_sha": "0123456789abcdef0123456789abcdef01234567",
  "confidence": "high | medium | low",
  "ship_recommendation": "approve | review_carefully | request_changes",
  "dimensions": {
    "correctness": "pass | warn | fail",
    "tenant_security": "pass | warn | fail",
    "performance": "pass | warn | fail",
    "reversibility": "pass | warn | fail",
    "scope_adherence": "pass | warn | fail"
  },
  "findings": [
    {
      "severity": "critical | warning | info",
      "dimension": "tenant_security",
      "file": "backend/app/api/orders.py",
      "line": 48,
      "title": "Rövid összefoglaló",
      "detail": "Pontos magyarázat és javasolt javítás."
    }
  ]
}
```

<!-- i18n-source-sha256: d82505d551d35fa9 -->
