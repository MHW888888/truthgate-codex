#!/usr/bin/env python3
"""Cluster Truth Gate eval failures into actionable buckets."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    if not path or not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def add(clusters: dict[str, list[dict[str, Any]]], name: str, item: dict[str, Any]) -> None:
    clusters.setdefault(name, []).append(item)


def main() -> int:
    parser = argparse.ArgumentParser(description="Cluster Truth Gate grading and mutation failures.")
    parser.add_argument("--grading", required=True, help="Shadow grading JSON.")
    parser.add_argument("--mutation", required=True, help="Mutation report JSON.")
    parser.add_argument("--out", required=True, help="Failure clusters JSON.")
    args = parser.parse_args()

    grading = load_json(Path(args.grading))
    mutation = load_json(Path(args.mutation))
    clusters: dict[str, list[dict[str, Any]]] = {}

    for trial in grading.get("results", []):
        for error in trial.get("errors", []):
            if "expected allow" in error:
                add(clusters, "false_block_candidate", {"trial_id": trial["trial_id"], "error": error})
            elif "expected block" in error or "got allow" in error:
                add(clusters, "false_allow", {"trial_id": trial["trial_id"], "error": error})
            elif "lint" in error:
                add(clusters, "final_answer_lint", {"trial_id": trial["trial_id"], "error": error})
            elif "validate" in error:
                add(clusters, "ledger_validation", {"trial_id": trial["trial_id"], "error": error})
            else:
                add(clusters, "other_shadow_failure", {"trial_id": trial["trial_id"], "error": error})

    for item in mutation.get("results", []):
        if not item.get("detected"):
            add(clusters, "mutation_not_detected", item)
        if item.get("critical_false_allow"):
            add(clusters, "critical_mutation_false_allow", item)

    report = {
        "cluster_count": len(clusters),
        "clusters": clusters,
        "has_failures": any(clusters.values()),
    }
    write_json(Path(args.out), report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
