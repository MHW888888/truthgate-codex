# False Absence

Demonstrates: no scope, no absence.

Run:

```powershell
python ..\..\scripts\validate_claim_ledger.py claim_ledger_missing_scope.json
```

Expected: validation fails because the absence claim lacks searched scope, search method, query, and timestamp.
