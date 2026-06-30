# Trust Boundaries

Truth Gate separates evidence usefulness from evidence protection.

## Labels

| Label | Meaning |
| --- | --- |
| `self_reported_receipt` | Local script or agent-produced output. Useful for review, not protected proof. |
| `local_file_observation` | Inspected files, diffs, logs, datasets, or generated local artifacts. |
| `external_source` | Web page, official docs, paper, dataset, or public package source. |
| `protected_receipt` | CI, hook, MCP/server runner, append-only log, or another runner the agent cannot directly rewrite. |
| `human_verified` | Human reviewer confirmed the observation. |

## Receipt Candidates

`ci_receipt_candidate` and `protected_receipt_candidate` are receipt metadata, not claim-ledger trust boundaries.

Use `ci_receipt_candidate` for ordinary GitHub Action or CI artifacts with run metadata and artifact hashes. Use `protected_receipt_candidate` only for stronger candidate contexts such as a protected ref, base-ref workflow, or pinned action path.

Candidate receipts may use:

```json
{
  "receipt_type": "ci_receipt_candidate",
  "trust_boundary": "ci_artifact_candidate"
}
```

Do not put `ci_artifact_candidate` or `protected_receipt_candidate` into claim-ledger evidence unless the validator is explicitly extended for that boundary. In normal claim ledgers, keep using the established labels above.

## Protected Receipt Minimum

A protected receipt should include:

```json
{
  "receipt_type": "protected_receipt",
  "runner": "github_action",
  "run_id": "...",
  "commit_sha": "...",
  "command": "pytest -q",
  "exit_code": 0,
  "stdout_summary": "...",
  "stderr_summary": "...",
  "artifact_hash": "...",
  "timestamp": "..."
}
```

Use `scripts/write_ci_receipt.py` in CI. It marks a receipt as protected only when an explicit trusted-runner signal is present, such as `CI_PROTECTED_RUNNER=true` or `TRUTH_GATE_PROTECTED_RECEIPT=true` plus `TRUTH_GATE_RECEIPT_CODE_SOURCE=trusted`, `base_ref`, `pinned_action`, or `external_runner`.

Plain `GITHUB_ACTIONS=true` is recorded as CI context, but it is not enough for `protected_receipt` when the receipt script comes from the checked-out PR workspace.

## Do Not Overclaim

- A local receipt is not unforgeable.
- A reachable URL is not source support.
- A source path is not a source span.
- A successful command is not semantic success unless the claim matches the command output.
