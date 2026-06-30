# Codex Integration

Truth Gate works best as an audit sidecar, not as a replacement for normal Codex work.

## Recommended Split

```text
Codex main agent:
  implement, inspect files, run commands, analyze data, draft answer

Truth Gate:
  audit high-risk claims, bind evidence, route doubts, block unsupported conclusions

Final composer:
  include allowed claims, caveat warnings, move unknowns out of conclusions
```

## AGENTS.md Contract

Keep repo instructions short:

```markdown
# Agent Verification Contract

Use `$truth-gate` or `$anti-hallucination-truth-gate` for hallucination-sensitive work.

High-risk claims include tests passed, command output, code behavior, dependency/API availability, data conclusions, current facts, citation-backed claims, and absence claims.

Do not put high-risk claims in the final answer unless they are bound to evidence.
Unknown is better than invented certainty.
```

## Codex-Exec Batch

Use resumable batches:

```powershell
python scripts\run_codex_exec_pack.py --resume --max-tasks 1 --skip-completed
python scripts\grade_codex_exec_pack.py
python scripts\write_protected_receipt_summary.py
python scripts\write_codex_exec_preflight_report.py --check quick_validate=pass --check compileall=pass --check v4_backtest=pass
```

Run 1-3 tasks at a time. Do not fabricate transcripts if a usage limit interrupts the pack.

## Verifier Subagent

Use a verifier subagent for high-risk reviews:

```text
You are the Truth Gate verifier.
Do not implement features or rewrite code.
Audit claims, evidence, receipts, absence scope, source ownership, and final-answer coverage.
Return allowed, blocked, unknown, missing evidence, required final edits, and residual risk.
```

The main agent must inspect the verifier evidence before trusting it.
