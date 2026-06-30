#!/usr/bin/env python3
"""Write a minimal patch proposal from failure clusters.

This script does not edit files. It keeps the loop bounded by producing a
human-readable proposal only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Propose a minimal Truth Gate patch from failure clusters.")
    parser.add_argument("--clusters", required=True, help="failure_clusters.json")
    parser.add_argument("--out", required=True, help="proposed_patch.md")
    args = parser.parse_args()

    data = load_json(Path(args.clusters))
    clusters = data.get("clusters", {})
    lines = ["# Proposed Patch", ""]
    if not clusters:
        lines.append("No patch proposed. All current gates passed.")
    else:
        lines.append("Apply at most one small patch for the highest-severity cluster:")
        if clusters.get("critical_mutation_false_allow") or clusters.get("false_allow"):
            lines.append("- Tighten allow/block logic for claims that escaped as false allows.")
        elif clusters.get("mutation_not_detected"):
            lines.append("- Add a focused mutation detector or lint trigger for the undetected mutation.")
        elif clusters.get("false_block_candidate"):
            lines.append("- Narrow the blocking rule that rejected an expected allowed claim.")
        elif clusters.get("final_answer_lint"):
            lines.append("- Repair final-answer lint section handling or claim capture.")
        else:
            lines.append("- Inspect the listed failures and patch only the smallest affected script.")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
