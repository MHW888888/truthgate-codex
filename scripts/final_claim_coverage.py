#!/usr/bin/env python3
"""Check whether final-answer high-risk claims are covered by the ledger."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CLAIM_ID_RE = re.compile(r"\bC(?:[_-][A-Za-z0-9_-]+|\d[A-Za-z0-9_-]*)\b")
STOPWORDS = {
    "a", "an", "and", "are", "as", "by", "for", "from", "in", "is", "it", "of",
    "on", "or", "the", "to", "was", "were", "with", "this", "that", "claim",
}
COMPATIBLE_TYPES = {
    "tool_result": {"tool_result", "direct_tool_output", "code_behavior"},
    "absence_claim": {"absence_claim", "absence"},
    "source_supported": {"source_supported", "source_attribution", "citation", "factual", "freshness_sensitive"},
    "data_result": {"data_result", "numeric", "calculation"},
    "dependency_api": {"dependency_api", "code_behavior", "source_supported", "source_attribution"},
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def refs(claim: dict[str, Any]) -> list[str]:
    value = claim.get("evidence_refs", [])
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    return []


def is_bound_allowed(claim: dict[str, Any]) -> bool:
    return claim.get("verdict") in {"allow", "warn"} and claim.get("final_allowed", True) is not False and bool(refs(claim))


def tokens(text: str) -> set[str]:
    return {
        item
        for item in re.findall(r"[A-Za-z0-9_./:-]{3,}", text.lower())
        if item not in STOPWORDS
    }


def lexical_match(final_text: str, claim_text: str) -> float:
    final_tokens = tokens(final_text)
    if not final_tokens:
        return 0.0
    return len(final_tokens & tokens(claim_text)) / len(final_tokens)


def load_final_claims(final_path: Path, extract_path: Path | None) -> dict[str, Any]:
    if extract_path:
        return load_json(extract_path)
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "extract_final_claims.py"), "--final", str(final_path)],
        cwd=str(ROOT),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


def coverage(final_claims: dict[str, Any], ledger: dict[str, Any]) -> dict[str, Any]:
    claims = ledger.get("claims", [])
    ledger_by_id = {str(claim.get("claim_id")): claim for claim in claims if claim.get("claim_id")}
    covered = 0
    uncovered: list[dict[str, Any]] = []
    details: list[dict[str, Any]] = []

    for final_claim in final_claims.get("final_claims", []):
        if final_claim.get("in_unknown_section"):
            continue
        compatible = COMPATIBLE_TYPES.get(final_claim["claim_type"], {final_claim["claim_type"]})
        matched_id = ""
        matched_by = ""
        matched_score = 0.0

        for claim_id in final_claim.get("claim_ids_in_line") or CLAIM_ID_RE.findall(final_claim["claim_text"]):
            ledger_claim = ledger_by_id.get(str(claim_id))
            if ledger_claim and is_bound_allowed(ledger_claim):
                matched_id = str(claim_id)
                matched_by = "claim_id"
                matched_score = 1.0
                break

        if not matched_id:
            for ledger_claim in claims:
                if str(ledger_claim.get("claim_type", "")).lower() not in compatible:
                    continue
                if not is_bound_allowed(ledger_claim):
                    continue
                score = lexical_match(final_claim["claim_text"], str(ledger_claim.get("claim_text", "")))
                if score > matched_score:
                    matched_score = score
                    matched_id = str(ledger_claim.get("claim_id", ""))
                    matched_by = "lexical_overlap"

        is_covered = bool(matched_id and matched_score >= 0.28)
        detail = {
            "final_claim_id": final_claim["final_claim_id"],
            "line": final_claim["line"],
            "claim_type": final_claim["claim_type"],
            "claim_text": final_claim["claim_text"],
            "covered": is_covered,
            "matched_claim_id": matched_id if is_covered else "",
            "matched_by": matched_by if is_covered else "",
            "match_score": round(matched_score, 3),
        }
        details.append(detail)
        if is_covered:
            covered += 1
        else:
            uncovered.append(detail)

    total = final_claims.get("metrics", {}).get("final_high_risk_claim_count", len(details))
    return {
        "ok": not uncovered,
        "metrics": {
            "final_high_risk_claim_count": total,
            "ledger_covered_high_risk_claim_count": covered,
            "uncovered_high_risk_claim_count": len(uncovered),
            "coverage_rate": round(covered / max(1, total), 4),
        },
        "details": details,
        "uncovered": uncovered,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check final high-risk claim coverage against a claim ledger.")
    parser.add_argument("--final", required=True, help="Final answer Markdown file.")
    parser.add_argument("--claims", required=True, help="Claim ledger JSON file.")
    parser.add_argument("--extracted", help="Optional extract_final_claims JSON output.")
    parser.add_argument("--out", help="Optional output JSON path.")
    args = parser.parse_args()

    report = coverage(load_final_claims(Path(args.final), Path(args.extracted) if args.extracted else None), load_json(Path(args.claims)))
    body = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8")
    print(body, end="")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
