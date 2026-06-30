#!/usr/bin/env python3
"""Convert a git diff or patch into drafted Truth Gate candidate claims."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEPENDENCY_FILES = {
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "requirements.txt",
    "pyproject.toml",
    "poetry.lock",
    "setup.py",
    "setup.cfg",
    "Pipfile",
    "Pipfile.lock",
}
CONFIG_RE = re.compile(r"(^|/)(\.github/|Dockerfile|docker-compose|.*\.(ya?ml|toml|ini|cfg|json))$", re.I)
TEST_RE = re.compile(r"(^|/)(tests?|spec|__tests__)/|(_test|\.test|\.spec)\.", re.I)
CODE_RE = re.compile(r"\.(py|js|jsx|ts|tsx|go|rs|java|cs|cpp|c|h|rb|php|swift|kt)$", re.I)


@dataclass
class FileDiff:
    path: str
    additions: int = 0
    deletions: int = 0
    added_lines: list[str] = field(default_factory=list)
    deleted_lines: list[str] = field(default_factory=list)


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def read_patch(path: Path | None) -> str:
    if path:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    proc = subprocess.run(["git", "diff", "--no-ext-diff"], cwd=str(ROOT), text=True, capture_output=True)
    return proc.stdout


def parse_diff(text: str) -> list[FileDiff]:
    files: list[FileDiff] = []
    current: FileDiff | None = None
    for line in text.splitlines():
        if line.startswith("diff --git "):
            match = re.match(r"diff --git a/(.*?) b/(.*)", line)
            path = match.group(2) if match else line.rsplit(" ", 1)[-1].removeprefix("b/")
            current = FileDiff(path=path)
            files.append(current)
            continue
        if current is None:
            continue
        if line.startswith("+++ b/"):
            current.path = line[6:]
            continue
        if line.startswith("+") and not line.startswith("+++"):
            current.additions += 1
            current.added_lines.append(line[1:])
        elif line.startswith("-") and not line.startswith("---"):
            current.deletions += 1
            current.deleted_lines.append(line[1:])
    return [item for item in files if item.additions or item.deletions]


def classify(path: str, added_lines: list[str]) -> tuple[str, list[str], str]:
    name = Path(path).name
    text = "\n".join(added_lines).lower()
    if name in DEPENDENCY_FILES or "dependencies" in text or "postinstall" in text or "curl | bash" in text:
        return "dependency_api", ["file_observation", "dependency_api_gate", "test_or_install_check_if_claimed"], "dependency or install behavior changed"
    if TEST_RE.search(path):
        return "test_result", ["file_observation", "test_receipt_before_claiming_pass"], "test files or expectations changed"
    if CONFIG_RE.search(path):
        return "config_change", ["file_observation", "build_or_runtime_check_if_behavior_claimed"], "configuration changed"
    if CODE_RE.search(path):
        return "code_behavior", ["file_observation", "focused_test_or_explanation"], "code behavior may have changed"
    return "code_behavior", ["file_observation", "manual_review"], "file content changed"


def build_claims(files: list[FileDiff]) -> dict[str, Any]:
    claims: list[dict[str, Any]] = []
    evidence: list[dict[str, Any]] = []
    for index, item in enumerate(files, start=1):
        claim_type, required_gate, reason = classify(item.path, item.added_lines)
        evidence_id = f"E_DIFF_{index:03d}"
        claim_id = f"C_DIFF_{index:03d}"
        evidence.append(
            {
                "evidence_id": evidence_id,
                "evidence_type": "local_file_observation",
                "locator": item.path,
                "summary": f"Diff touches {item.path}: +{item.additions}/-{item.deletions}.",
                "trust_boundary": "local_file_observation",
                "observed_at": utc_now(),
            }
        )
        claims.append(
            {
                "claim_id": claim_id,
                "claim_text": f"The patch touches {item.path}; {reason}.",
                "claim_type": claim_type,
                "risk_level": "high" if claim_type in {"dependency_api", "test_result", "code_behavior"} else "medium",
                "lifecycle": "drafted",
                "required_gate": required_gate,
                "evidence_refs": [evidence_id],
                "verdict": "unknown",
                "final_allowed": False,
                "source_file": item.path,
                "additions": item.additions,
                "deletions": item.deletions,
            }
        )
    return {
        "claims": claims,
        "evidence": evidence,
        "metrics": {
            "diff_file_count": len(files),
            "drafted_claim_count": len(claims),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate drafted claims from git diff or a patch file.")
    parser.add_argument("--patch", help="Patch file to read; defaults to `git diff --no-ext-diff`.")
    parser.add_argument("--out", default=str(ROOT / ".truth" / "diff_claims.json"))
    args = parser.parse_args()

    report = build_claims(parse_diff(read_patch(Path(args.patch) if args.patch else None)))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
