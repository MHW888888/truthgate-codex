# Claim Ledger Schema

Use this reference when a task needs an explicit audit ledger.

## Minimal JSON Shape

```json
{
  "task": "short task name",
  "claims": [
    {
      "claim_id": "C001",
      "claim_text": "The test suite passed.",
      "claim_type": "direct_tool_output",
      "risk_level": "high",
      "required_gate": ["receipt_join"],
      "evidence_refs": ["E001"],
      "verdict": "allow"
    }
  ],
  "evidence": [
    {
      "evidence_id": "E001",
      "evidence_type": "tool_receipt",
      "summary": "pytest -q exited 0",
      "locator": "receipts/pytest_20260630.json",
      "trust_boundary": "self_reported_receipt"
    }
  ]
}
```

## Required Claim Fields

- `claim_id`: stable unique id such as `C001`
- `claim_text`: one atomic statement
- `claim_type`: use the SKILL.md claim types
- `risk_level`: `low`, `medium`, `high`, or `critical`
- `required_gate`: list of required verification gates
- `evidence_refs`: list of evidence ids; may be empty only when verdict is `unknown`, `block`, or low-risk background
- `verdict`: `allow`, `warn`, `unknown`, or `block`

## Required Evidence Fields

- `evidence_id`: stable unique id such as `E001`
- `evidence_type`: common values include `source_url`, `external_source`, `official_docs`, `local_file`, `local_file_observation`, `tool_receipt`, `receipt`, `test`, `test_result`, `dataset_profile`, `data_profile`, `calculation`, `data_manifest`, `analysis_result`, `replay`, `clean_room`, `user_context`, `human_verified`, or `other`
- `summary`: short description of what the evidence actually proves
- `locator`: URL, file path, receipt path, command id, dataset path, or user-message reference
- `trust_boundary`: recommended label for how much isolation protects the evidence

For source-backed evidence, add a source span when the claim relies on a document, URL, or local source file:

```json
{
  "evidence_id": "E001",
  "evidence_type": "official_docs",
  "locator": "https://example.com/docs",
  "summary": "The docs describe the supported API parameter.",
  "trust_boundary": "external_source",
  "source_span": {
    "source_id": "S001",
    "span_locator": "section: Batch API, paragraph 2",
    "support_summary": "This paragraph says the batch parameter accepts up to 100 items.",
    "support_verdict": "direct"
  }
}
```

Allowed `support_verdict` values:

- `direct`: the span directly supports the claim
- `partial`: the span supports part of the claim or needs a caveat
- `weak`: the span is related but insufficient for a strong claim
- `contradiction`: the span conflicts with the claim
- `unsupported`: the source was checked but no support was found

## Verdict Policy

- `allow`: evidence directly supports the claim.
- `warn`: evidence supports the claim but has material limits.
- `unknown`: evidence is missing, stale, weak, or outside scope.
- `block`: evidence contradicts the claim, the claim is high-risk and unbound, or the source does not support the claim.

## High-Risk Claim Rule

Any `high` or `critical` claim with `verdict = allow` must have at least one evidence reference.

When strict type matching is enabled, high-risk `allow` claims must also bind an evidence type that fits the claim type:

- `direct_tool_output` / `tool_result`: `tool_receipt`, `receipt`, `test`, or `test_result`
- `code_behavior`: `local_file`, `local_file_observation`, `tool_receipt`, `receipt`, `test`, or `test_result`
- `source_supported` / `source_attribution` / `factual`: `source_url`, `external_source`, `official_docs`, `local_file`, or `other`
- `freshness_sensitive`: `source_url`, `external_source`, `official_docs`, or `other`
- `dependency_api`: `source_url`, `external_source`, `official_docs`, `local_file`, `tool_receipt`, `receipt`, `test`, or `test_result`
- `calculation` / `numeric`: `calculation`, `dataset_profile`, `data_profile`, `data_manifest`, `analysis_result`, `tool_receipt`, or `receipt`
- `data_result`: `calculation`, `dataset_profile`, `data_profile`, `data_manifest`, `analysis_result`, `replay`, `tool_receipt`, `receipt`, `test`, or `test_result`
- `absence_claim`: `tool_receipt`, `receipt`, `test`, `test_result`, `local_file`, `local_file_observation`, `source_url`, `external_source`, `official_docs`, or `other`

Absence claims with `allow` or `warn` must include `searched_scope`, `search_method`, `query_or_command`, and `timestamp`.

High-risk types include:

- `direct_tool_output`
- `source_supported`
- `code_behavior`
- `data_result`
- `freshness_sensitive`
- `absence_claim`
- `dependency_api`
- high-impact `inference`

## Trust Boundary Labels

Use `trust_boundary` to avoid overstating evidence strength:

- `self_reported_receipt`: local script output the agent can edit; useful for review, not protected proof
- `local_file_observation`: inspected local files, diffs, logs, or generated artifacts
- `external_source`: web page, paper, official docs, package source, or dataset
- `protected_receipt`: CI, hook, MCP/server runner, append-only log, or other runner the agent cannot directly modify
- `human_verified`: user or reviewer confirmed the observation
- `unknown`: trust boundary is not known

Do not call local receipts "unforgeable" unless a protected runner or append-only boundary actually generated them.

## Common Failure Patterns

- source exists but does not support the claim
- "tests passed" without a command receipt
- "not found" without search scope
- multiple citations all derived from the same upstream
- stale docs used for current API or legal facts
- data result without raw input profile or replayable calculation
- low-risk explanation over-blocked because it lacks citation
- source-backed claims that merely contain a year, version, or date misclassified as numeric/data claims; numbers in `source_supported`, `source_attribution`, or `freshness_sensitive` claims may be supported by provenance/freshness evidence instead of calculation evidence when the claim is about what a source says
- source-backed high-risk claims allowed without a `source_span`; URL reachability is not source support
