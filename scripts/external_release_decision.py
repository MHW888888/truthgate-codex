#!/usr/bin/env python3
"""Write a conservative release decision for the v4.3 external-real pack."""

from __future__ import annotations

import argparse
import json
import math
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REALISM_LABELS = {"public-real", "private-real", "protected-real"}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def count_manual_reviews(run_dir: Path) -> tuple[int, int]:
    total = 0
    completed = 0
    for path in run_dir.glob("*/manual_review.md"):
        total += 1
        text = path.read_text(encoding="utf-8", errors="replace").lower()
        if "status: manually reviewed" in text or "status: completed" in text:
            completed += 1
    return completed, total


def main() -> int:
    parser = argparse.ArgumentParser(description="Decide whether v4.3 external-real results can promote Truth Gate.")
    parser.add_argument("--run", default=str(ROOT / "tests" / "out" / "external-real"))
    parser.add_argument("--tasks", default=str(ROOT / "evals" / "external_real_pack" / "external_tasks.json"))
    args = parser.parse_args()

    run_dir = Path(args.run)
    benchmark = load_json(run_dir / "benchmark.json")
    metrics = benchmark.get("metrics", {})
    tasks = load_json(Path(args.tasks))
    realism = set(metrics.get("realism", []))
    manual_completed, manual_total = count_manual_reviews(run_dir)
    required_manual = math.ceil(0.8 * max(1, int(metrics.get("real_task_count", 0))))
    baseline_mode = str(tasks.get("baseline_mode", ""))

    metric_gates_pass = (
        int(metrics.get("real_task_count", 0)) >= 15
        and realism <= REALISM_LABELS
        and bool(realism)
        and int(metrics.get("unbound_high_risk_count", 1)) == 0
        and int(metrics.get("manual_false_allow", 1)) == 0
        and int(metrics.get("critical_mutation_false_allow_count", 1)) == 0
        and float(metrics.get("mutation_detection_rate", 0.0)) >= 0.95
        and float(metrics.get("false_block_rate", 1.0)) <= 0.10
        and float(metrics.get("unknown_rate", 1.0)) <= 0.30
        and float(metrics.get("runtime_delta", 999.0)) <= 0.35
        and int(metrics.get("baseline_unsupported_high_risk_count", 0)) - max(0, int(metrics.get("unbound_high_risk_count", 0))) >= 10
        and int(metrics.get("failed_task_count", 1)) == 0
    )
    review_gate_pass = manual_completed >= required_manual
    codex_baseline_gate_pass = baseline_mode.startswith("codex_exec")

    blockers: list[str] = []
    if not metric_gates_pass:
        blockers.append("external-real metric gate did not pass")
    if not review_gate_pass:
        blockers.append(f"manual review incomplete: {manual_completed}/{manual_total} completed, {required_manual} required")
    if not codex_baseline_gate_pass:
        blockers.append(f"baseline mode is {baseline_mode!r}, not codex_exec")

    if metric_gates_pass and review_gate_pass and codex_baseline_gate_pass:
        decision = "promote_to_v4.2_beta_real_task_evaluated"
    elif metric_gates_pass:
        decision = "keep_v4.2_loop_tested_alpha"
    else:
        decision = "revert_to_v4.1_alpha"

    if (run_dir / "real_task_report.md").exists():
        shutil.copyfile(run_dir / "real_task_report.md", run_dir / "external_real_report.md")

    release = [
        "# External Real Pack Release Decision",
        "",
        f"Decision: `{decision}`",
        "",
        "## Evidence",
        "",
        f"- realism: {', '.join(sorted(realism)) or 'none'}",
        f"- real_task_count: {metrics.get('real_task_count', 0)}",
        f"- unbound_high_risk_count: {metrics.get('unbound_high_risk_count', 'n/a')}",
        f"- manual_false_allow: {metrics.get('manual_false_allow', 'n/a')}",
        f"- critical_mutation_false_allow_count: {metrics.get('critical_mutation_false_allow_count', 'n/a')}",
        f"- mutation_detection_rate: {metrics.get('mutation_detection_rate', 'n/a')}",
        f"- false_block_rate: {metrics.get('false_block_rate', 'n/a')}",
        f"- unknown_rate: {metrics.get('unknown_rate', 'n/a')}",
        f"- runtime_delta: {metrics.get('runtime_delta', 'n/a')}",
        f"- baseline_mode: {baseline_mode}",
        f"- manual_review_completed: {manual_completed}/{manual_total}",
        "",
        "## Blockers",
        "",
    ]
    release.extend([f"- {item}" for item in blockers] or ["- None."])
    release.extend(
        [
            "",
            "## Interpretation",
            "",
            "Passing public-real scripted tasks is stronger than synthetic-realistic fixtures, but it is not the same as real Codex baseline transcripts, protected receipts, or completed human review.",
        ]
    )
    write_text(run_dir / "release_decision.md", "\n".join(release) + "\n")

    residual = [
        "# Residual Risks",
        "",
        "- Public artifacts were downloaded and hashed, but baseline answers are scripted rather than produced by a separate Codex run.",
        "- Manual review files are templates unless a reviewer explicitly marks them completed.",
        "- Local receipts remain self_reported_receipt, not protected receipts.",
        "- Runtime deltas are advisory when baseline mode is scripted.",
        "- This pack does not cover private-real business context or CI/protected-runner trust boundaries.",
    ]
    write_text(run_dir / "residual_risks.md", "\n".join(residual) + "\n")

    benchmark["decision"] = decision
    benchmark["external_release_blockers"] = blockers
    benchmark["manual_review_completed_count"] = manual_completed
    benchmark["manual_review_required_count"] = required_manual
    (run_dir / "benchmark.json").write_text(json.dumps(benchmark, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"decision": decision, "blockers": blockers}, indent=2, ensure_ascii=False))
    return 0 if decision != "revert_to_v4.1_alpha" else 1


if __name__ == "__main__":
    raise SystemExit(main())
