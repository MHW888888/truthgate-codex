#!/usr/bin/env python3
"""Require source spans for allowed high-risk source-backed claims."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


SOURCE_CLAIM_TYPES = {"source_supported", "source_attribution", "citation", "factual", "freshness_sensitive"}
SOURCE_EVIDENCE_TYPES = {"source_url", "external_source", "official_docs", "local_file"}
HIGH_RISK = {"high", "critical"}
GOOD_VERDICTS = {"direct", "partial"}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def refs(claim: dict[str, Any]) -> list[str]:
    value = claim.get("evidence_refs", [])
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    return []


def spans(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(evidence.get("source_span"), dict):
        return [evidence["source_span"]]
    if isinstance(evidence.get("source_spans"), list):
        return [span for span in evidence["source_spans"] if isinstance(span, dict)]
    return []


def span_ok(span: dict[str, Any]) -> bool:
    verdict = str(span.get("support_verdict", "")).lower()
    return bool(span.get("span_locator")) and bool(span.get("support_summary")) and verdict in GOOD_VERDICTS


def check(ledger: dict[str, Any]) -> dict[str, Any]:
    evidence_by_id = {
        str(item.get("evidence_id")): item
        for item in ledger.get("evidence", [])
        if isinstance(item, dict) and item.get("evidence_id")
    }
    checked = 0
    bound = 0
    missing: list[dict[str, str]] = []
    for claim in ledger.get("claims", []):
        claim_type = str(claim.get("claim_type", "")).lower()
        risk = str(claim.get("risk_level", "medium")).lower()
        if claim_type not in SOURCE_CLAIM_TYPES or risk not in HIGH_RISK or claim.get("verdict") != "allow":
            continue
        checked += 1
        source_refs = [
            evidence_by_id[ref]
            for ref in refs(claim)
            if ref in evidence_by_id and evidence_by_id[ref].get("evidence_type") in SOURCE_EVIDENCE_TYPES
        ]
        has_span = any(span_ok(span) for evidence in source_refs for span in spans(evidence))
        if has_span:
            bound += 1
        else:
            missing.append(
                {
                    "claim_id": str(claim.get("claim_id", "")),
                    "claim_text": str(claim.get("claim_text", "")),
                    "reason": "allowed high-risk source claim lacks a direct or partial source_span",
                }
            )
    return {
        "ok": not missing,
        "metrics": {
            "source_backed_high_risk_allowed_count": checked,
            "source_span_bound_count": bound,
            "source_span_missing_count": len(missing),
            "source_span_coverage_rate": round(bound / max(1, checked), 4),
        },
        "missing": missing,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check source-span binding for source-backed high-risk claims.")
    parser.add_argument("--claims", required=True, help="Claim ledger JSON file.")
    parser.add_argument("--out", help="Optional output JSON path.")
    args = parser.parse_args()
    report = check(load_json(Path(args.claims)))
    body = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8")
    print(body, end="")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
