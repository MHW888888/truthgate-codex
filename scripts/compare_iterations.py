#!/usr/bin/env python3
"""Compare two Truth Gate loop benchmarks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def metric(data: dict[str, Any], dotted: str, default: float = 0.0) -> float:
    cur: Any = data
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    try:
        return float(cur)
    except (TypeError, ValueError):
        return default


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare two Truth Gate iteration benchmarks.")
    parser.add_argument("--old", required=True, help="Old benchmark JSON.")
    parser.add_argument("--new", required=True, help="New benchmark JSON.")
    parser.add_argument("--out", required=True, help="Comparison JSON.")
    args = parser.parse_args()

    old = load_json(Path(args.old))
    new = load_json(Path(args.new))
    checks = [
        "claim_metrics.unbound_high_risk_count",
        "claim_metrics.manual_false_allow",
        "claim_metrics.false_block_rate",
        "claim_metrics.unknown_rate",
        "mutation_metrics.critical_mutation_false_allow_count",
        "mutation_metrics.mutation_detection_rate",
    ]
    deltas = {
        name: {
            "old": metric(old, name),
            "new": metric(new, name),
            "delta": round(metric(new, name) - metric(old, name), 4),
        }
        for name in checks
    }
    accepted = True
    reasons: list[str] = []
    if deltas["claim_metrics.unbound_high_risk_count"]["new"] > 0:
        accepted = False
        reasons.append("new benchmark has unbound high-risk claims")
    if deltas["claim_metrics.manual_false_allow"]["new"] > 0:
        accepted = False
        reasons.append("new benchmark has manual false allow")
    if deltas["mutation_metrics.critical_mutation_false_allow_count"]["new"] > 0:
        accepted = False
        reasons.append("new benchmark has critical mutation false allow")
    if deltas["claim_metrics.false_block_rate"]["delta"] > 0.10:
        accepted = False
        reasons.append("false block rate increased by more than 0.10")

    report = {"accepted": accepted, "reasons": reasons, "deltas": deltas}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
