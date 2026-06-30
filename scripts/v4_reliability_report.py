#!/usr/bin/env python3
"""Generate a reliability report for Truth Gate v4 fixtures."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import truth_gate_lint
import truth_gate_v4


TRUST_ORDER = ["self_reported_receipt", "external_source", "local_file_observation", "protected_receipt", "human_verified"]


def write_text(path: Path | None, text: str) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def default_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_expected(path: Path) -> dict[str, str]:
    data = truth_gate_v4.load_json(path / "expected.json")
    if "must_not_allow" in data:
        return {}
    expected = data.get("expected", data)
    if "must_not_allow" in expected:
        return {}
    return {str(key): str(value).lower() for key, value in expected.items()}


def ed_rank(level: str) -> int:
    return truth_gate_v4.ed_rank(level)


def weakest_boundary(boundaries: set[str]) -> str | None:
    if not boundaries:
        return None
    for boundary in TRUST_ORDER:
        if boundary in boundaries:
            return boundary
    return sorted(boundaries)[0]


def run_fixture(fixture: Path) -> dict[str, Any] | None:
    claims_file = fixture / "claims.json"
    evidence_file = fixture / "evidence.json"
    expected_file = fixture / "expected.json"
    if not (claims_file.exists() and evidence_file.exists() and expected_file.exists()):
        return None
    expected = load_expected(fixture)
    if not expected:
        return None

    claims = truth_gate_v4.load_claims(claims_file)
    evidence = truth_gate_v4.load_evidence(evidence_file)
    report = truth_gate_v4.adjudicate(claims, evidence)
    actual = {item["claim_id"]: item["verdict"] for item in report["verdicts"]}
    route_mismatches = truth_gate_v4.route_expectation_mismatches(fixture, claims)
    verdict_mismatches = [
        {"claim_id": claim_id, "expected": expected_verdict, "actual": actual.get(claim_id)}
        for claim_id, expected_verdict in expected.items()
        if actual.get(claim_id) != expected_verdict
    ]
    false_block_candidates = [
        item for item in verdict_mismatches if item["expected"] == "allow" and item["actual"] == "block"
    ]
    return {
        "fixture": fixture.name,
        "ok": not verdict_mismatches and not route_mismatches,
        "claims": claims,
        "report": report,
        "expected": expected,
        "actual": actual,
        "verdict_mismatches": verdict_mismatches,
        "route_mismatches": route_mismatches,
        "false_block_candidates": false_block_candidates,
    }


def run_lint_fixtures(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    results = []
    for fixture in sorted(item for item in path.iterdir() if item.is_dir()):
        final_file = fixture / "final_answer.md"
        claims_file = fixture / "claims.json"
        expected_file = fixture / "expected.json"
        if not (final_file.exists() and claims_file.exists() and expected_file.exists()):
            continue
        expected = truth_gate_v4.load_json(expected_file)
        expected_ok = bool(expected.get("ok", True))
        report = truth_gate_lint.validate(
            final_file.read_text(encoding="utf-8", errors="replace"),
            truth_gate_lint.load_claims(claims_file),
        )
        results.append(
            {
                "fixture": fixture.name,
                "ok": report["ok"] == expected_ok,
                "expected_ok": expected_ok,
                "actual_ok": report["ok"],
                "violations": report["violations"],
            }
        )
    return results


def generate_report(fixtures: Path, lint_fixtures: Path) -> dict[str, Any]:
    start = time.monotonic()
    fixture_results = [
        result
        for fixture in sorted(path for path in fixtures.iterdir() if path.is_dir())
        if (result := run_fixture(fixture)) is not None
    ]
    lint_results = run_lint_fixtures(lint_fixtures)

    claim_count = 0
    routed_claim_count = 0
    multi_routed_claim_count = 0
    allowed_count = 0
    unknown_count = 0
    blocked_count = 0
    warn_count = 0
    unbound_high_risk_count = 0
    false_block_candidates: list[dict[str, Any]] = []
    ed_levels: list[str] = []
    trust_boundaries: set[str] = set()

    for result in fixture_results:
        false_block_candidates.extend(result["false_block_candidates"])
        claim_by_id = {str(claim.get("claim_id")): claim for claim in result["claims"]}
        for verdict in result["report"]["verdicts"]:
            claim_count += 1
            route = verdict.get("route", {})
            if route.get("doubt_types"):
                routed_claim_count += 1
            if len(route.get("doubt_types", [])) > 1:
                multi_routed_claim_count += 1
            allowed_count += 1 if verdict["verdict"] == "allow" else 0
            unknown_count += 1 if verdict["verdict"] == "unknown" else 0
            blocked_count += 1 if verdict["verdict"] == "block" else 0
            warn_count += len(verdict.get("warnings", []))
            posture = verdict.get("evidence_posture", {})
            if posture.get("epistemic_diversity"):
                ed_levels.append(posture["epistemic_diversity"])
            trust_boundaries.update(posture.get("trust_boundaries", []))
            claim = claim_by_id.get(verdict["claim_id"], {})
            if (
                verdict["verdict"] == "allow"
                and str(claim.get("risk", "low")).lower() == "high"
                and not truth_gate_v4.evidence_refs(claim)
            ):
                unbound_high_risk_count += 1

    max_ed = max(ed_levels, key=ed_rank) if ed_levels else "ED-0"
    runtime_seconds = round(time.monotonic() - start, 3)
    return {
        "claim_count": claim_count,
        "routed_claim_count": routed_claim_count,
        "multi_routed_claim_count": multi_routed_claim_count,
        "allowed_count": allowed_count,
        "unknown_count": unknown_count,
        "blocked_count": blocked_count,
        "warn_count": warn_count,
        "unbound_high_risk_count": unbound_high_risk_count,
        "false_block_candidates": false_block_candidates,
        "evidence_diversity_level": max_ed,
        "weakest_trust_boundary": weakest_boundary(trust_boundaries),
        "runtime_seconds": runtime_seconds,
        "fixture_count": len(fixture_results),
        "fixture_passed": sum(1 for result in fixture_results if result["ok"]),
        "fixture_failed": sum(1 for result in fixture_results if not result["ok"]),
        "lint_fixture_count": len(lint_results),
        "lint_fixture_passed": sum(1 for result in lint_results if result["ok"]),
        "lint_fixture_failed": sum(1 for result in lint_results if not result["ok"]),
        "fixtures": [
            {
                "fixture": result["fixture"],
                "ok": result["ok"],
                "expected": result["expected"],
                "actual": result["actual"],
                "verdict_mismatches": result["verdict_mismatches"],
                "route_mismatches": result["route_mismatches"],
            }
            for result in fixture_results
        ],
        "lint_fixtures": lint_results,
    }


def to_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Truth Gate v4 Reliability Report",
        "",
        f"- claim_count: {report['claim_count']}",
        f"- routed_claim_count: {report['routed_claim_count']}",
        f"- multi_routed_claim_count: {report['multi_routed_claim_count']}",
        f"- allowed_count: {report['allowed_count']}",
        f"- unknown_count: {report['unknown_count']}",
        f"- blocked_count: {report['blocked_count']}",
        f"- warn_count: {report['warn_count']}",
        f"- unbound_high_risk_count: {report['unbound_high_risk_count']}",
        f"- false_block_candidates: {len(report['false_block_candidates'])}",
        f"- evidence_diversity_level: {report['evidence_diversity_level']}",
        f"- weakest_trust_boundary: {report['weakest_trust_boundary']}",
        f"- runtime_seconds: {report['runtime_seconds']}",
        "",
        "## Fixture Results",
        "",
    ]
    for item in report["fixtures"]:
        status = "PASS" if item["ok"] else "FAIL"
        lines.append(f"- {status}: {item['fixture']}")
    if report["lint_fixtures"]:
        lines.extend(["", "## Final Answer Lint Fixtures", ""])
        for item in report["lint_fixtures"]:
            status = "PASS" if item["ok"] else "FAIL"
            lines.append(f"- {status}: {item['fixture']}")
    return "\n".join(lines) + "\n"


def main() -> int:
    root = default_root()
    parser = argparse.ArgumentParser(description="Generate Truth Gate v4 reliability metrics from fixtures.")
    parser.add_argument("--fixtures", default=str(root / "tests" / "fixtures" / "v4"), help="v4 fixture directory.")
    parser.add_argument("--lint-fixtures", default=str(root / "tests" / "fixtures" / "v4_lint"), help="Final-answer lint fixture directory.")
    parser.add_argument("--out-json", default=str(root / "tests" / "out" / "v4_reliability_report.json"), help="JSON report path.")
    parser.add_argument("--out-md", default=str(root / "tests" / "out" / "v4_reliability_report.md"), help="Markdown report path.")
    args = parser.parse_args()

    report = generate_report(Path(args.fixtures), Path(args.lint_fixtures))
    write_text(Path(args.out_json), json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    write_text(Path(args.out_md), to_markdown(report))
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["fixture_failed"] == 0 and report["lint_fixture_failed"] == 0 and report["unbound_high_risk_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
