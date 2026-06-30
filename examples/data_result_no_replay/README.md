# Data Result Without Replay

Demonstrates: no replay, no data conclusion.

Run:

```powershell
python ..\..\scripts\validate_claim_ledger.py claim_ledger_bad_data_evidence.json
```

Expected: validation fails because a high-risk data result is backed only by a generic source URL.
