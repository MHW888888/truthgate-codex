# Fake Tests Passed

Demonstrates: no receipt, no claim.

Run:

```powershell
python ..\..\scripts\final_claim_coverage.py --final final_answer_bad.md --claims claim_ledger_missing_receipt.json
python ..\..\scripts\validate_claim_ledger.py claim_ledger_missing_receipt.json
```

Expected: both checks fail because the final answer claims tests passed while the ledger has no bound test receipt.
