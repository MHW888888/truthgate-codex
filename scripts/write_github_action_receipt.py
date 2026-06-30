#!/usr/bin/env python3
"""Run a command and write a GitHub Action receipt candidate.

Ordinary GitHub Action output is treated as `ci_receipt_candidate`
(`trust_boundary=ci_artifact_candidate`) rather than a protected receipt. It
becomes `protected_receipt` only when explicit trusted-runner signals are
present.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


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


def protected_candidate_context() -> bool:
    if not os.environ.get("GITHUB_ACTIONS"):
        return False
    return (
        truthy(os.environ.get("TRUTH_GATE_PROTECTED_RECEIPT_CANDIDATE"))
        or truthy(os.environ.get("GITHUB_REF_PROTECTED"))
        or os.environ.get("TRUTH_GATE_RECEIPT_CODE_SOURCE", "").lower() in {"base_ref", "pinned_action"}
    )


def summarize(text: str, limit: int = 800) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[:limit] + "...[truncated]"


def git_sha() -> str:
    proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True, capture_output=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def artifact_hash(paths: list[str], stdout: str, stderr: str) -> str:
    digest = hashlib.sha256()
    digest.update(stdout.encode("utf-8", errors="replace"))
    digest.update(stderr.encode("utf-8", errors="replace"))
    for raw in paths:
        path = Path(raw)
        if not path.is_absolute():
            path = ROOT / path
        if path.exists() and path.is_file():
            digest.update(str(path).encode("utf-8", errors="replace"))
            digest.update(path.read_bytes())
    return digest.hexdigest()


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a command and write a GitHub Action receipt candidate.")
    parser.add_argument("--out", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--expected-exit-code", type=int, default=0)
    parser.add_argument("--artifact", action="append", default=[])
    parser.add_argument("--cwd", default=str(ROOT))
    parser.add_argument("--command", help="Display command; defaults to the command after --.")
    parser.add_argument("cmd", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if not cmd:
        parser.error("command required after --")

    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    proc = subprocess.run(cmd, cwd=args.cwd, text=True, capture_output=True)
    finished = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    protected = protected_context()
    github_actions = bool(os.environ.get("GITHUB_ACTIONS"))
    protected_candidate = protected_candidate_context()
    if protected:
        receipt_type = "protected_receipt"
        trust_boundary = "protected_receipt"
    elif protected_candidate:
        receipt_type = "protected_receipt_candidate"
        trust_boundary = "protected_receipt_candidate"
    elif github_actions:
        receipt_type = "ci_receipt_candidate"
        trust_boundary = "ci_artifact_candidate"
    else:
        receipt_type = "self_reported_receipt"
        trust_boundary = "self_reported_receipt"
    if protected:
        protection_note = "Trusted protected receipt runner signal detected."
    elif protected_candidate:
        protection_note = "Protected receipt candidate; still not a protected receipt."
    elif github_actions:
        protection_note = "GitHub Action artifact candidate; not a protected receipt by itself."
    else:
        protection_note = "Local run; self-reported receipt only."
    receipt = {
        "receipt_schema_version": "v4.5",
        "receipt_type": receipt_type,
        "trust_boundary": trust_boundary,
        "label": args.label,
        "job_name": os.environ.get("GITHUB_JOB", ""),
        "runner": os.environ.get("RUNNER_NAME") or os.environ.get("COMPUTERNAME") or "",
        "github_actions": github_actions,
        "protected_context": protected,
        "protection_note": protection_note,
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT", ""),
        "commit_sha": os.environ.get("GITHUB_SHA") or git_sha(),
        "workflow": os.environ.get("GITHUB_WORKFLOW", "truth-gate.yml"),
        "command": args.command or " ".join(cmd),
        "expected_exit_code": args.expected_exit_code,
        "exit_code": proc.returncode,
        "exit_code_matches_expected": proc.returncode == args.expected_exit_code,
        "stdout_summary": summarize(proc.stdout),
        "stderr_summary": summarize(proc.stderr),
        "artifact_hash": artifact_hash(args.artifact, proc.stdout, proc.stderr),
        "started_at": started,
        "timestamp": finished,
    }
    write_json(Path(args.out), receipt)
    print(json.dumps(receipt, indent=2, ensure_ascii=False, sort_keys=True))
    return 0 if proc.returncode == args.expected_exit_code else proc.returncode or 1


if __name__ == "__main__":
    raise SystemExit(main())
