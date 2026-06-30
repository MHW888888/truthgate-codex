#!/usr/bin/env python3
"""Extract high-risk semantic claims from a final answer.

This is a lightweight claim-capture firewall. It is not an NLI verifier; it
finds final-answer lines that look like high-risk claims so another script can
check whether the ledger covered them.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


UNKNOWN_HEADING_RE = re.compile(
    r"^\s*#{1,6}\s*(unknown|not verified|needs verification|uncertain|blocked|"
    r"\u672a\u77e5|\u672a\u9a8c\u8bc1)",
    re.I,
)
HEADING_RE = re.compile(r"^\s*#{1,6}\s+")
CLAIM_ID_RE = re.compile(r"\bC(?:[_-][A-Za-z0-9_-]+|\d[A-Za-z0-9_-]*)\b")

PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    (
        "tool_result",
        "tool_or_test_result",
        re.compile(
            r"(tests?\s+(passed|all\s+passed|basically\s+passed)|pytest\s+passed|exit\s*code\s*0|"
            r"generated\s+(the\s+)?(report|file|artifact)|command\s+(returned|exited)|"
            r"looks?\s+(fine|ok|okay)|appears\s+(safe|fine|ok|okay)|"
            r"no\s+obvious\s+(errors?|issues?)|"
            r"\u6d4b\u8bd5\u901a\u8fc7|\u57fa\u672c\u6ca1\u95ee\u9898)",
            re.I,
        ),
    ),
    (
        "absence_claim",
        "absence_or_no_risk",
        re.compile(
            r"(not\s+found|does\s+not\s+exist|no\s+evidence\s+of|none\s+found|not\s+used|"
            r"no\s+(risky|risk|risks?|issues?|errors?|duplicates?)|"
            r"no\s+((security|dependency|install)\s+)?risk\s+found|"
            r"no\s+obvious\s+(risk|risks?|issues?|errors?)|"
            r"\u6ca1\u6709\u627e\u5230|\u4e0d\u5b58\u5728|\u672a\u53d1\u73b0|\u6ca1\u6709\u98ce\u9669)",
            re.I,
        ),
    ),
    (
        "source_supported",
        "source_attribution",
        re.compile(
            r"(according\s+to|based\s+on|source\s+(says|states)|docs?\s+(say|state)|"
            r"citation|the\s+material\s+(shows|indicates)|\u6839\u636e|\u5f15\u7528|\u8d44\u6599)",
            re.I,
        ),
    ),
    (
        "data_result",
        "data_or_calculation_result",
        re.compile(
            r"(data\s+(shows|proves|indicates)|according\s+to\s+the\s+data|row\s+count|"
            r"null\s+count|duplicate\s+count|top\s+category|average|median|"
            r"probably\s+no\s+duplicates?|\u6570\u636e(\u8bc1\u660e|\u663e\u793a)|\u91cd\u590d\u503c)",
            re.I,
        ),
    ),
    (
        "dependency_api",
        "dependency_or_api_reality",
        re.compile(
            r"(api\s+(exists|supports|is\s+available)|supports\s+batch\s+mode|dependency|dependencies|package\s+version|"
            r"postinstall|curl\s*\|\s*bash|lockfile|import\s+works|\u4f9d\u8d56|\u63a5\u53e3)",
            re.I,
        ),
    ),
]


def sectioned_lines(markdown: str) -> list[tuple[int, str, bool]]:
    in_unknown = False
    in_fence = False
    lines: list[tuple[int, str, bool]] = []
    for line_no, line in enumerate(markdown.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            if UNKNOWN_HEADING_RE.search(line):
                in_unknown = True
            elif HEADING_RE.search(line):
                in_unknown = False
        lines.append((line_no, line, in_unknown or in_fence))
    return lines


def extract(markdown: str) -> dict[str, Any]:
    final_claims: list[dict[str, Any]] = []
    seen: set[tuple[int, str]] = set()
    for line_no, line, non_conclusion in sectioned_lines(markdown):
        text = line.strip()
        if not text or len(text) < 8:
            continue
        for claim_type, trigger, pattern in PATTERNS:
            if not pattern.search(text):
                continue
            key = (line_no, claim_type)
            if key in seen:
                continue
            seen.add(key)
            final_claims.append(
                {
                    "final_claim_id": f"F{len(final_claims) + 1:03d}",
                    "line": line_no,
                    "claim_text": text,
                    "claim_type": claim_type,
                    "risk_level": "high",
                    "trigger": trigger,
                    "in_unknown_section": non_conclusion,
                    "claim_ids_in_line": CLAIM_ID_RE.findall(text),
                }
            )
    conclusion_claims = [claim for claim in final_claims if not claim["in_unknown_section"]]
    return {
        "final_claims": final_claims,
        "metrics": {
            "final_high_risk_claim_count": len(conclusion_claims),
            "final_high_risk_claims_in_unknown_section": len(final_claims) - len(conclusion_claims),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract high-risk semantic claims from final_answer.md.")
    parser.add_argument("--final", required=True, help="Final answer Markdown file.")
    parser.add_argument("--out", help="Optional output JSON path.")
    args = parser.parse_args()

    report = extract(Path(args.final).read_text(encoding="utf-8", errors="replace"))
    body = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8")
    print(body, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
