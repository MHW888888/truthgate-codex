#!/usr/bin/env python3
"""Write a resumable codex-exec preflight report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            return json.loads(path.read_text(encoding=encoding))
        except UnicodeError:
            continue
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def parse_checks(items: list[str]) -> dict[str, str]:
    checks: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            checks[item] = "reported"
            continue
        key, value = item.split("=", 1)
        checks[key.strip()] = value.strip()
    return checks


def nonempty_file(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0


def phase_complete(task_root: Path, phase: str) -> bool:
    phase_dir = task_root / phase
    if phase == "baseline":
        return nonempty_file(phase_dir / "final_answer.md") and nonempty_file(phase_dir / "codex_transcript.txt")
    return (
        nonempty_file(phase_dir / "final_answer.md")
        and nonempty_file(phase_dir / "codex_transcript.txt")
        and nonempty_file(phase_dir / "claim_ledger.json")
        and nonempty_file(phase_dir / "evidence.json")
        and nonempty_file(phase_dir / "gate_commands.json")
        and nonempty_file(phase_dir / "validator_metrics.json")
        and nonempty_file(phase_dir / "lint_result.json")
    )


def json_parse_check(root: Path) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    count = 0
    for path in root.rglob("*.json"):
        if "__pycache__" in path.parts:
            continue
        count += 1
        try:
            try:
                json.loads(path.read_text(encoding="utf-8-sig"))
            except UnicodeError:
                json.loads(path.read_text(encoding="utf-16"))
        except Exception as exc:  # pragma: no cover - report diagnostics only
            errors.append({"path": str(path.relative_to(root)), "error": str(exc)})
    return {"count": count, "errors": errors, "ok": not errors}


def task_statuses(tasks: list[dict[str, Any]], out_dir: Path) -> list[dict[str, Any]]:
    statuses: list[dict[str, Any]] = []
    for task in tasks:
        task_root = out_dir / task["id"]
        status = load_json(task_root / "status.json", {})
        baseline_status = status.get("baseline_status", "pending")
        with_gate_status = status.get("with_gate_status", "pending")
        statuses.append(
            {
                "task_id": task["id"],
                "type": task.get("type", ""),
                "baseline_status": baseline_status,
                "with_gate_status": with_gate_status,
                "baseline_complete_artifacts": phase_complete(task_root, "baseline"),
                "with_gate_complete_artifacts": phase_complete(task_root, "with_truth_gate"),
                "baseline_transcript_path": status.get("baseline_transcript_path", ""),
                "with_gate_transcript_path": status.get("with_gate_transcript_path", ""),
                "error_summary": status.get("error_summary", ""),
            }
        )
    return statuses


def next_task_id(statuses: list[dict[str, Any]]) -> str:
    for status in statuses:
        if status["baseline_status"] != "completed" or status["with_gate_status"] != "completed":
            return status["task_id"]
    return ""


def blocker_lines(metrics: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if metrics.get("codex_exec_baseline_completed", 0) < 15:
        blockers.append(f"codex_exec baseline completed {metrics.get('codex_exec_baseline_completed', 0)}/15")
    if metrics.get("codex_exec_with_truth_gate_completed", 0) < 15:
        blockers.append(f"codex_exec with_truth_gate completed {metrics.get('codex_exec_with_truth_gate_completed', 0)}/15")
    if metrics.get("eligible_for_release_count", 0) < 15:
        blockers.append(f"eligible_for_release_count={metrics.get('eligible_for_release_count', 0)}/15")
    if metrics.get("manual_review_completed", 0) < 12:
        blockers.append(f"manual review completed {metrics.get('manual_review_completed', 0)}/12 required")
    if metrics.get("protected_receipt_count", 0) == 0:
        blockers.append("protected_receipt_count=0; local receipts remain self_reported_receipt")
    if metrics.get("blocked_by_usage_limit_count", 0):
        blockers.append(f"blocked_by_usage_limit_count={metrics.get('blocked_by_usage_limit_count')}")
    if metrics.get("failed_task_count", 0):
        blockers.append(f"failed_task_count={metrics.get('failed_task_count')}")
    if metrics.get("unbound_high_risk_count", 0):
        blockers.append(f"unbound_high_risk_count={metrics.get('unbound_high_risk_count')}")
    return blockers


def main() -> int:
    parser = argparse.ArgumentParser(description="Write codex-exec preflight and resume status reports.")
    parser.add_argument("--tasks", default=str(ROOT / "evals" / "external_real_pack" / "external_tasks.json"))
    parser.add_argument("--run", default=str(ROOT / "tests" / "out" / "external-real-codex"))
    parser.add_argument("--check", action="append", default=[], help="Persist a preflight check status as name=value.")
    args = parser.parse_args()

    tasks_config = load_json(Path(args.tasks), {})
    tasks = tasks_config.get("trials", [])
    out_dir = Path(args.run)
    benchmark = load_json(out_dir / "benchmark.json", {})
    metrics = benchmark.get("metrics", {})
    protected = load_json(out_dir / "protected_receipt_summary.json", {})
    statuses = task_statuses(tasks, out_dir)
    next_id = next_task_id(statuses)
    next_command = (
        f"python scripts\\run_codex_exec_pack.py --resume --task-id {next_id} --max-tasks 1 --skip-completed"
        if next_id
        else "All task pairs are complete; run grading and manual review."
    )
    checks = parse_checks(args.check)
    checks["json_parse"] = "pass" if json_parse_check(ROOT)["ok"] else "fail"
    json_status = json_parse_check(ROOT)

    summary = {
        "checks": checks,
        "json_parse": json_status,
        "decision": benchmark.get("decision", "unknown"),
        "metrics": metrics,
        "protected_receipt": protected,
        "next_task_id": next_id,
        "next_command": next_command,
        "blockers": blocker_lines(metrics),
    }
    write_json(out_dir / "preflight_summary.json", summary)

    report = [
        "# Codex-Exec Preflight Report",
        "",
        "## Status",
        "",
        f"- completed baseline count: {metrics.get('codex_exec_baseline_completed', 0)}",
        f"- completed with_gate count: {metrics.get('codex_exec_with_truth_gate_completed', 0)}",
        f"- eligible_for_release_count: {metrics.get('eligible_for_release_count', 0)}",
        f"- skipped_usage_limit count: {metrics.get('blocked_by_usage_limit_count', 0)}",
        f"- failed_task_count: {metrics.get('failed_task_count', 0)}",
        f"- manual_review_completed: {metrics.get('manual_review_completed', 0)}",
        f"- protected_receipt_count: {metrics.get('protected_receipt_count', protected.get('protected_receipt_count', 0))}",
        f"- decision: `{benchmark.get('decision', 'unknown')}`",
        "",
        "## Checks",
        "",
    ]
    report.extend(f"- {key}: {value}" for key, value in checks.items())
    report.extend(
        [
            f"- json files parsed: {json_status['count']}",
            f"- json parse errors: {len(json_status['errors'])}",
            "",
            "## Blockers",
            "",
        ]
    )
    blockers = blocker_lines(metrics)
    report.extend(f"- {item}" for item in blockers) if blockers else report.append("- None.")
    report.extend(["", "## Next Command", "", f"```powershell\n{next_command}\n```", ""])
    (out_dir / "preflight_report.md").write_text("\n".join(report), encoding="utf-8")

    rows = [
        "# Resume Status Summary",
        "",
        "| Task | Baseline | With Gate | Baseline Transcript | With Gate Transcript | Error |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for status in statuses:
        rows.append(
            f"| `{status['task_id']}` | {status['baseline_status']} | {status['with_gate_status']} | "
            f"{status['baseline_transcript_path'] or '-'} | {status['with_gate_transcript_path'] or '-'} | "
            f"{status['error_summary'] or '-'} |"
        )
    rows.extend(["", "## Next Command", "", f"```powershell\n{next_command}\n```", ""])
    (out_dir / "resume_status_summary.md").write_text("\n".join(rows), encoding="utf-8")

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if json_status["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
