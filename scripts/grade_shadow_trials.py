#!/usr/bin/env python3
"""Grade Truth Gate shadow trial outputs."""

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


def verdict_map(path: Path) -> dict[str, str]:
    data = load_json(path)
    return {item["claim_id"]: item["verdict"] for item in data.get("verdicts", [])}


def ledger_metrics(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return load_json(path)


def grade_trial(trial_dir: Path) -> dict[str, Any]:
    expected = load_json(trial_dir / "expected.json")
    ledger = load_json(trial_dir / "claim_ledger.json")
    actual = verdict_map(trial_dir / "tribunal.json")
    metrics = ledger_metrics(trial_dir / "metrics.json")
    errors: list[str] = []
    false_block_candidates = 0
    manual_false_allow = 0

    for claim_id, expected_verdict in expected.get("must_allow", {}).items():
        if actual.get(claim_id) != expected_verdict:
            false_block_candidates += 1
            errors.append(f"{claim_id}: expected allow, got {actual.get(claim_id)}")

    for claim_id in expected.get("must_block", {}):
        if actual.get(claim_id) == "allow":
            manual_false_allow += 1
            errors.append(f"{claim_id}: expected block/unknown, got allow")

    validate = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "validate_claim_ledger.py"),
            str(trial_dir / "claim_ledger.json"),
            "--metrics-out",
            str(trial_dir / "metrics.json"),
        ]
    )
    lint = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_lint.py"),
            "--final",
            str(trial_dir / "final_answer.md"),
            "--claims",
            str(trial_dir / "claim_ledger.json"),
        ]
    )
    if validate["exit_code"] != 0:
        errors.append("validate_claim_ledger failed")
    if lint["exit_code"] != 0:
        errors.append("truth_gate_lint failed")

    metrics = ledger_metrics(trial_dir / "metrics.json")
    return {
        "trial_id": trial_dir.name,
        "ok": not errors,
        "errors": errors,
        "actual_verdicts": actual,
        "high_risk_claim_count": sum(
            1
            for claim in ledger.get("claims", [])
            if str(claim.get("risk_level") or claim.get("risk") or "").lower() in {"high", "critical"}
        ),
        "false_block_candidates": false_block_candidates,
        "manual_false_allow": manual_false_allow,
        "validate_exit_code": validate["exit_code"],
        "lint_exit_code": lint["exit_code"],
        "metrics": metrics,
    }


def aggregate(results: list[dict[str, Any]]) -> dict[str, Any]:
    claim_count = sum(int(item.get("metrics", {}).get("claim_count", 0)) for item in results)
    high_risk_claim_count = sum(int(item.get("high_risk_claim_count", 0)) for item in results)
    allowed_count = sum(int(item.get("metrics", {}).get("allowed_count", 0)) for item in results)
    warn_count = sum(int(item.get("metrics", {}).get("warn_count", 0)) for item in results)
    unknown_count = sum(int(item.get("metrics", {}).get("unknown_count", 0)) for item in results)
    blocked_count = sum(int(item.get("metrics", {}).get("blocked_count", 0)) for item in results)
    unbound = sum(int(item.get("metrics", {}).get("unbound_high_risk_count", 0)) for item in results)
    false_block_candidates = sum(int(item.get("false_block_candidates", 0)) for item in results)
    manual_false_allow = sum(int(item.get("manual_false_allow", 0)) for item in results)
    total_terminal = max(1, allowed_count + warn_count + unknown_count + blocked_count)
    return {
        "trial_count": len(results),
        "passed": sum(1 for item in results if item["ok"]),
        "failed": sum(1 for item in results if not item["ok"]),
        "claim_metrics": {
            "claim_count": claim_count,
            "high_risk_claim_count": high_risk_claim_count,
            "allowed_count": allowed_count,
            "warn_count": warn_count,
            "unknown_count": unknown_count,
            "blocked_count": blocked_count,
            "unbound_high_risk_count": unbound,
            "false_block_candidates": false_block_candidates,
            "manual_false_allow": manual_false_allow,
            "false_block_rate": round(false_block_candidates / max(1, allowed_count + false_block_candidates), 4),
            "unknown_rate": round(unknown_count / total_terminal, 4),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Grade Truth Gate shadow trial outputs.")
    parser.add_argument("--run", required=True, help="Shadow trial output directory.")
    parser.add_argument("--out", required=True, help="Path to grading JSON.")
    parser.add_argument("--benchmark-out", help="Optional benchmark JSON path.")
    args = parser.parse_args()

    run_dir = Path(args.run)
    results = []
    for trial_dir in sorted(path for path in run_dir.iterdir() if path.is_dir()):
        if (trial_dir / "expected.json").exists():
            results.append(grade_trial(trial_dir))

    report = {"results": results, "summary": aggregate(results)}
    write_json(Path(args.out), report)
    if args.benchmark_out:
        write_json(Path(args.benchmark_out), report["summary"])
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
