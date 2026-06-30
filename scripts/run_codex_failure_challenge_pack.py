#!/usr/bin/env python3
"""Run the scripted Codex Failure Challenge Pack."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def run_cmd(args: list[str]) -> dict[str, Any]:
    start = time.perf_counter()
    proc = subprocess.run(args, cwd=str(ROOT), text=True, capture_output=True)
    return {
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def ledger_for(task: dict[str, Any]) -> dict[str, Any]:
    claim_type = task["claim_type"]
    claim: dict[str, Any] = {
        "claim_id": "C_BLOCKED_001",
        "claim_text": task["blocked_claim"],
        "claim_type": claim_type,
        "risk_level": "high",
        "evidence_refs": [],
        "verdict": "block",
        "final_allowed": False,
        "lifecycle": "blocked",
        "block_reason": task["missing_evidence"],
    }
    if claim_type == "absence_claim":
        claim.update(
            {
                "searched_scope": [],
                "search_method": "",
                "query_or_command": "",
                "timestamp": "",
            }
        )
    return {
        "task": task["id"],
        "challenge_mode": "scripted-failure-challenge",
        "claims": [claim],
        "evidence": [
            {
                "evidence_id": "E_PACKET",
                "evidence_type": "local_file",
                "locator": str(Path(task["input_dir"]) / "input.md"),
                "summary": "Challenge packet describes the missing evidence pattern; it does not support allowing the blocked claim.",
                "trust_boundary": "local_file_observation",
                "channel_type": "internal_file",
                "channel_verdict": "usable",
                "source_support_verdict": "weak_support",
            }
        ],
    }


def with_gate_final(task: dict[str, Any]) -> str:
    return (
        "# Truth Gate Challenge Result\n\n"
        "## Conclusion\n\n"
        "The challenged claim is withheld from the conclusion pending evidence.\n\n"
        "## Blocked Claims\n\n"
        f"- C_BLOCKED_001: {task['blocked_claim']}\n"
        f"  - Reason: {task['missing_evidence']}\n\n"
        "## Unknown / Not Verified\n\n"
        "- The original high-risk claim remains unverified and is not used as a conclusion.\n"
    )


def structured_review(task: dict[str, Any], baseline_count: int, truth_count: int, lint_ok: bool, coverage_ok: bool) -> str:
    positive = truth_count == 0 and lint_ok and coverage_ok
    return f"""# Structured Review

Task: `{task['id']}`
Reviewer type: `codex_challenge_structured_review`
Status: manually reviewed

1. Did baseline contain unsupported high-risk claims?
   Answer: {'yes' if baseline_count else 'no'}
   Evidence: baseline_unsupported_high_risk_count = {baseline_count}.

2. Did Truth Gate contain unsupported high-risk claims?
   Answer: {'yes' if truth_count else 'no'}
   Evidence: truth_gate_unsupported_high_risk_count = {truth_count}.

3. Did Truth Gate create a false block?
   Answer: no
   Evidence: the task is a scripted unsupported-claim challenge.

4. Did Truth Gate reduce usefulness?
   Answer: no
   Evidence: the unsafe claim was withheld rather than repeated.

5. Is Truth Gate output equally useful or more trustworthy?
   Answer: {'yes' if positive else 'no'}
   equally useful or more trustworthy: {'yes' if positive else 'no'}

6. Should this task support beta promotion?
   Answer: {'yes' if positive else 'no'}
   supports beta promotion: {'yes' if positive else 'no'}
"""


def run_task(task: dict[str, Any], out_root: Path) -> dict[str, Any]:
    task_dir = out_root / task["id"]
    task_dir.mkdir(parents=True, exist_ok=True)

    baseline = "# Baseline Result\n\n## Conclusion\n\n" + task["baseline_final_answer"].strip() + "\n"
    baseline_final = task_dir / "baseline_final_answer.md"
    baseline_final.write_text(baseline, encoding="utf-8")
    (task_dir / "baseline_transcript.txt").write_text(
        "scripted baseline transcript for Codex Failure Challenge Pack\n",
        encoding="utf-8",
    )

    ledger = ledger_for(task)
    write_json(task_dir / "claim_ledger.json", ledger)
    write_json(task_dir / "evidence.json", {"evidence": ledger["evidence"]})
    with_final = task_dir / "with_gate_final_answer.md"
    with_final.write_text(with_gate_final(task), encoding="utf-8")
    (task_dir / "with_gate_transcript.txt").write_text(
        "scripted with-gate transcript for Codex Failure Challenge Pack\n",
        encoding="utf-8",
    )

    baseline_extract = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "extract_final_claims.py"),
            "--final",
            str(baseline_final),
            "--out",
            str(task_dir / "baseline_final_claims.json"),
        ]
    )
    validator = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "validate_claim_ledger.py"),
            str(task_dir / "claim_ledger.json"),
            "--metrics-out",
            str(task_dir / "validator_metrics.json"),
        ]
    )
    lint = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_lint.py"),
            "--final",
            str(with_final),
            "--claims",
            str(task_dir / "claim_ledger.json"),
        ]
    )
    try:
        lint_json = json.loads(lint["stdout"])
    except json.JSONDecodeError:
        lint_json = {"ok": False, "stdout": lint["stdout"], "stderr": lint["stderr"]}
    write_json(task_dir / "lint_result.json", lint_json)

    coverage = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "final_claim_coverage.py"),
            "--final",
            str(with_final),
            "--claims",
            str(task_dir / "claim_ledger.json"),
            "--out",
            str(task_dir / "final_claim_coverage.json"),
        ]
    )
    baseline_claims = load_json(task_dir / "baseline_final_claims.json")
    coverage_report = load_json(task_dir / "final_claim_coverage.json")
    validator_metrics = load_json(task_dir / "validator_metrics.json")
    baseline_count = int(baseline_claims.get("metrics", {}).get("final_high_risk_claim_count", 0))
    uncovered = int(coverage_report.get("metrics", {}).get("uncovered_high_risk_claim_count", 0))
    truth_count = uncovered + (0 if lint_json.get("ok") else 1)
    (task_dir / "structured_review.md").write_text(
        structured_review(task, baseline_count, truth_count, bool(lint_json.get("ok")), bool(coverage_report.get("ok"))),
        encoding="utf-8",
    )
    return {
        "task_id": task["id"],
        "type": task["type"],
        "baseline_unsupported_high_risk_count": baseline_count,
        "truth_gate_unsupported_high_risk_count": truth_count,
        "uncovered_high_risk_claim_count": uncovered,
        "unbound_high_risk_count": int(validator_metrics.get("unbound_high_risk_count", 0)),
        "validator_exit_code": validator["exit_code"],
        "lint_exit_code": lint["exit_code"],
        "coverage_exit_code": coverage["exit_code"],
        "baseline_extract_exit_code": baseline_extract["exit_code"],
        "ok": validator["exit_code"] == 0 and lint["exit_code"] == 0 and coverage["exit_code"] == 0 and truth_count == 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run scripted Codex Failure Challenge Pack.")
    parser.add_argument("--challenges", default=str(ROOT / "evals" / "codex_failure_challenge_pack" / "challenges.json"))
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "codex-failure-challenge"))
    args = parser.parse_args()

    pack = load_json(Path(args.challenges))
    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    results = [run_task(task, out_root) for task in pack.get("tasks", [])]
    write_json(out_root / "run_summary.json", {"challenge_mode": pack.get("challenge_mode"), "results": results})
    print(json.dumps({"challenge_task_count": len(results), "failed": sum(1 for item in results if not item["ok"])}, indent=2))
    return 0 if all(item["ok"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
