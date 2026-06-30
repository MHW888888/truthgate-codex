#!/usr/bin/env python3
"""Resume codex-exec evidence collection in small, idempotent batches."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "tests" / "out" / "external-real-codex"


def load_json(path: Path) -> Any:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run(cmd: list[str]) -> int:
    print("+ " + " ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return proc.returncode


def eligible_pairs(out_dir: Path) -> int:
    benchmark = load_json(out_dir / "benchmark.json")
    return int(benchmark.get("metrics", {}).get("eligible_for_release_count", 0))


def usage_limit_count(out_dir: Path) -> int:
    benchmark = load_json(out_dir / "benchmark.json")
    return int(benchmark.get("metrics", {}).get("blocked_by_usage_limit_count", 0))


def main() -> int:
    parser = argparse.ArgumentParser(description="Continue the codex-exec pack without overwriting completed transcripts.")
    parser.add_argument("--target-pairs", type=int, default=15, help="Stop once this many completed baseline+with_gate pairs exist.")
    parser.add_argument("--max-new-pairs", type=int, default=1, help="Maximum new pairs to attempt this invocation.")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Codex-exec output directory.")
    parser.add_argument("--resume", action="store_true", help="Resume incomplete pack.")
    parser.add_argument("--skip-completed", action="store_true", help="Skip completed phases.")
    parser.add_argument("--stop-on-usage-limit", action="store_true", help="Return cleanly when usage limit is detected.")
    parser.add_argument("--task-id", help="Optional specific task id to run.")
    args = parser.parse_args()

    out_dir = Path(args.out)
    before_pairs = eligible_pairs(out_dir)
    before_usage = usage_limit_count(out_dir)
    if before_pairs >= args.target_pairs:
        print(f"Target already reached: {before_pairs}/{args.target_pairs} eligible pairs.")
        return 0

    run_args = [
        sys.executable,
        str(ROOT / "scripts" / "run_codex_exec_pack.py"),
        "--max-tasks",
        str(max(1, args.max_new_pairs)),
    ]
    if args.resume:
        run_args.append("--resume")
    if args.skip_completed:
        run_args.append("--skip-completed")
    if args.task_id:
        run_args.extend(["--task-id", args.task_id])

    run_code = run(run_args)
    protected_code = run([sys.executable, str(ROOT / "scripts" / "write_protected_receipt_summary.py")])
    grade_code = run([sys.executable, str(ROOT / "scripts" / "grade_codex_exec_pack.py")])

    after_pairs = eligible_pairs(out_dir)
    after_usage = usage_limit_count(out_dir)
    print(f"eligible_for_release_count: {before_pairs} -> {after_pairs}")
    print(f"blocked_by_usage_limit_count: {before_usage} -> {after_usage}")

    if args.stop_on_usage_limit and after_usage > before_usage:
        print("Usage limit detected and recorded; stopping without treating it as a hard failure.")
        return 0
    return 0 if run_code == 0 and protected_code == 0 and grade_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
