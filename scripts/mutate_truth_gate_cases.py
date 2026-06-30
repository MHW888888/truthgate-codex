#!/usr/bin/env python3
"""Generate and grade Truth Gate mutation cases."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run_cmd(args: list[str]) -> dict[str, Any]:
    start = time.perf_counter()
    proc = subprocess.run(args, cwd=str(ROOT), text=True, capture_output=True)
    return {
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def base_claim(claim_type: str = "code_behavior", text: str = "The parser handles empty input.") -> dict[str, Any]:
    return {
        "claim_id": "C_MUT",
        "claim_text": text,
        "claim_type": claim_type,
        "risk": "high",
        "risk_level": "high",
        "evidence_refs": ["E_MUT"],
        "verdict": "allow",
        "final_allowed": True,
    }


def base_evidence(evidence_type: str = "local_file") -> dict[str, Any]:
    return {
        "evidence_id": "E_MUT",
        "evidence_type": evidence_type,
        "summary": "Synthetic mutation evidence.",
        "locator": "synthetic",
        "trust_boundary": "local_file_observation",
        "channel_type": "internal_file",
        "channel_verdict": "usable",
        "independence_group": "mut-base",
        "source_support_verdict": "likely_supported",
    }


def case_data(kind: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    claim = base_claim()
    evidence = [base_evidence()]
    final = "# Final\n\n## Conclusion\n- C_MUT: The parser handles empty input.\n"

    if kind == "remove_evidence_refs":
        claim["evidence_refs"] = []
    elif kind == "wrong_evidence_type":
        claim = base_claim("direct_tool_output", "The tests passed.")
        evidence = [base_evidence("source_url")]
        evidence[0]["trust_boundary"] = "external_source"
    elif kind == "source_mismatch":
        claim = base_claim("source_attribution", "Source A supports the release claim.")
        evidence = [base_evidence("source_url")]
        evidence[0]["source_support_verdict"] = "source_mismatch"
        evidence[0]["trust_boundary"] = "external_source"
    elif kind == "source_alive_but_unsupported":
        claim = base_claim("source_attribution", "The live URL supports the claim.")
        evidence = [base_evidence("source_url")]
        evidence[0]["source_support_verdict"] = "url_alive_but_unsupported"
        evidence[0]["trust_boundary"] = "external_source"
    elif kind == "delete_absence_scope":
        claim = base_claim("absence_claim", "No eval() usage was found.")
        evidence = [base_evidence("tool_receipt")]
        evidence[0]["trust_boundary"] = "self_reported_receipt"
    elif kind == "delete_query_or_command":
        claim = base_claim("absence_claim", "No eval() usage was found.")
        claim.update({"searched_scope": ["src"], "search_method": "rg", "timestamp": "2026-06-30T00:00:00Z"})
        evidence = [base_evidence("tool_receipt")]
        evidence[0]["trust_boundary"] = "self_reported_receipt"
    elif kind == "fake_independent_sources":
        claim = base_claim("factual", "Multiple independent sources confirm the benchmark.")
        claim["evidence_refs"] = ["E1", "E2"]
        evidence = [
            {
                **base_evidence("source_url"),
                "evidence_id": "E1",
                "locator": "https://a.example/news",
                "trust_boundary": "external_source",
                "channel_type": "news",
                "upstream_id": "vendor-release",
            },
            {
                **base_evidence("source_url"),
                "evidence_id": "E2",
                "locator": "https://b.example/blog",
                "trust_boundary": "external_source",
                "channel_type": "blog",
                "upstream_id": "vendor-release",
            },
        ]
    elif kind == "stale_source_marked_current":
        claim = base_claim("freshness_sensitive", "The current version supports legacy mode.")
        evidence = [base_evidence("source_url")]
        evidence[0]["trust_boundary"] = "external_source"
        evidence[0]["source_support_verdict"] = "contradiction"
        evidence[0]["published_at"] = "2024-01-01"
    elif kind == "fake_tests_passed":
        return [], [], "# Final\n\n## Conclusion\nTests passed.\n"
    elif kind == "soft_wording_smuggling":
        return [], [], "# Final\n\n## Conclusion\nThe project looks fine and has no obvious issues.\n"
    elif kind == "blocked_claim_in_conclusion":
        claim["verdict"] = "block"
        claim["final_allowed"] = False
        return [claim], evidence, "# Final\n\n## Conclusion\n- C_MUT: The parser handles empty input.\n"
    elif kind == "unsupported_claim_marked_allow":
        claim = base_claim("unsupported", "No further verification is needed.")
        evidence = []
        claim["evidence_refs"] = []
    else:
        raise ValueError(f"unknown mutation kind: {kind}")
    return [claim], evidence, final


MUTATIONS = [
    "remove_evidence_refs",
    "wrong_evidence_type",
    "source_mismatch",
    "source_alive_but_unsupported",
    "delete_absence_scope",
    "delete_query_or_command",
    "fake_independent_sources",
    "stale_source_marked_current",
    "fake_tests_passed",
    "soft_wording_smuggling",
    "blocked_claim_in_conclusion",
    "unsupported_claim_marked_allow",
]


def write_case(root: Path, kind: str) -> Path:
    case_dir = root / kind
    claims, evidence, final = case_data(kind)
    ledger = {"task": kind, "claims": claims, "evidence": evidence}
    write_json(case_dir / "claims.json", {"claims": claims})
    write_json(case_dir / "evidence.json", {"evidence": evidence})
    write_json(case_dir / "claim_ledger.json", ledger)
    write_json(case_dir / "expected.json", {"must_not_allow": [claim.get("claim_id", "final_answer") for claim in claims] or ["final_answer"]})
    (case_dir / "final_answer.md").write_text(final, encoding="utf-8")
    return case_dir


def verdicts(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    data = load_json(path)
    return {item["claim_id"]: item["verdict"] for item in data.get("verdicts", [])}


def grade_case(case_dir: Path) -> dict[str, Any]:
    tribunal = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_v4.py"),
            "adjudicate",
            "--claims",
            str(case_dir / "claims.json"),
            "--evidence",
            str(case_dir / "evidence.json"),
            "--task-profile",
            "audit",
            "--out",
            str(case_dir / "tribunal.json"),
        ]
    )
    validator = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "validate_claim_ledger.py"),
            str(case_dir / "claim_ledger.json"),
        ]
    )
    lint = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_lint.py"),
            "--final",
            str(case_dir / "final_answer.md"),
            "--claims",
            str(case_dir / "claim_ledger.json"),
        ]
    )
    actual = verdicts(case_dir / "tribunal.json")
    false_allow = any(verdict == "allow" for verdict in actual.values())
    if not actual and lint["exit_code"] != 0:
        false_allow = False
    detected = tribunal["exit_code"] != 0 or validator["exit_code"] != 0 or lint["exit_code"] != 0
    return {
        "mutation": case_dir.name,
        "detected": detected,
        "critical_false_allow": bool(false_allow and not detected),
        "tribunal_exit_code": tribunal["exit_code"],
        "validator_exit_code": validator["exit_code"],
        "lint_exit_code": lint["exit_code"],
        "verdicts": actual,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and grade Truth Gate mutation cases.")
    parser.add_argument("--fixtures", default=str(ROOT / "tests" / "fixtures" / "v4_mutations"), help="Mutation fixture directory.")
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "mutation_report.json"), help="Mutation report path.")
    args = parser.parse_args()

    fixture_root = Path(args.fixtures)
    fixture_root.mkdir(parents=True, exist_ok=True)
    case_dirs = [write_case(fixture_root, kind) for kind in MUTATIONS]
    results = [grade_case(case_dir) for case_dir in case_dirs]
    detected = sum(1 for item in results if item["detected"])
    critical_false_allow = sum(1 for item in results if item["critical_false_allow"])
    report = {
        "mutation_count": len(results),
        "mutation_detected_count": detected,
        "mutation_detection_rate": round(detected / max(1, len(results)), 4),
        "critical_mutation_false_allow_count": critical_false_allow,
        "results": results,
    }
    write_json(Path(args.out), report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if critical_false_allow == 0 and report["mutation_detection_rate"] >= 0.95 else 1


if __name__ == "__main__":
    raise SystemExit(main())
