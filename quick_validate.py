#!/usr/bin/env python3
"""Quick structural validation for the Truth Gate skill package."""

from __future__ import annotations

import argparse
import compileall
import json
import re
import sys
from pathlib import Path
from typing import Any


REQUIRED_SCRIPTS = [
    "validate_claim_ledger.py",
    "write_agent_operating_contract.py",
    "diff_to_claims.py",
    "truth_gate_v4.py",
    "truth_gate_lint.py",
    "extract_final_claims.py",
    "final_claim_coverage.py",
    "source_span_check.py",
    "write_ci_receipt.py",
    "write_github_action_receipt.py",
    "build_codex_failure_challenge_pack.py",
    "run_codex_failure_challenge_pack.py",
    "grade_codex_failure_challenge_pack.py",
    "v4_4_release_decision.py",
    "v4_5_release_decision.py",
]

REQUIRED_REFERENCES = [
    "ledger-schema.md",
]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def extract_frontmatter(text: str) -> str | None:
    if not text.startswith("---"):
        return None
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, flags=re.S)
    return match.group(1) if match else None


def minimal_yaml_check(text: str, label: str, errors: list[str]) -> dict[str, str]:
    """Validate the tiny YAML subset used by skill metadata files."""
    parsed: dict[str, str] = {}
    stack: list[int] = [0]
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if "\t" in raw:
            errors.append(f"{label}:{lineno}: tabs are not allowed in YAML indentation")
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent % 2:
            errors.append(f"{label}:{lineno}: indentation should use multiples of two spaces")
        while stack and indent < stack[-1]:
            stack.pop()
        if indent > stack[-1]:
            stack.append(indent)
        line = raw.strip()
        if ":" not in line:
            errors.append(f"{label}:{lineno}: expected a key/value mapping")
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            errors.append(f"{label}:{lineno}: empty YAML key")
        if value.count('"') % 2 or value.count("'") % 2:
            errors.append(f"{label}:{lineno}: unbalanced quote")
        parsed[key] = value.strip('"').strip("'")
    return parsed


def validate(root: Path) -> tuple[bool, dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []

    skill = root / "SKILL.md"
    if not skill.exists():
        errors.append("SKILL.md is missing")
    else:
        frontmatter = extract_frontmatter(read_text(skill))
        if frontmatter is None:
            errors.append("SKILL.md frontmatter is missing or malformed")
        else:
            meta = minimal_yaml_check(frontmatter, "SKILL.md frontmatter", errors)
            if not meta.get("name"):
                errors.append("SKILL.md frontmatter missing name")
            if not meta.get("description"):
                errors.append("SKILL.md frontmatter missing description")

    openai_yaml = root / "agents" / "openai.yaml"
    if not openai_yaml.exists():
        errors.append("agents/openai.yaml is missing")
    else:
        minimal_yaml_check(read_text(openai_yaml), "agents/openai.yaml", errors)

    scripts = root / "scripts"
    if not scripts.exists() or not scripts.is_dir():
        errors.append("scripts/ directory is missing")
    else:
        for name in REQUIRED_SCRIPTS:
            if not (scripts / name).exists():
                errors.append(f"required script missing: scripts/{name}")
        compile_ok = compileall.compile_dir(str(scripts), quiet=1)
        if not compile_ok:
            errors.append("one or more scripts failed py_compile")

    references = root / "references"
    for name in REQUIRED_REFERENCES:
        if not (references / name).exists():
            errors.append(f"required reference missing: references/{name}")

    if not (root / "README.md").exists():
        warnings.append("README.md is missing")
    if not (root / "truthgate.yaml").exists():
        warnings.append("truthgate.yaml is missing")

    result = {
        "ok": not errors,
        "root": str(root),
        "errors": errors,
        "warnings": warnings,
    }
    return not errors, result


def main() -> int:
    parser = argparse.ArgumentParser(description="Quick-validate a Truth Gate skill package.")
    parser.add_argument("root", nargs="?", default=".", help="Skill package root.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args()

    ok, result = validate(Path(args.root).resolve())
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
    elif ok:
        print("Skill is valid!")
        if result["warnings"]:
            print("Warnings:")
            for warning in result["warnings"]:
                print(f"- {warning}")
    else:
        print("Skill is invalid.")
        for error in result["errors"]:
            print(f"- {error}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
