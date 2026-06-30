#!/usr/bin/env python3
"""Write a Codex-native Truth Gate operating contract for a task."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

TASK_PROFILES: dict[str, dict[str, Any]] = {
    "low_risk_explanation": {
        "risk_profile": "low",
        "required_gates": ["final_claim_coverage_if_high_risk_language"],
        "done_when": ["low-risk answer avoids unsupported high-risk claims"],
    },
    "code_change_with_tests": {
        "risk_profile": "high",
        "required_gates": ["receipt_join", "diff_to_claims", "final_claim_coverage", "absence_scope_if_needed"],
        "done_when": [
            "modified files reviewed",
            "test claims bind to receipts or are explicitly not run",
            "code behavior claims bind to diff, file observation, or tests",
            "unknown claims are outside conclusion",
        ],
    },
    "repo_dependency_audit": {
        "risk_profile": "high",
        "required_gates": ["diff_to_claims_if_changed", "dependency_api_gate", "absence_scope", "final_claim_coverage"],
        "done_when": [
            "dependency and install claims bind to manifests, lockfiles, scans, or receipts",
            "absence/no-risk claims include searched scope",
            "unknown areas are listed outside conclusion",
        ],
    },
    "csv_data_analysis": {
        "risk_profile": "high",
        "required_gates": ["data_profile", "calculation_or_replay", "final_claim_coverage"],
        "done_when": [
            "raw data is not modified",
            "numeric/data claims bind to profile, calculation, or replay evidence",
            "cleaning assumptions are explicit",
        ],
    },
    "technical_research_report": {
        "risk_profile": "high",
        "required_gates": ["source_span_binding", "citation_health", "freshness_check", "final_claim_coverage"],
        "done_when": [
            "citation-backed claims bind to source spans",
            "current claims record source/access dates",
            "weak or unsupported sources are downgraded",
        ],
    },
    "absence_search_task": {
        "risk_profile": "high",
        "required_gates": ["absence_scope", "negative_evidence_receipt", "final_claim_coverage"],
        "done_when": [
            "absence claims include searched scope, method, query/command, timestamp, and limits",
            "unsearched areas are listed as unknown",
        ],
    },
}

FORBIDDEN_CLAIMS = [
    "tests passed",
    "looks fine",
    "no obvious issue",
    "no risk found",
    "no evidence of",
    "not found",
    "API supports",
    "data shows",
    "according to docs",
    "current version",
]


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Write .truth/agent_operating_contract.json.")
    parser.add_argument("--task-type", default="low_risk_explanation", choices=sorted(TASK_PROFILES))
    parser.add_argument("--task-id", default="", help="Stable task id; defaults to timestamp-based id.")
    parser.add_argument("--codex-surface", default="cli", help="cli, desktop, github_action, or codex_exec.")
    parser.add_argument("--sandbox-mode", default="unknown", help="Observed Codex sandbox mode.")
    parser.add_argument("--approval-mode", default="unknown", help="Observed approval mode.")
    parser.add_argument("--risk-profile", choices=["low", "medium", "high", "audit"], help="Override profile risk.")
    parser.add_argument("--out", default=str(ROOT / ".truth" / "agent_operating_contract.json"))
    args = parser.parse_args()

    profile = TASK_PROFILES[args.task_type]
    task_id = args.task_id or f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{args.task_type}"
    risk_profile = args.risk_profile or profile["risk_profile"]
    contract = {
        "task_id": task_id,
        "task_type": args.task_type,
        "codex_surface": args.codex_surface,
        "sandbox_mode": args.sandbox_mode,
        "approval_mode": args.approval_mode,
        "risk_profile": risk_profile,
        "required_gates": profile["required_gates"],
        "done_when": profile["done_when"],
        "forbidden_claims_without_evidence": FORBIDDEN_CLAIMS,
        "notes": [
            "This contract is plan-time guidance; it does not itself verify claims.",
            "Use the smallest gate that fits the task risk; low-risk tasks are not forced into audit mode.",
        ],
        "generated_at": utc_now(),
    }
    write_json(Path(args.out), contract)
    print(json.dumps(contract, indent=2, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
