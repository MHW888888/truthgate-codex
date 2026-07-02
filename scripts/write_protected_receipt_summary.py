#!/usr/bin/env python3
"""Write a protected receipt summary when running under CI/protected context."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def git_sha() -> str:
    proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True, capture_output=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def truthy(value: str | None) -> bool:
    return str(value or "").lower() in {"1", "true", "yes", "y"}


def protected_context() -> bool:
    if not (truthy(os.environ.get("CI_PROTECTED_RUNNER")) or truthy(os.environ.get("TRUTH_GATE_PROTECTED_RECEIPT"))):
        return False
    return os.environ.get("TRUTH_GATE_RECEIPT_CODE_SOURCE", "").lower() in {
        "trusted",
        "base_ref",
        "pinned_action",
        "external_runner",
    }


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def is_command_receipt(data: dict[str, Any]) -> bool:
    """Distinguish individual command receipts from summary/report JSON files."""
    if not (data.get("receipt_type") or data.get("trust_boundary")):
        return False
    return all(key in data for key in ("command", "exit_code", "artifact_hash"))


def receipt_identity(data: dict[str, Any]) -> str:
    identity = {
        "run_id": data.get("run_id", ""),
        "run_attempt": data.get("run_attempt", ""),
        "label": data.get("label", ""),
        "command": data.get("command", ""),
        "artifact_hash": data.get("artifact_hash", ""),
    }
    return json.dumps(identity, ensure_ascii=False, sort_keys=True)


def receipt_counts(receipt_dir: Path) -> dict[str, int]:
    counts = {
        "self_reported_receipt_count": 0,
        "ci_receipt_candidate_count": 0,
        "protected_receipt_candidate_count": 0,
        "protected_receipt_count": 0,
        "receipt_file_count": 0,
        "ignored_non_receipt_json_count": 0,
        "duplicate_receipt_count": 0,
    }
    seen_receipts: set[str] = set()
    if not receipt_dir.exists():
        return counts
    for path in receipt_dir.rglob("*.json"):
        data = load_json(path)
        receipt_type = str(data.get("receipt_type", ""))
        trust_boundary = str(data.get("trust_boundary", ""))
        if not is_command_receipt(data):
            counts["ignored_non_receipt_json_count"] += 1
            continue
        identity = receipt_identity(data)
        if identity in seen_receipts:
            counts["duplicate_receipt_count"] += 1
            continue
        seen_receipts.add(identity)
        counts["receipt_file_count"] += 1
        if receipt_type == "protected_receipt" or trust_boundary == "protected_receipt":
            counts["protected_receipt_count"] += 1
        elif receipt_type == "protected_receipt_candidate" or trust_boundary == "protected_receipt_candidate":
            counts["protected_receipt_candidate_count"] += 1
        elif receipt_type in {"ci_receipt_candidate", "ci_artifact_receipt"} or trust_boundary in {
            "ci_artifact",
            "ci_artifact_candidate",
        }:
            counts["ci_receipt_candidate_count"] += 1
        elif receipt_type == "self_reported_receipt" or trust_boundary == "self_reported_receipt":
            counts["self_reported_receipt_count"] += 1
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Write protected receipt summary for Truth Gate beta evidence.")
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "external-real-codex" / "protected_receipt_summary.json"))
    parser.add_argument(
        "--receipt-dir",
        default=str(ROOT / "tests" / "out" / "ci" / "receipts"),
        help="Directory to scan for individual CI receipt artifacts.",
    )
    args = parser.parse_args()
    github_actions = bool(os.environ.get("GITHUB_ACTIONS"))
    protected = protected_context()
    counts = receipt_counts(Path(args.receipt_dir))
    protected_count = counts["protected_receipt_count"]
    ci_candidate_count = counts["ci_receipt_candidate_count"]
    protected_candidate_count = counts["protected_receipt_candidate_count"]
    candidate_count = ci_candidate_count + protected_candidate_count
    receipt = {
        "self_reported_receipt_count": counts["self_reported_receipt_count"],
        "ci_receipt_candidate_count": ci_candidate_count,
        "protected_receipt_candidate_count": protected_candidate_count,
        "protected_receipt_count": protected_count,
        "receipt_candidate_count": candidate_count,
        "receipt_file_count": counts["receipt_file_count"],
        "ignored_non_receipt_json_count": counts["ignored_non_receipt_json_count"],
        "duplicate_receipt_count": counts["duplicate_receipt_count"],
        "trust_boundary": (
            "protected_receipt"
            if protected_count
            else (
                "protected_receipt_candidate"
                if protected_candidate_count
                else ("ci_artifact_candidate" if ci_candidate_count else "self_reported_receipt")
            )
        ),
        "runner": os.environ.get("RUNNER_NAME") or os.environ.get("COMPUTERNAME") or "",
        "github_actions": github_actions,
        "summary_generated_in_github_actions": github_actions,
        "ci_artifact_receipts_detected": ci_candidate_count > 0,
        "protected_context": protected,
        "receipt_dir": str(Path(args.receipt_dir)),
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "commit_sha": os.environ.get("GITHUB_SHA") or git_sha(),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "notes": (
            "Trusted protected receipt runner signal detected."
            if protected_count
            else (
                "Receipt candidates detected; not protected receipts by themselves."
                if candidate_count
                else "No protected runner detected; ordinary CI/local receipts remain self_reported_receipt."
            )
        ),
    }
    out = Path(args.out)
    write_json(out, receipt)
    md = out.with_suffix(".md")
    md.write_text(
        "# Protected Receipt Summary\n\n"
        f"- self_reported_receipt_count: {receipt['self_reported_receipt_count']}\n"
        f"- ci_receipt_candidate_count: {receipt['ci_receipt_candidate_count']}\n"
        f"- protected_receipt_candidate_count: {receipt['protected_receipt_candidate_count']}\n"
        f"- protected_receipt_count: {receipt['protected_receipt_count']}\n"
        f"- receipt_candidate_count: {receipt['receipt_candidate_count']}\n"
        f"- ignored_non_receipt_json_count: {receipt['ignored_non_receipt_json_count']}\n"
        f"- duplicate_receipt_count: {receipt['duplicate_receipt_count']}\n"
        f"- trust_boundary: {receipt['trust_boundary']}\n"
        f"- summary_runner: {receipt['runner']}\n"
        f"- commit_sha: {receipt['commit_sha'] or 'unavailable'}\n"
        f"- notes: {receipt['notes']}\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
