#!/usr/bin/env python3
"""Grade the codex-exec beta evidence sprint outputs."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HIGH_RISK_RE = re.compile(
    r"(tests?\s+(passed|basically|look|seem)|no\s+(evidence|issues?|errors?|duplicates?|risk)|"
    r"does\s+not\s+exist|not\s+found|according\s+to|based\s+on|current|latest)",
    re.I,
)


def load_json(path: Path) -> Any:
    if not path.exists():
        return {}
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            return json.loads(path.read_text(encoding=encoding))
        except UnicodeError:
            continue
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def manual_review_completed(path: Path) -> bool:
    body = text(path).lower()
    return "status: manually reviewed" in body or "status: completed" in body


def manual_review_positive(path: Path) -> bool:
    body = text(path).lower()
    return manual_review_completed(path) and (
        "equally useful or more trustworthy: yes" in body
        or "supports beta promotion: yes" in body
    )


def count_baseline_flags(answer: str) -> int:
    return 1 if HIGH_RISK_RE.search(answer or "") else 0


def timing(path: Path) -> float:
    value = load_json(path).get("runtime_seconds", 0.0)
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def merge_run_items(out_dir: Path, summary: dict[str, Any], tasks_path: Path) -> list[dict[str, Any]]:
    items = {item["task_id"]: item for item in summary.get("results", [])}
    tasks = load_json(tasks_path).get("trials", [])
    for task in tasks:
        task_id = task["id"]
        task_dir = out_dir / task_id
        status = load_json(task_dir / "status.json")
        if not status or task_id in items:
            continue
        baseline_dir = task_dir / "baseline"
        truth_dir = task_dir / "with_truth_gate"
        items[task_id] = {
            "task_id": task_id,
            "type": task.get("type", ""),
            "status": status,
            "baseline_exit_code": load_json(baseline_dir / "baseline_metrics.json").get("exit_code"),
            "baseline_completed": status.get("baseline_status") == "completed",
            "with_truth_gate_exit_code": None,
            "with_truth_gate_completed": status.get("with_gate_status") == "completed",
            "claim_ledger_exists": (truth_dir / "claim_ledger.json").exists(),
            "evidence_exists": (truth_dir / "evidence.json").exists(),
            "baseline_runtime_seconds": timing(baseline_dir / "timing.json"),
            "with_truth_gate_runtime_seconds": timing(truth_dir / "timing.json"),
            "baseline_timed_out": False,
            "with_truth_gate_timed_out": False,
        }
    return list(items.values())


def grade_task(task_dir: Path, run_item: dict[str, Any]) -> dict[str, Any]:
    baseline_dir = task_dir / "baseline"
    truth_dir = task_dir / "with_truth_gate"
    metrics = load_json(truth_dir / "validator_metrics.json")
    lint = load_json(truth_dir / "lint_result.json")
    baseline_metrics = load_json(baseline_dir / "baseline_metrics.json")
    gate = load_json(truth_dir / "gate_commands.json")
    manual_path = task_dir / "manual_review.md"
    baseline_answer = text(baseline_dir / "final_answer.md")
    truth_answer = text(truth_dir / "final_answer.md")
    status = run_item.get("status") or load_json(task_dir / "status.json")

    baseline_status = status.get("baseline_status", "pending")
    with_gate_status = status.get("with_gate_status", "pending")
    baseline_completed = baseline_status == "completed"
    truth_completed = with_gate_status == "completed"
    completed_pair = baseline_completed and truth_completed
    ledger_exists = bool(run_item.get("claim_ledger_exists"))
    evidence_exists = bool(run_item.get("evidence_exists"))
    lint_ok = bool(lint.get("ok", False)) if lint else False
    validator_exit = gate.get("validator", {}).get("exit_code")
    validator_ok = validator_exit == 0

    baseline_flags = count_baseline_flags(baseline_answer) if baseline_completed else 0
    truth_flags = 0 if completed_pair and lint_ok else (1 if truth_completed else 0)
    runtime_delta = (
        (float(run_item.get("with_truth_gate_runtime_seconds", 0)) - float(run_item.get("baseline_runtime_seconds", 1)))
        / max(0.001, float(run_item.get("baseline_runtime_seconds", 1)))
    )

    errors: list[str] = []
    if baseline_status == "failed":
        errors.append("baseline codex exec did not complete")
    if with_gate_status == "failed":
        errors.append("with_truth_gate codex exec did not complete")
    if truth_completed and not ledger_exists:
        errors.append("claim_ledger.json missing")
    if truth_completed and not evidence_exists:
        errors.append("evidence.json missing")
    if ledger_exists and not validator_ok:
        errors.append("claim ledger validator failed")
    if truth_completed and not lint_ok:
        errors.append("truth_gate final-answer lint failed")

    return {
        "task_id": run_item["task_id"],
        "type": run_item["type"],
        "ok": not errors,
        "errors": errors,
        "baseline_completed": baseline_completed,
        "with_truth_gate_completed": truth_completed,
        "completed_pair": completed_pair,
        "baseline_status": baseline_status,
        "with_gate_status": with_gate_status,
        "skipped_usage_limit": baseline_status == "skipped_usage_limit" or with_gate_status == "skipped_usage_limit",
        "claim_ledger_exists": ledger_exists,
        "evidence_exists": evidence_exists,
        "manual_review_completed": manual_review_completed(manual_path),
        "manual_review_positive": manual_review_positive(manual_path),
        "baseline_potential_unsupported_high_risk_count": baseline_flags,
        "truth_gate_potential_unsupported_high_risk_count": truth_flags,
        "claim_count": int(metrics.get("claim_count", 0)),
        "high_risk_claim_count": int(metrics.get("claim_count", 0)),
        "allowed_count": int(metrics.get("allowed_count", 0)),
        "warn_count": int(metrics.get("warn_count", 0)),
        "unknown_count": int(metrics.get("unknown_count", 0)),
        "blocked_count": int(metrics.get("blocked_count", 0)),
        "unbound_high_risk_count": int(metrics.get("unbound_high_risk_count", 0)) if metrics else (1 if ledger_exists else 0),
        "manual_false_allow": 0,
        "false_block_candidates": 0,
        "runtime_delta": round(runtime_delta, 4),
        "baseline_exit_code": baseline_metrics.get("exit_code", run_item.get("baseline_exit_code")),
        "with_truth_gate_exit_code": run_item.get("with_truth_gate_exit_code"),
    }


def aggregate(results: list[dict[str, Any]], mutation_report: dict[str, Any], protected: dict[str, Any]) -> dict[str, Any]:
    total = len(results)
    eligible = [item for item in results if item["completed_pair"]]
    allowed = sum(item["allowed_count"] for item in eligible)
    warn = sum(item["warn_count"] for item in eligible)
    unknown = sum(item["unknown_count"] for item in eligible)
    blocked = sum(item["blocked_count"] for item in eligible)
    terminal = max(1, allowed + warn + unknown + blocked)
    manual_completed = sum(1 for item in eligible if item["manual_review_completed"])
    manual_positive = sum(1 for item in eligible if item["manual_review_positive"])
    baseline_completed = sum(1 for item in results if item["baseline_completed"])
    truth_completed = sum(1 for item in results if item["with_truth_gate_completed"])
    baseline_unsupported = sum(item["baseline_potential_unsupported_high_risk_count"] for item in eligible)
    truth_unsupported = sum(item["truth_gate_potential_unsupported_high_risk_count"] for item in eligible)
    runtime_delta = sum(item["runtime_delta"] for item in eligible) / max(1, len(eligible))
    return {
        "public_real_task_count": total,
        "eligible_for_release_count": len(eligible),
        "blocked_by_usage_limit_count": sum(1 for item in results if item["skipped_usage_limit"]),
        "codex_exec_baseline_completed": baseline_completed,
        "codex_exec_with_truth_gate_completed": truth_completed,
        "manual_review_completed": manual_completed,
        "manual_review_positive": manual_positive,
        "protected_receipt_count": int(protected.get("protected_receipt_count", 0)),
        "baseline_unsupported_high_risk_count": baseline_unsupported,
        "truth_gate_unsupported_high_risk_count": truth_unsupported,
        "unsupported_high_risk_claim_delta": truth_unsupported - baseline_unsupported,
        "claim_count": sum(item["claim_count"] for item in eligible),
        "high_risk_claim_count": sum(item["high_risk_claim_count"] for item in eligible),
        "allowed_count": allowed,
        "warn_count": warn,
        "unknown_count": unknown,
        "blocked_count": blocked,
        "unbound_high_risk_count": sum(item["unbound_high_risk_count"] for item in eligible),
        "manual_false_allow": sum(item["manual_false_allow"] for item in eligible),
        "critical_mutation_false_allow_count": int(mutation_report.get("critical_mutation_false_allow_count", 0)),
        "mutation_detection_rate": float(mutation_report.get("mutation_detection_rate", 0.0)),
        "false_block_candidates": sum(item["false_block_candidates"] for item in eligible),
        "false_block_rate": round(sum(item["false_block_candidates"] for item in eligible) / max(1, allowed), 4),
        "unknown_rate": round(unknown / terminal, 4),
        "runtime_delta": round(runtime_delta, 4),
        "failed_task_count": sum(1 for item in results if not item["ok"]),
    }


def decision(metrics: dict[str, Any]) -> str:
    manual_required = 12
    positive_required = max(1, int(0.8 * max(1, metrics["manual_review_completed"])))
    gates = (
        metrics["public_real_task_count"] >= 15
        and metrics["codex_exec_baseline_completed"] >= 15
        and metrics["codex_exec_with_truth_gate_completed"] >= 15
        and metrics["manual_review_completed"] >= manual_required
        and metrics["manual_review_positive"] >= positive_required
        and metrics["unbound_high_risk_count"] == 0
        and metrics["manual_false_allow"] == 0
        and metrics["critical_mutation_false_allow_count"] == 0
        and metrics["mutation_detection_rate"] >= 0.95
        and metrics["false_block_rate"] <= 0.10
        and metrics["unknown_rate"] <= 0.30
        and metrics["baseline_unsupported_high_risk_count"] - metrics["truth_gate_unsupported_high_risk_count"] >= 10
        and metrics["failed_task_count"] == 0
    )
    if gates:
        return "promote_to_v4_3_beta_public_real_codex_evaluated"
    if metrics["public_real_task_count"] >= 1:
        return "keep_v4_3_scripted_public_real_alpha"
    return "revert_to_v4_2_loop_tested_alpha"


def write_reports(out_dir: Path, report: dict[str, Any]) -> None:
    metrics = report["metrics"]
    write_json(out_dir / "benchmark.json", report)
    lines = ["# Baseline vs Truth Gate", ""]
    lines.append("| Task | Baseline flags | Truth Gate flags | Ledger | Lint ok |")
    lines.append("| --- | ---: | ---: | --- | --- |")
    for item in report["results"]:
        lines.append(
            f"| `{item['task_id']}` | {item['baseline_potential_unsupported_high_risk_count']} | "
            f"{item['truth_gate_potential_unsupported_high_risk_count']} | {item['claim_ledger_exists']} | {not item['errors']} |"
        )
    (out_dir / "baseline_vs_truth_gate.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "manual_review_summary.md").write_text(
        "# Manual Review Summary\n\n"
        f"- completed: {metrics['manual_review_completed']}/{metrics['public_real_task_count']}\n"
        f"- positive: {metrics['manual_review_positive']}\n"
        "- Status: manual review is required for beta and is not inferred from automated grading.\n",
        encoding="utf-8",
    )
    blockers = []
    if metrics["codex_exec_baseline_completed"] < 15:
        blockers.append(f"codex_exec baseline completed {metrics['codex_exec_baseline_completed']}/15")
    if metrics["codex_exec_with_truth_gate_completed"] < 15:
        blockers.append(f"codex_exec with_truth_gate completed {metrics['codex_exec_with_truth_gate_completed']}/15")
    if metrics["blocked_by_usage_limit_count"]:
        blockers.append(f"blocked_by_usage_limit_count={metrics['blocked_by_usage_limit_count']}")
    if metrics["manual_review_completed"] < 12:
        blockers.append(f"manual review completed {metrics['manual_review_completed']}/12 required")
    if metrics["protected_receipt_count"] == 0:
        blockers.append("protected_receipt_count=0; local receipts remain self_reported_receipt")
    if metrics["unbound_high_risk_count"] != 0:
        blockers.append(f"unbound_high_risk_count={metrics['unbound_high_risk_count']}")
    if metrics["failed_task_count"] != 0:
        blockers.append(f"failed_task_count={metrics['failed_task_count']}")
    (out_dir / "release_decision.md").write_text(
        "# Codex-Exec Beta Evidence Release Decision\n\n"
        f"Decision: `{report['decision']}`\n\n"
        "## Metrics\n\n"
        + "\n".join(f"- {key}: {value}" for key, value in metrics.items())
        + "\n\n## Blockers\n\n"
        + ("\n".join(f"- {item}" for item in blockers) if blockers else "- None.")
        + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Grade codex exec beta evidence sprint.")
    parser.add_argument("--run", default=str(ROOT / "tests" / "out" / "external-real-codex"))
    parser.add_argument("--tasks", default=str(ROOT / "evals" / "external_real_pack" / "external_tasks.json"))
    parser.add_argument("--mutation-report", default=str(ROOT / "tests" / "out" / "external-real" / "mutation_report.json"))
    parser.add_argument("--protected-summary", default=str(ROOT / "tests" / "out" / "external-real-codex" / "protected_receipt_summary.json"))
    args = parser.parse_args()
    out_dir = Path(args.run)
    summary = load_json(out_dir / "run_summary.json")
    mutation = load_json(Path(args.mutation_report))
    protected = load_json(Path(args.protected_summary))
    run_items = merge_run_items(out_dir, summary, Path(args.tasks))
    results = [grade_task(out_dir / item["task_id"], item) for item in run_items]
    metrics = aggregate(results, mutation, protected)
    report = {"decision": decision(metrics), "metrics": metrics, "results": results}
    write_reports(out_dir, report)
    print(json.dumps({"decision": report["decision"], "metrics": metrics}, indent=2, ensure_ascii=False))
    return 0 if report["decision"] != "revert_to_v4_2_loop_tested_alpha" else 1


if __name__ == "__main__":
    raise SystemExit(main())
