# Protected Receipt Candidates

Truth Gate distinguishes local receipts, CI artifact candidates, protected-receipt candidates, and truly protected receipts.

## Boundaries

```text
self_reported_receipt
  Local command or script output. Useful for review, but the agent can edit it.

ci_receipt_candidate
  A GitHub Action or CI artifact with run metadata and artifact hash. Useful beta-candidate evidence, but not protected.

protected_receipt_candidate
  A CI artifact from a stronger boundary such as a protected branch, base-ref workflow, or pinned action path. Still not stable proof.

protected_receipt
  A receipt produced by a trusted runner, base-ref workflow, pinned external action, append-only service, MCP/server runner, or another boundary the agent cannot directly modify.
```

Ordinary `GITHUB_ACTIONS=true` is not enough to claim `protected_receipt`.

## Candidate Receipt Fields

Each candidate receipt records:

- `receipt_type`
- `runner`
- `workflow`
- `run_id`
- `run_attempt`
- `commit_sha`
- `job_name`
- `command`
- `expected_exit_code`
- `exit_code`
- `stdout_summary`
- `stderr_summary`
- `artifact_hash`
- `timestamp`
- `trust_boundary`

## Current Policy

Use `scripts/write_github_action_receipt.py` in GitHub Actions to produce `ci_receipt_candidate` receipts.

It produces `protected_receipt_candidate` only when there is an explicit stronger candidate signal such as a protected ref or `TRUTH_GATE_PROTECTED_RECEIPT_CANDIDATE=true`.

Only upgrade to `protected_receipt` when both are true:

- `CI_PROTECTED_RUNNER=true` or `TRUTH_GATE_PROTECTED_RECEIPT=true`
- `TRUTH_GATE_RECEIPT_CODE_SOURCE` is one of `trusted`, `base_ref`, `pinned_action`, or `external_runner`

If those signals are absent, release reports must keep:

```text
protected_receipt_count = 0
```

CI receipt candidates may support beta-candidate evidence when at least five distinct gate receipts exist. They are not stable-release audit proof by themselves.
