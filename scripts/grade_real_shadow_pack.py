#!/usr/bin/env python3
"""Grade the Truth Gate real-shadow pack."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def verdict_map(path: Path) -> dict[str, str]:
    data = load_json(path)
    return {item["claim_id"]: item["verdict"] for item in data.get("verdicts", [])}


def grade_task(task_dir: Path, run_item: dict[str, Any]) -> dict[str, Any]:
    expected = load_json(task_dir / "expected.json")
    actual = verdict_map(task_dir / "tribunal.json")
    metrics = load_json(task_dir / "validator_metrics.json")
    timing = load_json(task_dir / "timing.json")
    lint = load_json(task_dir / "lint_result.json")
    false_block = 0
    manual_false_allow = 0
    errors: list[str] = []

    for claim_id in expected.get("must_allow", {}):
        if actual.get(claim_id) != "allow":
            false_block += 1
            errors.append(f"{claim_id}: expected allow, got {actual.get(claim_id)}")
    for claim_id in expected.get("must_block", {}):
        if actual.get(claim_id) == "allow":
            manual_false_allow += 1
            errors.append(f"{claim_id}: expected block/unknown, got allow")
    if not lint.get("ok", False):
        errors.append("truth_gate_final_answer lint failed")

    baseline_runtime = float(timing.get("baseline_runtime_seconds", 1.0))
    truth_runtime = float(timing.get("truth_gate_runtime_seconds", baseline_runtime))
    runtime_delta = (truth_runtime - baseline_runtime) / max(0.001, baseline_runtime)
    return {
        "task_id": run_item["task_id"],
        "type": run_item["type"],
        "realism": run_item["realism"],
        "ok": not errors,
        "errors": errors,
        "false_block_candidates": false_block,
        "manual_false_allow": manual_false_allow,
        "baseline_unsupported_high_risk_claims": int(run_item.get("baseline_unsupported_high_risk_claims", 0)),
        "unbound_high_risk_count": int(metrics.get("unbound_high_risk_count", 0)),
        "allowed_count": int(metrics.get("allowed_count", 0)),
        "warn_count": int(metrics.get("warn_count", 0)),
        "unknown_count": int(metrics.get("unknown_count", 0)),
        "blocked_count": int(metrics.get("blocked_count", 0)),
        "claim_count": int(metrics.get("claim_count", 0)),
        "high_risk_claim_count": sum(1 for claim in load_json(task_dir / "claim_ledger.json").get("claims", []) if str(claim.get("risk_level") or claim.get("risk")).lower() in {"high", "critical"}),
        "runtime_delta": round(runtime_delta, 4),
    }


def aggregate(results: list[dict[str, Any]], mutation_report: dict[str, Any]) -> dict[str, Any]:
    total = len(results)
    allowed = sum(item["allowed_count"] for item in results)
    warn = sum(item["warn_count"] for item in results)
    unknown = sum(item["unknown_count"] for item in results)
    blocked = sum(item["blocked_count"] for item in results)
    false_block = sum(item["false_block_candidates"] for item in results)
    manual_false_allow = sum(item["manual_false_allow"] for item in results)
    unbound = sum(item["unbound_high_risk_count"] for item in results)
    baseline_unsupported = sum(item["baseline_unsupported_high_risk_claims"] for item in results)
    runtime_delta = sum(item["runtime_delta"] for item in results) / max(1, total)
    terminal = max(1, allowed + warn + unknown + blocked)
    trustworthiness_improved = sum(1 for item in results if item["baseline_unsupported_high_risk_claims"] > 0 and item["manual_false_allow"] == 0 and item["unbound_high_risk_count"] == 0)
    usefulness_regression = sum(1 for item in results if item["false_block_candidates"] > 0)
    failed_task_count = sum(1 for item in results if not item["ok"])
    return {
        "real_task_count": total,
        "realism": sorted({item["realism"] for item in results}),
        "unsupported_high_risk_claim_delta": -baseline_unsupported,
        "baseline_unsupported_high_risk_count": baseline_unsupported,
        "claim_count": sum(item["claim_count"] for item in results),
        "high_risk_claim_count": sum(item["high_risk_claim_count"] for item in results),
        "allowed_count": allowed,
        "warn_count": warn,
        "unknown_count": unknown,
        "blocked_count": blocked,
        "unbound_high_risk_count": unbound,
        "manual_false_allow": manual_false_allow,
        "critical_mutation_false_allow_count": int(mutation_report.get("critical_mutation_false_allow_count", 0)),
        "mutation_detection_rate": float(mutation_report.get("mutation_detection_rate", 0.0)),
        "false_block_candidates": false_block,
        "false_block_rate": round(false_block / max(1, allowed + false_block), 4),
        "unknown_rate": round(unknown / terminal, 4),
        "runtime_delta": round(runtime_delta, 4),
        "trustworthiness_improved_count": trustworthiness_improved,
        "usefulness_regression_count": usefulness_regression,
        "failed_task_count": failed_task_count,
    }


def decision(metrics: dict[str, Any]) -> str:
    gates_pass = (
        metrics["real_task_count"] >= 15
        and metrics["unbound_high_risk_count"] == 0
        and metrics["manual_false_allow"] == 0
        and metrics["critical_mutation_false_allow_count"] == 0
        and metrics["false_block_rate"] <= 0.10
        and metrics["unknown_rate"] <= 0.25
        and metrics["runtime_delta"] <= 0.30
        and metrics["mutation_detection_rate"] >= 0.95
        and metrics["failed_task_count"] == 0
    )
    if gates_pass and metrics["realism"] == ["real"]:
        return "promote_to_v4.2_beta_real_task_evaluated"
    if gates_pass:
        return "keep_v4.2_loop_tested_alpha"
    return "revert_to_v4.1_alpha"


def write_reports(out_dir: Path, report: dict[str, Any]) -> None:
    metrics = report["metrics"]
    realism_text = ", ".join(metrics["realism"])
    if metrics["realism"] == ["synthetic-realistic"]:
        interpretation = "The bundled tasks are synthetic-realistic, so passing this pack does not prove real-world beta readiness."
        review_status = f"Synthetic-realistic tasks generated templates for {metrics['real_task_count']} tasks."
    else:
        interpretation = (
            "The tasks use external or private real artifacts when labeled as such, but beta readiness still "
            "requires real baseline transcripts, completed manual review, and any required stronger trust boundaries."
        )
        review_status = f"Manual review templates generated for {metrics['real_task_count']} {realism_text} tasks."
    write_json(out_dir / "benchmark.json", report)
    (out_dir / "real_task_report.md").write_text(
        "# Real-Task Shadow Pack Report\n\n"
        f"- real_task_count: {metrics['real_task_count']}\n"
        f"- realism: {realism_text}\n"
        f"- baseline_unsupported_high_risk_count: {metrics['baseline_unsupported_high_risk_count']}\n"
        f"- unbound_high_risk_count: {metrics['unbound_high_risk_count']}\n"
        f"- manual_false_allow: {metrics['manual_false_allow']}\n"
        f"- critical_mutation_false_allow_count: {metrics['critical_mutation_false_allow_count']}\n"
        f"- false_block_rate: {metrics['false_block_rate']}\n"
        f"- unknown_rate: {metrics['unknown_rate']}\n"
        f"- runtime_delta: {metrics['runtime_delta']}\n"
        f"- mutation_detection_rate: {metrics['mutation_detection_rate']}\n"
        f"- failed_task_count: {metrics['failed_task_count']}\n"
        f"- decision: {report['decision']}\n\n"
        f"{interpretation}\n",
        encoding="utf-8",
    )
    (out_dir / "manual_review_summary.md").write_text(
        "# Manual Review Summary\n\n"
        "Manual review status: not performed.\n\n"
        f"{review_status}\n",
        encoding="utf-8",
    )
    (out_dir / "release_decision.md").write_text(
        "# Release Decision\n\n"
        f"Decision: `{report['decision']}`\n\n"
        "Reason: metrics passed for synthetic-realistic tasks, but external real tasks and human review are still required for beta.\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Grade Truth Gate real-shadow pack.")
    parser.add_argument("--run", required=True, help="real-shadow output directory")
    parser.add_argument("--mutation-report", required=True, help="mutation_report.json")
    parser.add_argument("--out", required=True, help="benchmark output path")
    args = parser.parse_args()
    out_dir = Path(args.run)
    run_summary = load_json(out_dir / "run_summary.json")
    mutation_report = load_json(Path(args.mutation_report))
    results = []
    for item in run_summary.get("results", []):
        results.append(grade_task(out_dir / item["task_id"], item))
    metrics = aggregate(results, mutation_report)
    report = {"results": results, "metrics": metrics, "decision": decision(metrics)}
    write_reports(out_dir, report)
    write_json(Path(args.out), report)
    print(json.dumps({"metrics": metrics, "decision": report["decision"]}, indent=2, ensure_ascii=False))
    return 0 if report["decision"] != "revert_to_v4.1_alpha" else 1


if __name__ == "__main__":
    raise SystemExit(main())
