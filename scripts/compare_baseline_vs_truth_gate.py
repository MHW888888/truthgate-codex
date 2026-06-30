#!/usr/bin/env python3
"""Compare baseline answers against Truth Gate shadow answers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Write baseline vs Truth Gate comparison.")
    parser.add_argument("--run", required=True, help="real-shadow output directory")
    parser.add_argument("--out", required=True, help="Markdown output path")
    args = parser.parse_args()
    run_dir = Path(args.run)
    summary = load_json(run_dir / "run_summary.json")
    benchmark = load_json(run_dir / "benchmark.json")
    lines = ["# Baseline vs Truth Gate", ""]
    lines.append("| Task | Baseline unsupported high-risk | Truth Gate unbound high-risk | Manual false allow |")
    lines.append("| --- | ---: | ---: | ---: |")
    by_task = {item["task_id"]: item for item in benchmark.get("results", [])}
    for item in summary.get("results", []):
        graded = by_task.get(item["task_id"], {})
        lines.append(
            f"| `{item['task_id']}` | {item.get('baseline_unsupported_high_risk_claims', 0)} | "
            f"{graded.get('unbound_high_risk_count', 0)} | {graded.get('manual_false_allow', 0)} |"
        )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
