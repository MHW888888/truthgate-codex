# Truth Gate Contract

Use `$anti-hallucination-truth-gate` for high-risk claims.

No receipt, no test claim.
No scope, no absence claim.
No span, no citation claim.
No replay, no data conclusion.
No protected run, no trusted test result.

High-risk claims include:

- tests passed, command output, generated files
- code behavior, API availability, dependency safety
- data conclusions, counts, calculations
- citation-backed or current facts
- absence claims such as "not found", "does not exist", "no risk"

Before final answer:

- Put material high-risk claims in `.truth/claim_ledger.json` when using medium/high friction.
- Run final-answer lint or coverage when the answer contains high-risk claims.
- Keep blocked or unknown high-risk claims out of conclusions.
- Put uncertainty under "Unknown / Not verified".

Suggested commands:

```powershell
python scripts\write_agent_operating_contract.py --task-type code_change_with_tests
python scripts\diff_to_claims.py --out .truth\diff_claims.json
python scripts\final_claim_coverage.py --final final_answer.md --claims .truth\claim_ledger.json
```

Done when:

- high-risk final claims are ledger-covered
- test claims bind to receipts
- code behavior claims bind to diff, file observation, or tests
- absence claims include searched scope and limits
- source claims bind to source spans when high-risk
