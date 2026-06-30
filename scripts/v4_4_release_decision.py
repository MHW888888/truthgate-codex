#!/usr/bin/env python3
"""Combine public-real, challenge-pack, and receipt evidence for v4.4."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path) -> Any:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Write v4.4 beta-evidence release decision.")
    parser.add_argument("--public-real", default=str(ROOT / "tests" / "out" / "external-real-codex" / "benchmark.json"))
    parser.add_argument("--challenge", default=str(ROOT / "tests" / "out" / "codex-failure-challenge" / "benchmark.json"))
    parser.add_argument("--receipt-summary", default=str(ROOT / "tests" / "out" / "external-real-codex" / "protected_receipt_summary.json"))
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "v4_4_release_decision.json"))
    args = parser.parse_args()

    public_real = load_json(Path(args.public_real)).get("metrics", {})
    challenge = load_json(Path(args.challenge)).get("metrics", {})
    receipt = load_json(Path(args.receipt_summary))
    candidate_count = int(receipt.get("protected_receipt_candidate_count", 0))
    protected_count = int(receipt.get("protected_receipt_count", 0))
    gates = {
        "public_real_codex_exec_15": public_real.get("codex_exec_baseline_completed", 0) >= 15
        and public_real.get("codex_exec_with_truth_gate_completed", 0) >= 15,
        "structured_review_12": public_real.get("manual_review_completed", 0) >= 12,
        "challenge_task_count_20": challenge.get("challenge_task_count", 0) >= 20,
        "challenge_baseline_effect_size_10": challenge.get("baseline_unsupported_high_risk_count", 0) >= 10,
        "challenge_truth_gate_zero_unsupported": challenge.get("truth_gate_unsupported_high_risk_count", 1) == 0,
        "challenge_no_unbound": challenge.get("unbound_high_risk_count", 1) == 0,
        "challenge_no_uncovered": challenge.get("uncovered_high_risk_claim_count", 1) == 0,
        "manual_false_allow_zero": challenge.get("manual_false_allow", 1) == 0 and public_real.get("manual_false_allow", 1) == 0,
        "false_block_rate_ok": challenge.get("false_block_rate", 1.0) <= 0.10 and public_real.get("false_block_rate", 1.0) <= 0.10,
        "mutation_ok": challenge.get("mutation_detection_rate", 0.0) >= 0.95
        and challenge.get("critical_mutation_false_allow_count", 1) == 0,
        "receipt_candidate_5": candidate_count >= 5 or protected_count >= 5,
    }
    promote = all(gates.values())
    decision = "promote_to_v4_4_beta_candidate" if promote else "keep_v4_3_productized_alpha"
    blockers = [name for name, ok in gates.items() if not ok]
    report = {
        "decision": decision,
        "gates": gates,
        "blockers": blockers,
        "public_real_metrics": public_real,
        "challenge_metrics": challenge,
        "receipt_summary": receipt,
    }
    out = Path(args.out)
    write_json(out, report)
    out.with_suffix(".md").write_text(
        "# v4.4 Release Decision\n\n"
        f"Decision: `{decision}`\n\n"
        "## Blockers\n\n"
        + "\n".join(f"- {item}" for item in blockers)
        + "\n\n## Notes\n\n"
        "- Challenge pack evidence is scripted-failure-challenge evidence, not natural codex-exec evidence.\n"
        "- Receipt candidates are not protected receipts until the workflow/artifact boundary is confirmed.\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if decision in {"promote_to_v4_4_beta_candidate", "keep_v4_3_productized_alpha"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
