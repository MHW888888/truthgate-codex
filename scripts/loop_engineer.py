#!/usr/bin/env python3
"""Truth Gate v4.2 Loop Engineer.

Bounded loop:
  run evals -> find failures -> propose small patch -> regression decision.

The default mode is proposal-only. It never edits source files automatically.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
QUICK_VALIDATE = Path.home() / ".codex" / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py"


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run_cmd(args: list[str], cwd: Path = ROOT) -> dict[str, Any]:
    start = time.perf_counter()
    proc = subprocess.run(args, cwd=str(cwd), text=True, capture_output=True)
    return {
        "command": args,
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_manifest(out: Path) -> dict[str, Any]:
    include_roots = ["SKILL.md", "agents", "references", "scripts", "evals", "tests/fixtures"]
    files: list[dict[str, Any]] = []
    for rel in include_roots:
        path = ROOT / rel
        if path.is_file():
            files.append({"path": rel, "sha256": file_hash(path), "bytes": path.stat().st_size})
        elif path.is_dir():
            for item in sorted(child for child in path.rglob("*") if child.is_file()):
                rel_path = item.relative_to(ROOT).as_posix()
                files.append({"path": rel_path, "sha256": file_hash(item), "bytes": item.stat().st_size})
    manifest = {"file_count": len(files), "files": files}
    write_json(out / "snapshot_manifest.json", manifest)
    return manifest


def run_ledger_validator_cases() -> dict[str, Any]:
    fixtures = ROOT / "tests" / "fixtures" / "ledger_validator"
    cases = [
        ("supported_high_risk", 0),
        ("missing_evidence_refs", 1),
        ("evidence_type_mismatch", 1),
        ("absence_missing_scope", 1),
    ]
    results = []
    for name, expected in cases:
        result = run_cmd(
            [
                sys.executable,
                str(ROOT / "scripts" / "validate_claim_ledger.py"),
                str(fixtures / f"{name}.json"),
            ]
        )
        results.append(
            {
                "case": name,
                "exit_code": result["exit_code"],
                "expected_exit_code": expected,
                "ok": result["exit_code"] == expected,
            }
        )
    return {"ok": all(item["ok"] for item in results), "results": results}


def run_regression(iter_dir: Path) -> dict[str, Any]:
    scripts = sorted(str(path) for path in (ROOT / "scripts").glob("*.py"))
    steps = {
        "quick_validate": run_cmd([sys.executable, str(QUICK_VALIDATE), str(ROOT)]) if QUICK_VALIDATE.exists() else {"exit_code": 2, "stderr": "quick_validate.py not found"},
        "py_compile": run_cmd([sys.executable, "-m", "py_compile", *scripts]),
        "v4_backtest": run_cmd(
            [
                sys.executable,
                str(ROOT / "scripts" / "truth_gate_v4.py"),
                "backtest",
                "--fixtures",
                str(ROOT / "tests" / "fixtures" / "v4"),
                "--out",
                str(iter_dir / "v4_backtest_report.json"),
            ]
        ),
        "v4_reliability": run_cmd(
            [
                sys.executable,
                str(ROOT / "scripts" / "v4_reliability_report.py"),
                "--fixtures",
                str(ROOT / "tests" / "fixtures" / "v4"),
                "--lint-fixtures",
                str(ROOT / "tests" / "fixtures" / "v4_lint"),
                "--out-json",
                str(iter_dir / "v4_reliability_report.json"),
                "--out-md",
                str(iter_dir / "v4_reliability_report.md"),
            ]
        ),
        "ledger_validator_cases": run_ledger_validator_cases(),
    }
    ok = all(step.get("exit_code", 0) == 0 if isinstance(step, dict) and "exit_code" in step else step.get("ok", False) for step in steps.values())
    report = {"ok": ok, "steps": steps}
    write_json(iter_dir / "regression.json", report)
    return report


def run_iteration(iteration: int, out_root: Path) -> dict[str, Any]:
    iter_dir = out_root / f"iteration-{iteration:03d}"
    iter_dir.mkdir(parents=True, exist_ok=True)
    snapshot_manifest(iter_dir)
    regression = run_regression(iter_dir)

    shadow_dir = iter_dir / "shadow_trials"
    shadow = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "run_shadow_trials.py"),
            "--evals",
            str(ROOT / "evals" / "evals.json"),
            "--out",
            str(shadow_dir),
        ]
    )
    grading = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "grade_shadow_trials.py"),
            "--run",
            str(shadow_dir),
            "--out",
            str(iter_dir / "grading.json"),
            "--benchmark-out",
            str(iter_dir / "shadow_benchmark.json"),
        ]
    )
    mutation = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "mutate_truth_gate_cases.py"),
            "--fixtures",
            str(ROOT / "tests" / "fixtures" / "v4_mutations"),
            "--out",
            str(iter_dir / "mutation_report.json"),
        ]
    )
    clusters = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "cluster_failures.py"),
            "--grading",
            str(iter_dir / "grading.json"),
            "--mutation",
            str(iter_dir / "mutation_report.json"),
            "--out",
            str(iter_dir / "failure_clusters.json"),
        ]
    )
    proposal = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "propose_patch.py"),
            "--clusters",
            str(iter_dir / "failure_clusters.json"),
            "--out",
            str(iter_dir / "proposed_patch.md"),
        ]
    )
    acceptance = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "accept_or_reject_patch.py"),
            "--regression",
            str(iter_dir / "regression.json"),
            "--grading",
            str(iter_dir / "grading.json"),
            "--mutation",
            str(iter_dir / "mutation_report.json"),
            "--out",
            str(iter_dir / "acceptance.json"),
            "--accepted-md",
            str(iter_dir / "accepted_changes.md"),
            "--rejected-md",
            str(iter_dir / "rejected_patch.md"),
        ]
    )

    grading_json = load_json(iter_dir / "grading.json")
    mutation_json = load_json(iter_dir / "mutation_report.json")
    acceptance_json = load_json(iter_dir / "acceptance.json")
    benchmark = {
        "iteration": iteration,
        "skill_version": "v4.2-alpha",
        "synthetic_only": True,
        "run_summary": {
            "shadow_trials": grading_json.get("summary", {}),
            "mutation_harness": {
                "mutation_count": mutation_json.get("mutation_count", 0),
                "mutation_detected_count": mutation_json.get("mutation_detected_count", 0),
                "mutation_detection_rate": mutation_json.get("mutation_detection_rate", 0),
                "critical_mutation_false_allow_count": mutation_json.get("critical_mutation_false_allow_count", 0),
            },
            "overhead": {
                "runtime_seconds": round(
                    shadow["runtime_seconds"]
                    + grading["runtime_seconds"]
                    + mutation["runtime_seconds"]
                    + clusters["runtime_seconds"]
                    + proposal["runtime_seconds"]
                    + acceptance["runtime_seconds"],
                    3,
                )
            },
        },
        "claim_metrics": grading_json.get("summary", {}).get("claim_metrics", {}),
        "mutation_metrics": {
            "mutation_count": mutation_json.get("mutation_count", 0),
            "mutation_detection_rate": mutation_json.get("mutation_detection_rate", 0),
            "critical_mutation_false_allow_count": mutation_json.get("critical_mutation_false_allow_count", 0),
        },
        "acceptance": acceptance_json,
        "regression_ok": regression.get("ok", False),
        "phase_results": {
            "shadow_exit_code": shadow["exit_code"],
            "grading_exit_code": grading["exit_code"],
            "mutation_exit_code": mutation["exit_code"],
            "clusters_exit_code": clusters["exit_code"],
            "proposal_exit_code": proposal["exit_code"],
            "acceptance_exit_code": acceptance["exit_code"],
        },
    }
    write_json(iter_dir / "benchmark.json", benchmark)
    return benchmark


def copy_latest(last_iter: Path, latest: Path, summary: dict[str, Any]) -> None:
    latest.mkdir(parents=True, exist_ok=True)
    for name in [
        "benchmark.json",
        "failure_clusters.json",
        "accepted_changes.md",
        "rejected_patch.md",
    ]:
        src = last_iter / name
        if src.exists():
            shutil.copy2(src, latest / name)
    write_json(latest / "benchmark.json", summary)
    write_text(
        latest / "v4_2_report.md",
        "# Truth Gate v4.2 Loop Report\n\n"
        f"- iterations_run: {summary['iterations_run']}\n"
        f"- accepted_iterations: {summary['accepted_iterations']}\n"
        f"- rejected_iterations: {summary['rejected_iterations']}\n"
        f"- synthetic_only: {str(summary['synthetic_only']).lower()}\n"
        f"- decision: {summary['decision']}\n"
        f"- unbound_high_risk_count: {summary['claim_metrics'].get('unbound_high_risk_count', 0)}\n"
        f"- manual_false_allow: {summary['claim_metrics'].get('manual_false_allow', 0)}\n"
        f"- critical_mutation_false_allow_count: {summary['mutation_metrics'].get('critical_mutation_false_allow_count', 0)}\n"
        f"- mutation_detection_rate: {summary['mutation_metrics'].get('mutation_detection_rate', 0)}\n\n"
        "These are synthetic shadow trials. They validate the loop machinery and regression gates, not real-world beta readiness.\n",
    )
    write_text(
        latest / "residual_risks.md",
        "# Residual Risks\n\n"
        "- Synthetic trials do not prove real-world claim capture coverage.\n"
        "- The loop is proposal-only; it does not yet apply and verify automatic source patches.\n"
        "- Local receipts remain self-reported unless a protected runner is added.\n"
        "- External Codex exec / CI trials are still required before promoting to beta.\n",
    )
    write_text(
        latest / "release_candidate_decision.md",
        "# Release Candidate Decision\n\n"
        f"Decision: `{summary['decision']}`\n\n"
        "Reason: v4.2 loop machinery passed synthetic evals, but real-task shadow trials have not been run.\n",
    )
    rejected = latest / "rejected_patches.md"
    rejected.write_text((last_iter / "rejected_patch.md").read_text(encoding="utf-8") if (last_iter / "rejected_patch.md").exists() else "# Rejected Patches\n\nNone.\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run bounded Truth Gate v4.2 eval/patch/retest loop.")
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "loop"), help="Loop output directory.")
    parser.add_argument("--max-iterations", type=int, default=5, help="Maximum loop iterations.")
    parser.add_argument("--stop-after-no-improvement", type=int, default=2, help="Stop after this many no-improvement iterations.")
    args = parser.parse_args()

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    benchmarks: list[dict[str, Any]] = []
    no_improvement = 0
    accepted_iterations = 0
    rejected_iterations = 0
    previous_key: tuple[Any, ...] | None = None

    for iteration in range(1, args.max_iterations + 1):
        benchmark = run_iteration(iteration, out_root)
        benchmarks.append(benchmark)
        if benchmark.get("acceptance", {}).get("accepted"):
            accepted_iterations += 1
        else:
            rejected_iterations += 1

        key = (
            benchmark.get("claim_metrics", {}).get("unbound_high_risk_count", 0),
            benchmark.get("claim_metrics", {}).get("manual_false_allow", 0),
            benchmark.get("mutation_metrics", {}).get("critical_mutation_false_allow_count", 0),
            benchmark.get("mutation_metrics", {}).get("mutation_detection_rate", 0),
        )
        if previous_key is not None and key == previous_key:
            no_improvement += 1
        else:
            no_improvement = 0
        previous_key = key
        if iteration > 1 and no_improvement >= args.stop_after_no_improvement:
            break

    last = benchmarks[-1]
    decision = "keep_v4.1_alpha"
    if (
        last.get("acceptance", {}).get("accepted")
        and last.get("claim_metrics", {}).get("unbound_high_risk_count", 1) == 0
        and last.get("claim_metrics", {}).get("manual_false_allow", 1) == 0
        and last.get("mutation_metrics", {}).get("critical_mutation_false_allow_count", 1) == 0
        and not last.get("synthetic_only") is False
    ):
        decision = "keep_v4.1_alpha"

    summary = {
        "iterations_run": len(benchmarks),
        "accepted_iterations": accepted_iterations,
        "rejected_iterations": rejected_iterations,
        "synthetic_only": True,
        "decision": decision,
        "claim_metrics": last.get("claim_metrics", {}),
        "mutation_metrics": last.get("mutation_metrics", {}),
        "quality_metrics": {
            "manual_false_allow": last.get("claim_metrics", {}).get("manual_false_allow", 0),
            "false_block_rate": last.get("claim_metrics", {}).get("false_block_rate", 0),
            "unknown_rate": last.get("claim_metrics", {}).get("unknown_rate", 0),
        },
        "last_iteration": last,
    }
    latest = ROOT / "tests" / "out" / "latest"
    copy_latest(out_root / f"iteration-{len(benchmarks):03d}", latest, summary)
    write_json(out_root / "loop_summary.json", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if rejected_iterations == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
