# Merge Confidence Audit Rubric

> Hungarian: [`audit-rubric.hu.md`](audit-rubric.hu.md)

## Overall levels
- **HIGH (green — ready to merge)**: no `critical` finding, sandbox tests green, every dimension fine; at most minor `info` notes.
- **MEDIUM (yellow — human attention advised)**: no `critical` defect, but there are `warning`s (e.g. missing edge-case test, non-trivial migration, mild scope growth).
- **LOW (red — blocked)**: at least one `critical` defect (e.g. missing RLS/`tenant_id` protection, blocking bug, data-loss risk, weakened test assertion or failing mandatory check).

## Required JSON output schema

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
      "title": "Short summary",
      "detail": "Precise explanation and suggested fix."
    }
  ]
}
```
