# Limitations

Truth Gate is an evidence-bound workflow, not a hallucination cure.

## Current Limits

- Final Claim Capture uses deterministic patterns and lexical matching. It can miss subtle claims.
- Source Span Binding checks that a span exists and is labeled direct or partial. It does not prove entailment.
- Local receipts are self-reported unless created by a protected runner.
- Mutation fixtures are useful but do not prove real-world generalization.
- Public-real scripted results are stronger than synthetic fixtures but weaker than real Codex transcripts.
- Unknowns are expected in real tasks. A zero unknown rate can be a sign of overconfidence.

## Not Promised

Truth Gate does not promise:

- eliminating hallucinations
- proving every claim automatically
- cryptographic auditability for local runs
- replacing human review for high-risk release decisions
- making every low-risk answer citation-heavy

## Healthy Failure Modes

- Block unsupported high-risk conclusions.
- Downgrade uncertain material claims to `unknown`.
- Ask for user context when private assumptions matter.
- Preserve alpha decisions when evidence is incomplete.
