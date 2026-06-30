#!/usr/bin/env python3
"""Run a command and write a CI-style receipt.

GitHub Actions alone is not a protected boundary when this script is loaded
from the checked-out PR. The receipt is marked `protected_receipt` only when
an explicit trusted-runner signal is present. Otherwise CI and local receipts
remain `self_reported_receipt`.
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


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def summarize(text: str, limit: int = 800) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[:limit] + "...[truncated]"


def artifact_hash(paths: list[str], stdout: str, stderr: str) -> str:
    digest = hashlib.sha256()
    digest.update(stdout.encode("utf-8", errors="replace"))
    digest.update(stderr.encode("utf-8", errors="replace"))
    for raw in paths:
        path = Path(raw)
        if not path.is_absolute():
            path = ROOT / path
        if path.exists() and path.is_file():
            digest.update(str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path).encode("utf-8"))
            digest.update(path.read_bytes())
    return digest.hexdigest()


def git_sha() -> str:
    proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True, capture_output=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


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


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a command and write a Truth Gate CI-style receipt.")
    parser.add_argument("--out", required=True, help="Receipt JSON path.")
    parser.add_argument("--label", default="ci-command", help="Human-readable receipt label.")
    parser.add_argument("--artifact", action="append", default=[], help="Artifact file to include in artifact_hash; repeatable.")
    parser.add_argument("--cwd", default=str(ROOT), help="Command working directory.")
    parser.add_argument("--command", help="Display command; defaults to the command after --.")
    parser.add_argument("cmd", nargs=argparse.REMAINDER, help="Command to run, usually after --.")
    args = parser.parse_args()

    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if not cmd:
        parser.error("command required after --")

    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    proc = subprocess.run(cmd, cwd=args.cwd, text=True, capture_output=True)
    finished_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    protected = protected_context()
    github_actions = bool(os.environ.get("GITHUB_ACTIONS"))
    receipt = {
        "receipt_type": "protected_receipt" if protected else ("ci_receipt" if github_actions else "self_reported_receipt"),
        "trust_boundary": "protected_receipt" if protected else "self_reported_receipt",
        "label": args.label,
        "runner": os.environ.get("RUNNER_NAME") or os.environ.get("COMPUTERNAME") or "",
        "github_actions": github_actions,
        "protected_context": protected,
        "protection_note": (
            "Trusted receipt runner signal detected."
            if protected
            else "Not protected: CI/local receipt code may come from the checked-out workspace."
        ),
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "commit_sha": os.environ.get("GITHUB_SHA") or git_sha(),
        "command": args.command or " ".join(cmd),
        "cwd": str(Path(args.cwd).resolve()),
        "exit_code": proc.returncode,
        "stdout_summary": summarize(proc.stdout),
        "stderr_summary": summarize(proc.stderr),
        "artifact_hash": artifact_hash(args.artifact, proc.stdout, proc.stderr),
        "started_at": started_at,
        "timestamp": finished_at,
    }
    write_json(Path(args.out), receipt)
    print(json.dumps(receipt, indent=2, ensure_ascii=False, sort_keys=True))
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
