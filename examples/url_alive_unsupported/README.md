# URL Alive Unsupported

Demonstrates: no span, no citation.

Run:

```powershell
python ..\..\scripts\source_span_check.py --claims claim_ledger_missing_span.json
python ..\..\scripts\source_span_check.py --claims claim_ledger_with_span.json
```

Expected: the missing-span ledger fails; the span-bound ledger passes.
