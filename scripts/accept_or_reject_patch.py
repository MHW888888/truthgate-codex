#!/usr/bin/env python3
"""Apply Truth Gate accept/reject rules to one loop iteration."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Accept or reject a Truth Gate loop iteration.")
    parser.add_argument("--regression", required=True, help="regression.json")
    parser.add_argument("--grading", required=True, help="grading.json")
    parser.add_argument("--mutation", required=True, help="mutation_report.json")
    parser.add_argument("--out", required=True, help="acceptance JSON")
    parser.add_argument("--accepted-md", required=True, help="accepted_changes.md")
    parser.add_argument("--rejected-md", required=True, help="rejected_patch.md")
    args = parser.parse_args()

    regression = load_json(Path(args.regression))
    grading = load_json(Path(args.grading))
    mutation = load_json(Path(args.mutation))
    metrics = grading.get("summary", {}).get("claim_metrics", {})
    reasons: list[str] = []

    if not regression.get("ok"):
        reasons.append("core regression failed")
    if metrics.get("unbound_high_risk_count", 0) != 0:
        reasons.append("unbound_high_risk_count is nonzero")
    if metrics.get("manual_false_allow", 0) != 0:
        reasons.append("manual_false_allow is nonzero")
    if mutation.get("critical_mutation_false_allow_count", 0) != 0:
        reasons.append("critical mutation false allow occurred")
    if mutation.get("mutation_detection_rate", 0) < 0.95:
        reasons.append("mutation detection rate below 0.95")
    if metrics.get("false_block_rate", 0) > 0.10:
        reasons.append("false block rate above 0.10")
    if metrics.get("unknown_rate", 0) > 0.25:
        reasons.append("unknown rate above 0.25")

    accepted = not reasons
    report = {
        "accepted": accepted,
        "reasons": reasons,
        "decision": "accept_noop_or_small_patch" if accepted else "reject_patch",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    if accepted:
        write_text(Path(args.accepted_md), "# Accepted Changes\n\nNo failing gate required a code patch in this iteration.\n")
        write_text(Path(args.rejected_md), "# Rejected Patch\n\nNo patch was rejected in this iteration.\n")
    else:
        write_text(Path(args.accepted_md), "# Accepted Changes\n\nNo changes accepted.\n")
        write_text(Path(args.rejected_md), "# Rejected Patch\n\n" + "\n".join(f"- {reason}" for reason in reasons) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
