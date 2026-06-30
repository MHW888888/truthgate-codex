#!/usr/bin/env python3
"""Validate a Truth Gate claim ledger.

The script is intentionally small. It checks structural issues and the
highest-value safety invariant: no high-risk allowed claim without evidence.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


VALID_VERDICTS = {"allow", "warn", "unknown", "block"}
VALID_RISK = {"low", "medium", "high", "critical"}
HIGH_RISK = {"high", "critical"}
VALID_EVIDENCE_TYPES = {
    "source_url",
    "local_file",
    "local_file_observation",
    "tool_receipt",
    "receipt",
    "test",
    "test_result",
    "dataset_profile",
    "data_profile",
    "calculation",
    "data_manifest",
    "analysis_result",
    "replay",
    "official_docs",
    "external_source",
    "clean_room",
    "human_verified",
    "user_context",
    "other",
}
VALID_TRUST_BOUNDARIES = {
    "self_reported_receipt",
    "local_file_observation",
    "external_source",
    "protected_receipt",
    "human_verified",
    "unknown",
}
ABSENCE_TYPES = {"absence_claim", "absence"}
ABSENCE_SCOPE_FIELDS = {
    "searched_scope",
    "search_method",
    "query_or_command",
    "timestamp",
}
CLAIM_EVIDENCE_REQUIREMENTS = {
    "direct_tool_output": {"tool_receipt", "receipt", "test", "test_result"},
    "tool_result": {"tool_receipt", "receipt", "test", "test_result"},
    "code_behavior": {"local_file", "local_file_observation", "tool_receipt", "receipt", "test", "test_result"},
    "source_supported": {"source_url", "official_docs", "external_source", "local_file", "other"},
    "source_attribution": {"source_url", "official_docs", "external_source", "local_file", "other"},
    "factual": {"source_url", "official_docs", "external_source", "local_file", "other"},
    "freshness_sensitive": {"source_url", "official_docs", "external_source", "other"},
    "dependency_api": {"source_url", "official_docs", "external_source", "local_file", "tool_receipt", "receipt", "test", "test_result"},
    "calculation": {"calculation", "dataset_profile", "data_profile", "data_manifest", "analysis_result", "tool_receipt", "receipt"},
    "numeric": {"calculation", "dataset_profile", "data_profile", "data_manifest", "analysis_result", "tool_receipt", "receipt"},
    "data_result": {"calculation", "dataset_profile", "data_profile", "data_manifest", "analysis_result", "replay", "tool_receipt", "receipt", "test", "test_result"},
    "absence_claim": {"tool_receipt", "receipt", "test", "test_result", "local_file", "local_file_observation", "source_url", "official_docs", "external_source", "other"},
    "absence": {"tool_receipt", "receipt", "test", "test_result", "local_file", "local_file_observation", "source_url", "official_docs", "external_source", "other"},
}
VERDICT_METRICS = {
    "allow": "allowed_count",
    "warn": "warn_count",
    "unknown": "unknown_count",
    "block": "blocked_count",
}


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("ledger root must be a JSON object")
    return data


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def validate(
    ledger: dict[str, Any],
    *,
    strict_type_match: bool = True,
    require_trust_boundary: bool = False,
) -> tuple[dict[str, int], list[str]]:
    claims = ledger.get("claims", [])
    evidence = ledger.get("evidence", [])
    errors: list[str] = []

    if not isinstance(claims, list):
        return {}, ["claims must be a list"]
    if not isinstance(evidence, list):
        return {}, ["evidence must be a list"]

    evidence_by_id: dict[str, dict[str, Any]] = {}
    for idx, item in enumerate(evidence):
        if not isinstance(item, dict):
            errors.append(f"evidence[{idx}] must be an object")
            continue
        evidence_id = item.get("evidence_id")
        if not evidence_id:
            errors.append(f"evidence[{idx}]: missing evidence_id")
            continue
        evidence_id = str(evidence_id)
        if evidence_id in evidence_by_id:
            errors.append(f"{evidence_id}: duplicate evidence_id")
        evidence_by_id[evidence_id] = item

    metrics = {
        "claim_count": len(claims),
        "evidence_count": len(evidence),
        "allowed_count": 0,
        "warn_count": 0,
        "unknown_count": 0,
        "blocked_count": 0,
        "unbound_high_risk_count": 0,
        "invalid_evidence_ref_count": 0,
        "invalid_evidence_type_count": 0,
        "evidence_type_mismatch_count": 0,
        "invalid_verdict_count": 0,
        "missing_absence_scope_count": 0,
        "missing_trust_boundary_count": 0,
        "invalid_trust_boundary_count": 0,
    }

    for evidence_id, item in evidence_by_id.items():
        evidence_type = item.get("evidence_type")
        if evidence_type not in VALID_EVIDENCE_TYPES:
            metrics["invalid_evidence_type_count"] += 1
            errors.append(f"{evidence_id}: invalid evidence_type {evidence_type!r}")

        trust_boundary = item.get("trust_boundary")
        if not trust_boundary:
            metrics["missing_trust_boundary_count"] += 1
            if require_trust_boundary:
                errors.append(f"{evidence_id}: missing trust_boundary")
        elif trust_boundary not in VALID_TRUST_BOUNDARIES:
            metrics["invalid_trust_boundary_count"] += 1
            errors.append(f"{evidence_id}: invalid trust_boundary {trust_boundary!r}")

    seen_claim_ids: set[str] = set()
    for idx, claim in enumerate(claims):
        if not isinstance(claim, dict):
            errors.append(f"claims[{idx}] must be an object")
            continue

        claim_id = str(claim.get("claim_id") or f"claims[{idx}]")
        if claim_id in seen_claim_ids:
            errors.append(f"{claim_id}: duplicate claim_id")
        seen_claim_ids.add(claim_id)

        verdict = claim.get("verdict")
        if verdict not in VALID_VERDICTS:
            metrics["invalid_verdict_count"] += 1
            errors.append(f"{claim_id}: invalid verdict {verdict!r}")
            continue
        metrics[VERDICT_METRICS[verdict]] += 1

        risk = claim.get("risk_level", "medium")
        if risk not in VALID_RISK:
            errors.append(f"{claim_id}: invalid risk_level {risk!r}")

        refs = [str(ref) for ref in as_list(claim.get("evidence_refs")) if str(ref)]
        invalid_refs = [ref for ref in refs if ref not in evidence_by_id]
        if invalid_refs:
            metrics["invalid_evidence_ref_count"] += len(invalid_refs)
            errors.append(f"{claim_id}: unknown evidence_refs {invalid_refs}")

        if verdict == "allow" and risk in HIGH_RISK and not refs:
            metrics["unbound_high_risk_count"] += 1
            errors.append(f"{claim_id}: high-risk allowed claim has no evidence_refs")

        claim_type = claim.get("claim_type")
        if (
            strict_type_match
            and verdict == "allow"
            and risk in HIGH_RISK
            and claim_type in CLAIM_EVIDENCE_REQUIREMENTS
            and refs
            and not invalid_refs
        ):
            actual_types = {
                evidence_by_id[ref].get("evidence_type")
                for ref in refs
                if ref in evidence_by_id
            }
            required_types = CLAIM_EVIDENCE_REQUIREMENTS[claim_type]
            if actual_types.isdisjoint(required_types):
                metrics["evidence_type_mismatch_count"] += 1
                errors.append(
                    f"{claim_id}: {claim_type} requires one of {sorted(required_types)}, "
                    f"got {sorted(str(item) for item in actual_types)}"
                )

        if verdict in {"allow", "warn"} and claim_type in ABSENCE_TYPES:
            missing_scope = [field for field in ABSENCE_SCOPE_FIELDS if not claim.get(field)]
            if missing_scope:
                metrics["missing_absence_scope_count"] += 1
                errors.append(f"{claim_id}: absence claim missing scope fields {missing_scope}")

        if verdict == "allow" and claim.get("claim_type") == "unsupported":
            errors.append(f"{claim_id}: unsupported claim cannot be allowed")

    return metrics, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Truth Gate claim ledger JSON file.")
    parser.add_argument("ledger", type=Path, help="Path to claim ledger JSON")
    parser.add_argument("--metrics-out", type=Path, help="Optional path to write metrics JSON")
    parser.add_argument(
        "--no-strict-type-match",
        action="store_true",
        help="Do not require high-risk allowed claims to use evidence types matching their claim type.",
    )
    parser.add_argument(
        "--require-trust-boundary",
        action="store_true",
        help="Fail if evidence items omit trust_boundary.",
    )
    args = parser.parse_args()

    try:
        ledger = load_json(args.ledger)
        metrics, errors = validate(
            ledger,
            strict_type_match=not args.no_strict_type_match,
            require_trust_boundary=args.require_trust_boundary,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.metrics_out:
        args.metrics_out.parent.mkdir(parents=True, exist_ok=True)
        args.metrics_out.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    if errors:
        print("\nErrors:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
