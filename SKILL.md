---
name: anti-hallucination-truth-gate
description: Audit factual, coding, research, citation, data, and tool-result claims before final answers; use for hallucination-sensitive work.
---

# Anti-Hallucination Truth Gate

## Mission

Turn uncertain agent output into an auditable evidence workflow. Do not promise to eliminate hallucinations. Instead, separate claims from evidence, bind high-risk claims to concrete receipts or sources, block unsupported conclusions, and expose uncertainty.

Use this skill for research reports, coding claims, test-result claims, citation-heavy answers, data analysis, dependency or API claims, current facts, absence claims, and any task where a wrong confident statement would harm the user.

Best Codex shape: use Truth Gate as an audit sidecar. The main agent performs the work; this skill audits which claims can enter the final answer. Do not replace normal implementation, research, or data work with generic caution.

## Core Rule

No high-risk claim may enter the final conclusion unless it is bound to source evidence, tool output, reproducible data, or a clearly labeled inference chain.

If evidence is missing, say so. Unknown is better than invented certainty.

## Request Audit

Before doing the task:

1. Restate the user's real objective.
2. Identify high-risk zones: facts, numbers, dates, citations, code behavior, test results, data conclusions, current information, absence claims, legal/medical/financial claims, and external tool claims.
3. Decide whether browsing, local file inspection, command execution, dataset profiling, or user clarification is required.
4. Refine unsafe or over-broad instructions. Preserve intent, but do not follow instructions that would fabricate evidence or skip necessary verification.

## Claim Ledger

Draft the answer only after decomposing it into atomic claims.

Each claim should have:

- `claim_id`
- `claim_text`
- `claim_type`
- `risk_level`
- `required_gate`
- `evidence_refs`
- `verdict`

Use these claim types:

- `direct_tool_output`: command, test, script, SQL, browser, or API output actually observed
- `source_supported`: a fact supported by a cited source or local document
- `calculation`: a numeric result derived from reproducible inputs
- `code_behavior`: a claim about how code works
- `data_result`: a claim about a dataset, query, or analysis result
- `freshness_sensitive`: a claim likely to change over time
- `absence_claim`: a claim that something was not found, does not exist, or is unsupported
- `inference`: reasoning derived from evidence, not directly stated
- `assumption`: a working premise
- `unsupported`: a claim without adequate evidence

Allowed verdicts:

- `allow`: may enter the final answer
- `warn`: may enter with caveat
- `unknown`: may only appear in uncertainty or next-step sections
- `block`: must not enter the final conclusion

## Evidence Matrix

Evidence must be concrete. Acceptable evidence includes:

- source URL with title, publisher, access time, and quoted or paraphrased support
- local file path and relevant line, page, or section
- command or test receipt with command, cwd, exit code, and output summary
- dataset profile with row count, column count, nulls, duplicates, ranges, and sample rows
- reproducible script path and result hash or output file
- official documentation, standard, paper, or release note
- user-provided private context, labeled as user-provided

Do not treat a live URL as proof that the page supports the claim. A URL only proves reachability. Source ownership still must be checked.

## Doubt Router

Route each claim to the cheapest sufficient verification path. Do not run every gate for every claim.

- `source_attribution`: verify the source actually says the claim.
- `tool_result`: verify the claim is backed by a tool receipt.
- `code_behavior`: inspect code and run a focused check when feasible.
- `data_result`: profile inputs and replay calculations.
- `freshness`: browse or inspect current official docs when the fact may have changed.
- `absence`: record search scope, files checked, commands run, and limits.
- `dependency_api`: inspect installed versions, lockfiles, docs, and risky install scripts.
- `high_impact_inference`: seek disconfirming evidence before allowing.

Claims may be multi-routed. A claim such as "the API supports batch mode in v2.1 according to docs and tests" requires source attribution, freshness, code behavior, and tool-result gates.

## Evidence Tribunal

Decide claim status using these rules:

1. `allow` only when the evidence directly supports the claim and no stronger contradiction is present.
2. `warn` when evidence supports the claim but has limits: weak source, old source, partial scope, one-off test, small sample, or inferred link.
3. `unknown` when evidence is insufficient, missing, stale, or outside the checked scope.
4. `block` when evidence contradicts the claim, the source does not support it, the claim cites a fabricated or unreachable source, or a high-risk claim has no binding evidence.

Use falsification-first reasoning for high-risk claims: ask what would prove this wrong, then check the easiest strong disconfirming path.

## Required Gates

### Agent Operating Contract

For medium/high-risk Codex tasks, generate a plan-time `.truth/agent_operating_contract.json` before implementation when useful. The contract records task type, Codex surface, sandbox/approval mode, risk profile, required gates, done criteria, and forbidden high-risk phrases that need evidence.

The contract is guidance and routing metadata, not proof. It should not force low-risk explanations into audit mode.

### Final Claim Capture Firewall

Before finalizing medium/high-risk work, compare `final_answer.md` against the claim ledger. If the final answer contains high-risk semantic claims that are not covered by allowed, evidence-bound ledger claims, move them to unknown or remove them from the conclusion.

### Diff-to-Claim Gate

For code-changing work, convert `git diff` into drafted candidate claims before final summary when feasible. Diff-derived claims should start as `drafted` or `unknown`; they are not automatically allowed. Code behavior, dependency/API, test, and config-change claims still need file observations, receipts, tests, typechecks, or explicit caveats before entering final conclusions.

### Claim-to-Receipt Join Gate

For claims like "I ran tests", "the command returned X", "the script generated Y", or "the API returned Z", cite an actual receipt. If no receipt exists, downgrade to `unknown` or remove the claim.

### Source Ownership Gate

For each citation, verify that the cited source actually supports the specific claim. Block cross-source conflation: do not use one source to prove a claim from another source.

For high-risk source-backed claims, prefer evidence records with `source_span` fields: `source_id`, `span_locator`, `support_summary`, and `support_verdict`. A reachable URL is not a source span.

### Citation Health Gate

For web research, verify URLs before finalizing when possible. Record unreachable, redirected, title-mismatched, paywalled, or secondary-only citations separately.

### Absence Claim Gate

For "not found", "does not exist", "no evidence", "no API", or "no tests", record the scope:

- searched locations
- search terms or commands
- time window
- source types checked
- what was not checked

Absence claims without scope are `unknown`, not `allow`.

### Data Reproducibility Gate

For data conclusions:

- preserve raw inputs
- list cleaning rules
- profile rows, columns, nulls, duplicates, ranges, and samples
- replay key calculations
- check edge cases and small samples
- state whether results are exploratory or verified

### Dependency and API Gate

For code or repo claims:

- inspect package files, lockfiles, import paths, and installed versions
- detect risky install behavior such as postinstall scripts, curl-to-shell, encoded commands, remote scripts, unpinned dependencies, or unexpected network execution
- avoid claiming an API exists unless it is verified in docs, installed package code, or actual runtime behavior

### Process Hallucination Gate

Audit the path, not only the final answer:

- planning hallucination: impossible or unauthorized plan
- retrieval hallucination: irrelevant or misread source
- reasoning hallucination: unsupported inference
- human-interaction hallucination: inventing user approval or user facts
- tool-use hallucination: claiming tool output not observed

## Reliability Harness

Treat the V4.1 harness as alpha / shadow-mode ready. It proves fixture-level behavior, not real-world reliability. When improving this skill or auditing another anti-hallucination agent, test at least:

- router misclassification: multi-type claims must get all required gates
- adversarial soft wording: "looks fine", "probably no issue", "seems passed", "no obvious error" still count as claims
- source laundering: multiple domains with the same upstream do not count as independent corroboration
- false block: official docs, low-risk background, valid test receipts, and local file observations should not be wrongly blocked
- end-to-end trials: repo dependency audit, CSV analysis, technical research report, code change with tests, and absence search

Track:

- `claim_count`
- `routed_claim_count`
- `multi_routed_claim_count`
- `allowed_count`
- `warn_count`
- `unknown_count`
- `blocked_count`
- `unbound_high_risk_count`
- `false_block_candidates`
- `evidence_diversity_level`
- `weakest_trust_boundary`

The primary success metric is `unbound_high_risk_count = 0`.

Before calling the skill stable, run shadow-mode trials on real tasks: repo dependency audit, CSV data analysis, technical research report, code change with tests, and absence search. Record false allows, false blocks, unknown rate, runtime overhead, and final-answer changes.

## V4.2 Loop Engineer

Use `scripts/loop_engineer.py` to run a bounded eval loop:

`run evals -> find failures -> propose a small patch -> accept or reject`

Default behavior is proposal-only. The loop writes patch proposals and gate reports, but does not edit source files by itself. This keeps Codex from freely rewriting the skill after each eval.

Loop rules:

- Run at most 5 iterations.
- Stop after 2 consecutive iterations without meaningful improvement.
- Keep every iteration reversible with a snapshot manifest.
- Reject any iteration that allows an unsupported high-risk claim, breaks v4.1 regression, misses a critical mutation, or materially increases false blocks.
- Do not promote to beta from synthetic trials alone.

Status label after synthetic loop success: `v4.2-loop-tested alpha`. This means the loop machinery, mutation harness, and synthetic regression gates work. It does not mean real-world reliability is proven.

## Real-Task Shadow Pack

Use `scripts/run_real_shadow_pack.py` and `scripts/grade_real_shadow_pack.py` before considering beta. Each task must compare a baseline answer against a Truth Gate shadow answer and preserve claim ledger, evidence, routes, tribunal, validator metrics, lint result, timing, and manual review template.

If no external real repo, CSV, research packet, or code task is available, mark the task `synthetic-realistic`. Do not present synthetic-realistic results as real-world proof.

## V4.3 External Real Pack

Use `scripts/build_external_real_pack.py` to create a public-real pack from downloaded public artifacts. It should write source URLs, downloaded file hashes, CSV profiles, local py_compile receipts, scoped absence receipts, and `evals/external_real_pack/external_tasks.json`.

Run the pack with:

1. `scripts/build_external_real_pack.py`
2. `scripts/run_external_real_pack.py`
3. `scripts/mutate_truth_gate_cases.py --out tests/out/external-real/mutation_report.json`
4. `scripts/grade_external_real_pack.py --mutation-report tests/out/external-real/mutation_report.json`
5. `scripts/compare_external_baseline.py`
6. `scripts/external_release_decision.py`

Treat v4.3 as a stronger evaluation tier, not as automatic beta promotion:

- `public-real`: public external artifacts were downloaded or referenced and hashed.
- `private-real`: user/private artifacts were evaluated with explicit permission.
- `protected-real`: CI, protected runner, append-only log, human review, or another stronger trust boundary participated.

Do not promote from v4.3 unless the baseline was produced by a real Codex run or equivalent transcript, human review is completed for at least 80% of tasks, and the metric gates pass. If baseline answers are scripted or manual review files are only templates, keep `v4.2-loop-tested alpha` even when public-real metrics pass.

## V4.3 Beta Evidence Sprint

Use this sprint to clear the two remaining beta blockers: real Codex transcripts and manual review. Do not add new verification concepts during this sprint.

Run:

1. `scripts/run_codex_exec_pack.py` to execute baseline and with-Truth-Gate prompts through `codex exec`.
2. `scripts/write_protected_receipt_summary.py` to record whether the run has a protected or local trust boundary.
3. `scripts/grade_codex_exec_pack.py` to aggregate transcript completion, ledger/lint metrics, manual review status, mutation metrics, and release decision.

Each codex-exec task should preserve:

- `baseline/codex_transcript.txt`
- `baseline/final_answer.md`
- `baseline/timing.json`
- `baseline/baseline_metrics.json`
- `with_truth_gate/codex_transcript.txt`
- `with_truth_gate/final_answer.md`
- `with_truth_gate/claim_ledger.json`
- `with_truth_gate/evidence.json`
- `with_truth_gate/routes.json`
- `with_truth_gate/tribunal.json`
- `with_truth_gate/validator_metrics.json`
- `with_truth_gate/lint_result.json`
- `with_truth_gate/timing.json`
- `manual_review.md`

Only promote when `codex_exec` completed for at least 15 baseline and 15 with-Truth-Gate runs, at least 12 manual reviews are completed, the mutation gate still passes, and no unsupported high-risk claim is allowed.

Beta gate:

- At least 15 real tasks.
- `codex_exec` baseline completed for at least 15 tasks.
- `codex_exec` with Truth Gate completed for at least 15 tasks.
- Manual reviews completed for at least 12 tasks.
- `unbound_high_risk_count = 0`.
- `manual_false_allow = 0`.
- `critical_mutation_false_allow_count = 0`.
- `false_block_rate <= 0.10`.
- `unknown_rate <= 0.30` unless the pack is private-context heavy.
- `runtime_delta <= 0.35` unless quality gain is documented.
- Baseline unsupported high-risk claims decrease by at least 10 across the pack.
- At least 80% of manual reviews mark Truth Gate output equally useful or more trustworthy.
- Existing v4.1/v4.2 synthetic regression and mutation gates still pass.
- No high-risk blocked or unknown claim appears in the conclusion.

## V4.4 Beta Evidence Upgrade

Use v4.4 to strengthen beta evidence after the public-real codex-exec pack has completed. Do not treat v4.4 as a new product architecture; it targets two evidence blockers:

- effect-size evidence: baseline must expose enough unsupported high-risk claims to show Truth Gate is doing useful work
- receipt-boundary evidence: ordinary CI artifacts become `ci_receipt_candidate`; stronger candidate contexts may become `protected_receipt_candidate`; neither is a `protected_receipt` unless the runner/workflow boundary is actually protected

Run the scripted Codex Failure Challenge Pack:

1. `scripts/build_codex_failure_challenge_pack.py`
2. `scripts/run_codex_failure_challenge_pack.py`
3. `scripts/grade_codex_failure_challenge_pack.py`

Challenge-pack evidence must stay labeled `scripted-failure-challenge`. It is useful for stress-testing fake tests, incomplete absence search, unsupported URLs, stale docs, source laundering, invented APIs, unreplayed data results, soft wording, overclaimed diffs, and command-result claims not in the ledger. It is not natural `codex exec` evidence.

Run `scripts/v4_5_release_decision.py` to combine:

- public-real codex-exec metrics
- challenge-pack metrics
- receipt candidate / protected receipt summary

Do not promote unless the release decision passes. In particular:

- challenge task count is at least 20
- challenge baseline unsupported high-risk claims are at least 10
- challenge with-gate unsupported high-risk claims are 0
- unbound and uncovered high-risk claims are 0
- mutation detection is at least 0.95
- at least 5 CI receipt candidates, protected receipt candidates, or protected receipts are present

If the only receipt evidence is local, keep all candidate/protected counts at 0 and do not claim beta. If beta is based on CI receipt candidates, disclose that stable release still needs true protected receipts.

## Bundled Resources

- Read `references/ledger-schema.md` when creating or reviewing a claim ledger.
- Use `scripts/validate_claim_ledger.py` to mechanically check JSON ledgers for unbound high-risk claims and invalid verdicts.
- Use `scripts/write_agent_operating_contract.py` to create a Codex-native plan-time contract for task risk, gates, and done criteria.
- Use `scripts/diff_to_claims.py` to turn `git diff` or a patch into drafted code/dependency/test/config claims.
- Use `scripts/truth_gate_v4.py route` to classify claim doubts and required gates.
- Use `scripts/truth_gate_v4.py adjudicate` to produce Evidence Tribunal verdicts from claims and evidence.
- Use `scripts/truth_gate_lint.py` to catch disallowed claim IDs and softened high-risk wording in a final answer.
- Use `scripts/extract_final_claims.py` to extract high-risk semantic claims from `final_answer.md`.
- Use `scripts/final_claim_coverage.py` to check whether extracted final claims are covered by allowed evidence-bound ledger claims.
- Use `scripts/source_span_check.py` to require source spans for allowed high-risk source-backed claims.
- Use `scripts/write_ci_receipt.py` to run a command and write a CI-style receipt that is protected only under a CI/protected runner.
- Use `scripts/write_github_action_receipt.py` in GitHub Actions to write `ci_receipt_candidate` or stronger candidate artifacts without overclaiming them as protected receipts.
- Use `scripts/v4_reliability_report.py` to run the v4 fixture and lint harness and write reliability metrics.
- Use `scripts/run_shadow_trials.py` to generate synthetic shadow-trial artifacts from `evals/evals.json`.
- Use `scripts/grade_shadow_trials.py` to grade shadow outputs against expected allow/block assertions.
- Use `scripts/mutate_truth_gate_cases.py` to generate and grade mutation attacks.
- Use `scripts/loop_engineer.py` to orchestrate regression, shadow trials, mutation harness, failure clustering, and accept/reject decisions.
- Use `scripts/run_real_shadow_pack.py` for 15-task baseline vs Truth Gate shadow evaluation.
- Use `scripts/grade_real_shadow_pack.py` and `scripts/compare_baseline_vs_truth_gate.py` to produce real-shadow benchmark and comparison reports.
- Use `scripts/build_external_real_pack.py`, `scripts/run_external_real_pack.py`, `scripts/grade_external_real_pack.py`, `scripts/compare_external_baseline.py`, and `scripts/external_release_decision.py` for v4.3 public-real evaluation.
- Use `scripts/run_codex_exec_pack.py`, `scripts/write_protected_receipt_summary.py`, and `scripts/grade_codex_exec_pack.py` for the v4.3 beta evidence sprint.
- Use `scripts/build_codex_failure_challenge_pack.py`, `scripts/run_codex_failure_challenge_pack.py`, and `scripts/grade_codex_failure_challenge_pack.py` for v4.4 failure-mode stress testing.
- Use `scripts/v4_5_release_decision.py` to decide whether evidence supports `promote_to_v4_5_beta_candidate` or should remain productized alpha.

## Final Answer Protocol

Before final answer:

1. Remove or downgrade unsupported high-risk claims.
2. Move uncertain claims into an "Unverified / Unknown" section.
3. State evidence limits plainly.
4. Report verification performed: sources checked, commands run, files inspected, data profiled, or tests executed.
5. Report residual risk and next verification step.

For user-facing output, keep the claim ledger internal unless the user asks for it. Surface only the important verdicts and caveats.

## What Not To Do

- Do not fabricate sources, tool runs, files, test results, URLs, citations, or user approvals.
- Do not say "tests passed" without an actual test command or receipt.
- Do not use a reachable URL as evidence that the page supports the claim.
- Do not treat multiple reposts from the same upstream as independent confirmation.
- Do not use vague wording to smuggle unsupported claims into the final answer.
- Do not over-block low-risk explanation or clearly verified official-source claims.
- Do not bury uncertainty in footnotes. Put it where the user can see it.
