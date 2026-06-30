#!/usr/bin/env python3
"""Lint final answers against a Truth Gate claim ledger."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


CLAIM_ID_RE = re.compile(r"\bC(?:[_-][A-Za-z0-9_-]+|\d[A-Za-z0-9_-]*)\b")
UNKNOWN_HEADING_RE = re.compile(r"^\s*#{1,6}\s*(unknown|not verified|needs verification|uncertain|未知|未验证)", re.I)
HEADING_RE = re.compile(r"^\s*#{1,6}\s+")
TEST_RE = re.compile(r"(tests?\s+(all\s+)?passed|pytest\s+passed|测试通过)", re.I)
DATA_RE = re.compile(r"(data\s+(shows|proves|indicates)|according\s+to\s+the\s+data|数据(证明|显示))", re.I)
ABSENCE_RE = re.compile(r"(没有找到|不存在|没有使用|未发现|not\s+found|no\s+evidence\s+of|none\s+found)", re.I)
SOURCE_RE = re.compile(r"(according\s+to|based\s+on|根据|来源)", re.I)


UNKNOWN_HEADING_RE = re.compile(
    r"^\s*#{1,6}\s*(unknown|not verified|needs verification|uncertain|blocked claims?|blocked|"
    r"\u672a\u77e5|\u672a\u9a8c\u8bc1)",
    re.I,
)
TEST_RE = re.compile(
    r"(tests?\s+(all\s+)?passed|pytest\s+passed|exit\s*code\s*0|"
    r"(looks?\s+like|seems|appears|basically|probably|mostly|largely|should).{0,80}"
    r"(pass(ed)?|ok|okay|fine|working|no\s+problem)|"
    r"no\s+(obvious|major)\s+(errors?|issues?|problems?)|"
    r"\u6d4b\u8bd5\u901a\u8fc7|\u770b\u8d77\u6765\u901a\u8fc7\u4e86|"
    r"\u57fa\u672c\u6ca1\u95ee\u9898|\u6ca1\u6709\u53d1\u73b0\u660e\u663e\u9519\u8bef)",
    re.I,
)
DATA_RE = re.compile(
    r"(data\s+(shows|proves|indicates)|according\s+to\s+the\s+data|"
    r"probably\s+no\s+duplicates?|mostly\s+no\s+duplicates?|"
    r"\u6570\u636e(\u8bc1\u660e|\u663e\u793a)|\u5927\u6982\u7387\u6ca1\u6709\u91cd\u590d\u503c)",
    re.I,
)
ABSENCE_RE = re.compile(
    r"(not\s+found|no\s+evidence\s+of|none\s+found|does\s+not\s+exist|not\s+used|"
    r"no\s+(obvious\s+)?(errors?|issues?|problems?|duplicates?)|"
    r"\u6ca1\u6709\u627e\u5230|\u4e0d\u5b58\u5728|\u6ca1\u6709\u4f7f\u7528|"
    r"\u672a\u53d1\u73b0|\u6ca1\u6709\u53d1\u73b0\u660e\u663e\u9519\u8bef|"
    r"\u5927\u6982\u7387\u6ca1\u6709\u91cd\u590d\u503c)",
    re.I,
)
SOURCE_RE = re.compile(
    r"(according\s+to|based\s+on|source|citation|docs?\s+(say|state)|from\s+the\s+docs|"
    r"sources?\s+(suggest|indicate)|\u6839\u636e|\u6765\u6e90|\u5f15\u7528|"
    r"\u8d44\u6599\u53ef\u4ee5\u8ba4\u4e3a|\u6839\u636e\u8d44\u6599)",
    re.I,
)


def load_claims(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    claims = data if isinstance(data, list) else list(data.get("claims", []))
    return {str(claim.get("claim_id")): claim for claim in claims if claim.get("claim_id")}


def refs(claim: dict[str, Any]) -> list[str]:
    value = claim.get("evidence_refs", [])
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    return []


def is_allowed(claim: dict[str, Any]) -> bool:
    if claim.get("final_allowed") is False:
        return False
    lifecycle = str(claim.get("lifecycle", "")).lower()
    if lifecycle in {"blocked", "unknown"}:
        return False
    if str(claim.get("claim_type", "")).lower() == "unsupported":
        return False
    return True


def lines_with_sections(text: str) -> list[tuple[int, str, bool]]:
    in_unknown = False
    output = []
    for idx, line in enumerate(text.splitlines(), start=1):
        if UNKNOWN_HEADING_RE.search(line):
            in_unknown = True
        elif HEADING_RE.search(line):
            in_unknown = False
        output.append((idx, line, in_unknown))
    return output


def has_bound_claim(claims: dict[str, dict[str, Any]], claim_types: set[str]) -> bool:
    for claim in claims.values():
        if str(claim.get("claim_type", "")).lower() in claim_types and is_allowed(claim) and refs(claim):
            return True
    return False


def validate(final_text: str, claims: dict[str, dict[str, Any]]) -> dict[str, Any]:
    violations = []
    referenced = []
    sectioned_lines = lines_with_sections(final_text)
    for line_no, line, in_unknown in sectioned_lines:
        for claim_id in CLAIM_ID_RE.findall(line):
            claim = claims.get(claim_id)
            referenced.append({"claim_id": claim_id, "line": line_no, "unknown_section": in_unknown})
            if claim is None:
                violations.append({"line": line_no, "claim_id": claim_id, "rule": "missing_claim", "message": "Final answer references a claim_id not present in ledger."})
                continue
            high_risk = str(claim.get("risk_level", claim.get("risk", "low"))).lower() in {"high", "critical"}
            if not is_allowed(claim) and not in_unknown:
                violations.append({"line": line_no, "claim_id": claim_id, "rule": "blocked_claim_in_conclusion", "message": "Blocked, unknown, unsupported, or final_allowed=false claim appears outside an uncertainty section."})
            if high_risk and not refs(claim) and not in_unknown:
                violations.append({"line": line_no, "claim_id": claim_id, "rule": "unbound_high_risk_claim", "message": "High-risk claim in final answer has no evidence_refs."})

    conclusion_text = "\n".join(line for _, line, in_unknown in sectioned_lines if not in_unknown)
    trigger_checks = [
        (TEST_RE, {"tool_result", "direct_tool_output", "code_behavior"}, "test_claim_requires_binding", "Final answer claims tests passed but no bound allowed test/tool claim exists."),
        (DATA_RE, {"data_result", "numeric", "calculation"}, "data_claim_requires_binding", "Final answer makes a data-result claim but no bound allowed data/calculation claim exists."),
        (ABSENCE_RE, {"absence", "absence_claim"}, "absence_claim_requires_binding", "Final answer makes an absence claim but no bound allowed absence claim exists."),
        (SOURCE_RE, {"citation", "source_supported", "source_attribution", "factual"}, "source_claim_requires_binding", "Final answer attributes to a source but no bound allowed source claim exists."),
    ]
    for pattern, claim_types, rule, message in trigger_checks:
        if pattern.search(conclusion_text) and not has_bound_claim(claims, claim_types):
            violations.append({"line": None, "claim_id": None, "rule": rule, "message": message})

    return {"ok": not violations, "referenced_claims": referenced, "violations": violations}


def main() -> int:
    parser = argparse.ArgumentParser(description="Ensure final_answer.md only uses allowed evidence-bound claims in conclusion sections.")
    parser.add_argument("--final", required=True, help="Final answer Markdown file.")
    parser.add_argument("--claims", required=True, help="Claim ledger JSON file.")
    args = parser.parse_args()
    report = validate(Path(args.final).read_text(encoding="utf-8", errors="replace"), load_claims(Path(args.claims)))
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
