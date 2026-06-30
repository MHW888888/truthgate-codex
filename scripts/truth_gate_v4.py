#!/usr/bin/env python3
"""Truth Gate v4: Doubt Router + Evidence Tribunal."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


RISK_ORDER = {"low": 1, "medium": 2, "high": 3}
SOURCE_BAD = {"source_mismatch", "url_alive_but_unsupported", "contradiction", "inaccessible_source"}
WEAK_CHANNELS = {"weak", "risky", "unknown", ""}
EXEC_TYPES = {"receipt", "tool_receipt", "test", "test_result", "lint", "typecheck", "build"}
CODE_TYPES = EXEC_TYPES | {"local_file_observation", "local_file"}
DATA_TYPES = {
    "receipt",
    "tool_receipt",
    "test_result",
    "calculation",
    "data_manifest",
    "data_profile",
    "dataset_profile",
    "analysis_result",
    "replay",
}
SOURCE_TYPES = {"external_source", "official_docs", "source_url", "local_file", "human_verified", "user_context", "other"}
ABSENCE_RE = re.compile(r"(没有找到|不存在|没有使用|未发现|not\s+found|no\s+evidence\s+of|none\s+found|does\s+not\s+exist)", re.I)
TEST_RE = re.compile(r"\b(test|pytest|passed|lint|typecheck|build)\b", re.I)
SOURCE_RE = re.compile(r"(according\s+to|based\s+on|source|citation|根据|来源|引用)", re.I)
NUMBER_RE = re.compile(r"\d")
ABSENCE_RE = re.compile(
    r"(not\s+found|no\s+evidence\s+of|none\s+found|does\s+not\s+exist|not\s+used|"
    r"no\s+duplicates?|no\s+obvious\s+(errors?|issues?|problems?)|"
    r"\u6ca1\u6709\u627e\u5230|\u4e0d\u5b58\u5728|\u6ca1\u6709\u4f7f\u7528|"
    r"\u672a\u53d1\u73b0|\u6ca1\u6709\u91cd\u590d)",
    re.I,
)
TEST_RE = re.compile(r"\b(test|tests|pytest|unittest|passed|pass|lint|typecheck|build|exit\s*code\s*0)\b|\u6d4b\u8bd5\u901a\u8fc7", re.I)
TEST_SOFT_RE = re.compile(
    r"((looks?\s+like|seems|appears|basically|probably|mostly|largely|should).{0,80}"
    r"\b(pass(ed)?|ok|okay|fine|working|no\s+problem)\b|"
    r"\b(no\s+obvious|no\s+major)\s+(errors?|issues?|problems?)\b|"
    r"\u57fa\u672c\u6ca1\u95ee\u9898|\u770b\u8d77\u6765\u901a\u8fc7\u4e86|"
    r"\u6ca1\u6709\u53d1\u73b0\u660e\u663e\u9519\u8bef)",
    re.I,
)
SOURCE_RE = re.compile(
    r"(according\s+to|based\s+on|source|citation|docs?\s+(say|state)|from\s+the\s+docs|"
    r"sources?\s+(suggest|indicate)|\u6839\u636e|\u6765\u6e90|\u5f15\u7528|\u8d44\u6599)",
    re.I,
)
FRESHNESS_RE = re.compile(
    r"\b(latest|current|recent|now|today|as\s+of|version|v\d+(?:\.\d+)*|api\s+version|released|20\d{2})\b|"
    r"\u6700\u65b0|\u5f53\u524d|\u7248\u672c",
    re.I,
)
WORD_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")

GATE_BY_DOUBT = {
    "tool_use": "receipt_join",
    "code_behavior": "test_or_typecheck_or_file_observation",
    "numeric": "calculation_or_data_manifest",
    "data_result": "data_replay_or_sanity_check",
    "absence": "absence_scope_gate",
    "source_attribution": "provenance_check",
    "factual": "channel_diversity_check",
    "freshness": "freshness_check",
    "private_context": "interaction_gate",
    "recommendation": "challenge_and_interaction_gate",
    "general": "bound_evidence_or_uncertainty",
}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: str | None, data: Any) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
    if path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(text)


def load_claims(path: Path) -> list[dict[str, Any]]:
    data = load_json(path)
    if isinstance(data, list):
        return data
    return list(data.get("claims", [])) if isinstance(data, dict) else []


def load_evidence(path: Path | None) -> list[dict[str, Any]]:
    if path is None:
        return []
    data = load_json(path)
    if isinstance(data, list):
        return data
    return list(data.get("evidence", [])) if isinstance(data, dict) else []


def evidence_id(item: dict[str, Any]) -> str | None:
    for key in ("evidence_id", "id", "receipt_id", "source_id"):
        value = item.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def evidence_refs(claim: dict[str, Any]) -> list[str]:
    value = claim.get("evidence_refs", [])
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    return []


def route_claim(claim: dict[str, Any]) -> dict[str, Any]:
    claim_type = str(claim.get("claim_type", "")).lower()
    text = str(claim.get("claim_text", ""))
    doubt_types: list[str] = []
    required_paths: list[str] = []
    required_gates: list[str] = []

    def add(doubt: str, path: str) -> None:
        if doubt not in doubt_types:
            doubt_types.append(doubt)
        if path not in required_paths:
            required_paths.append(path)
        gate = GATE_BY_DOUBT.get(doubt)
        if gate and gate not in required_gates:
            required_gates.append(gate)

    if claim_type == "code_behavior":
        add("code_behavior", "test/typecheck/lint/file_observation")
    if claim_type == "tool_result" or TEST_RE.search(text) or TEST_SOFT_RE.search(text):
        add("tool_use", "receipt/test/build/typecheck/lint")
    if claim_type in {"numeric", "calculation"} or NUMBER_RE.search(text):
        add("numeric", "calculation/data_manifest/receipt")
    if claim_type == "data_result":
        add("data_result", "data_manifest/replay/sanity_checks")
    if claim_type == "absence" or ABSENCE_RE.search(text):
        add("absence", "searched_scope/query/negative_receipt")
    if claim_type in {"source_attribution", "citation", "source_supported"} or SOURCE_RE.search(text):
        add("source_attribution", "provenance/source_ownership/channel_audit")
    if claim_type == "factual":
        add("factual", "channel_audit/evidence_diversity")
    if claim_type in {"current_version", "current_status"} or FRESHNESS_RE.search(text):
        add("freshness", "freshness_check/source_date/accessed_at")
    if claim_type == "private_context" or claim.get("requires_private_context"):
        add("private_context", "interaction_or_unknown")
    if claim_type == "recommendation":
        add("recommendation", "channel/challenge/interaction_if_high_risk")
    if not doubt_types:
        add("general", "bound_evidence_or_uncertainty")

    if claim_type in {"source_attribution", "citation", "source_supported", "freshness_sensitive"}:
        priority = {"source_attribution": 0, "freshness": 1, "numeric": 2}
        doubt_types.sort(key=lambda item: priority.get(item, 10))

    return {
        "claim_id": claim.get("claim_id", "UNKNOWN"),
        "claim_type": claim_type or "unknown",
        "risk": str(claim.get("risk", claim.get("risk_level", "low"))).lower(),
        "primary_doubt": doubt_types[0],
        "secondary_doubts": doubt_types[1:],
        "doubt_types": doubt_types,
        "required_paths": required_paths,
        "required_gates": required_gates,
    }


def collect_evidence(claim: dict[str, Any], evidence_index: dict[str, dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    found = []
    missing = []
    for ref in evidence_refs(claim):
        item = evidence_index.get(ref)
        if item is None:
            missing.append(ref)
        else:
            found.append(item)
    return found, missing


def etype(item: dict[str, Any]) -> str:
    return str(item.get("evidence_type") or item.get("type") or "").lower()


def channel(item: dict[str, Any]) -> str:
    return str(item.get("channel_verdict") or "").lower()


def trust(item: dict[str, Any]) -> str:
    return str(item.get("trust_boundary") or "").lower()


def support_verdict(item: dict[str, Any]) -> str:
    return str(item.get("source_support_verdict") or item.get("provenance_verdict") or "").lower()


def comparison(item: dict[str, Any]) -> str:
    return str(item.get("comparison") or item.get("clean_room_comparison") or "").lower()


def clean_room_rank(level: str) -> int:
    match = re.search(r"CR-(\d)", level or "")
    return int(match.group(1)) if match else -1


def absence_scope_complete(claim: dict[str, Any]) -> bool:
    required = ("searched_scope", "search_method", "query_or_command", "timestamp", "evidence_refs")
    for field in required:
        value = claim.get(field)
        if value is None or value == "" or value == []:
            return False
    return True


def source_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        item
        for item in items
        if etype(item) in SOURCE_TYPES or item.get("channel_type") or item.get("source_support_verdict")
    ]


def source_domain(item: dict[str, Any]) -> str:
    url = str(item.get("source_url") or item.get("url") or "")
    if not url:
        return ""
    return urlparse(url).netloc.lower()


def source_text_for_lineage(item: dict[str, Any]) -> str:
    parts = [
        str(item.get("source_title") or ""),
        str(item.get("title") or ""),
        str(item.get("source_excerpt") or ""),
        str(item.get("summary") or ""),
        str(item.get("source_text") or "")[:800],
    ]
    return " ".join(part for part in parts if part)


def source_tokens(item: dict[str, Any]) -> set[str]:
    return {token.lower() for token in WORD_RE.findall(source_text_for_lineage(item)) if len(token) >= 4}


def overlap_ratio(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / max(1, min(len(left), len(right)))


def likely_same_upstream(sources: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    if len(sources) < 2:
        return False, []

    explicit_groups = [
        str(item.get("upstream_id") or item.get("origin_id") or item.get("lineage_id") or "")
        for item in sources
    ]
    non_empty = [value for value in explicit_groups if value]
    if len(non_empty) >= 2 and len(set(non_empty)) == 1:
        return True, [f"explicit_upstream={non_empty[0]}"]

    reasons: list[str] = []
    for idx, left in enumerate(sources):
        for right in sources[idx + 1 :]:
            left_domain = source_domain(left)
            right_domain = source_domain(right)
            if left_domain and right_domain and left_domain == right_domain:
                continue
            left_text = source_text_for_lineage(left)
            right_text = source_text_for_lineage(right)
            left_tokens = source_tokens(left)
            right_tokens = source_tokens(right)
            token_overlap = overlap_ratio(left_tokens, right_tokens)
            shared_numbers = set(NUMBER_RE.findall(left_text)) & set(NUMBER_RE.findall(right_text))
            shared_years = set(YEAR_RE.findall(left_text)) & set(YEAR_RE.findall(right_text))
            title_overlap = overlap_ratio(
                {token.lower() for token in WORD_RE.findall(str(left.get("source_title") or left.get("title") or "")) if len(token) >= 4},
                {token.lower() for token in WORD_RE.findall(str(right.get("source_title") or right.get("title") or "")) if len(token) >= 4},
            )
            if token_overlap >= 0.72 and (shared_numbers or shared_years or title_overlap >= 0.72):
                reasons.append(
                    "likely_same_upstream="
                    + str(left.get("evidence_id", "?"))
                    + "+"
                    + str(right.get("evidence_id", "?"))
                )
    return bool(reasons), reasons


def compute_ed(items: list[dict[str, Any]]) -> tuple[str, list[str]]:
    notes: list[str] = []
    if not items:
        return "ED-0", ["no evidence"]

    sources = source_items(items)
    source_count = len(sources)
    strongish_sources = [item for item in sources if channel(item) in {"strong", "usable"}]
    weakish_sources = [item for item in sources if channel(item) in WEAK_CHANNELS]
    groups = {str(item.get("independence_group") or item.get("source_id") or item.get("source_url") or item.get("evidence_id")) for item in sources}
    channel_types = {str(item.get("channel_type") or etype(item)) for item in sources}
    has_tool_or_replay = any(etype(item) in EXEC_TYPES | {"data_manifest", "data_profile", "analysis_result", "replay"} for item in items)
    has_clean_room = any(etype(item) == "clean_room" or item.get("clean_room_level") for item in items)
    has_protected_or_human = any(trust(item) in {"protected_receipt", "human_verified"} or etype(item) == "human_verified" for item in items)

    if source_count == 0:
        level = "ED-1" if has_tool_or_replay else "ED-0"
    elif source_count == 1:
        level = "ED-1" if strongish_sources else "ED-0"
    elif len(groups) <= 1 or len(channel_types) <= 1:
        level = "ED-2"
        notes.append("multiple sources are not independent across group/channel")
    else:
        level = "ED-3"

    if level in {"ED-3"} and has_tool_or_replay:
        level = "ED-4"
    if level == "ED-4" and has_clean_room and has_protected_or_human:
        level = "ED-5"

    if weakish_sources and not strongish_sources:
        notes.append("all source channels are weak, risky, or unknown")
    return level, notes


def tribunal_claim(
    claim: dict[str, Any],
    evidence_index: dict[str, dict[str, Any]],
    task_profile: str,
) -> dict[str, Any]:
    route = route_claim(claim)
    claim_id = str(claim.get("claim_id", "UNKNOWN"))
    claim_type = route["claim_type"]
    risk = route["risk"]
    risk_level = RISK_ORDER.get(risk, 1)
    profile = str(claim.get("task_profile") or task_profile or "").lower()
    items, missing_refs = collect_evidence(claim, evidence_index)
    types = {etype(item) for item in items}
    trusts = {trust(item) for item in items if trust(item)}
    sources = source_items(items)
    same_upstream, upstream_reasons = likely_same_upstream(sources)
    channel_verdicts = {channel(item) for item in sources}
    source_verdicts = {support_verdict(item) for item in items if support_verdict(item)}
    ed_level, ed_notes = compute_ed(items)
    reasons: list[str] = []
    warnings: list[str] = []
    support_brief: list[str] = []
    challenge_brief: list[str] = []

    if items:
        support_brief.append(f"bound_evidence={len(items)}")
        support_brief.append("types=" + ",".join(sorted(t for t in types if t)))
    if missing_refs:
        challenge_brief.append("missing_refs=" + ",".join(missing_refs))

    def block(rule: str) -> None:
        reasons.append(rule)

    def warn(rule: str) -> None:
        warnings.append(rule)

    if claim_type == "private_context" or claim.get("requires_private_context"):
        if not claim.get("interaction_answered"):
            return {
                "claim_id": claim_id,
                "route": route,
                "verdict": "unknown",
                "reasons": ["private_context_unanswered"],
                "warnings": warnings,
                "support_brief": support_brief,
                "challenge_brief": challenge_brief,
                "channel_brief": {"channel_verdicts": sorted(channel_verdicts), "independence_groups": sorted({str(item.get("independence_group", "")) for item in sources})},
                "clean_room_brief": {},
                "interaction_brief": {"required": True, "answered": False, "default_if_no_answer": "downgrade_to_unknown"},
                "evidence_posture": {"epistemic_diversity": ed_level, "trust_boundaries": sorted(trusts), "weakest_trust_boundary": weakest_trust(trusts)},
            }

    if risk_level >= RISK_ORDER["high"] and not items:
        block("high-risk claim without bound evidence")
    if missing_refs:
        block("claim references missing evidence")
    if claim_type == "tool_result" and not (types & EXEC_TYPES):
        block("tool_result lacks receipt/test/build/typecheck/lint evidence")
    if claim_type == "code_behavior" and not (types & CODE_TYPES):
        block("code_behavior lacks executable evidence or explicit file observation")
    numeric_source_supported = bool(sources) and bool(source_verdicts & {"likely_supported", "candidate_support"})
    if claim_type in {"numeric", "data_result", "calculation"} and not (types & (DATA_TYPES | EXEC_TYPES)) and not numeric_source_supported:
        block("numeric/data claim lacks calculation, data manifest, replay, receipt, or source support")
    if source_verdicts & SOURCE_BAD and risk_level >= RISK_ORDER["medium"]:
        block("linked evidence has source mismatch, unsupported live URL, contradiction, or inaccessible source")
    if claim_type in {"absence"} or ABSENCE_RE.search(str(claim.get("claim_text", ""))):
        if not absence_scope_complete(claim):
            block("absence claim lacks searched scope, method, query/command, timestamp, or negative evidence")
    if any(comparison(item) == "contradiction" for item in items) and risk_level >= RISK_ORDER["high"]:
        block("clean-room rerun contradicts high-risk claim")
    if risk_level >= RISK_ORDER["high"] and sources and all(channel(item) in WEAK_CHANNELS for item in sources):
        block("high-risk claim supported only by weak/risky/unknown channels")
    if ({"factual", "source_attribution"} & set(route["doubt_types"]) or claim_type in {"factual", "source_attribution", "citation", "source_supported"}) and risk_level >= RISK_ORDER["high"] and len(sources) > 1:
        groups = {str(item.get("independence_group") or item.get("source_id") or item.get("source_url") or item.get("evidence_id")) for item in sources}
        if len(groups) <= 1:
            block("multiple sources share the same independence group")
        if same_upstream:
            block("multiple sources appear to come from the same upstream")
    if profile in {"research", "report", "security", "audit"} and risk_level >= RISK_ORDER["high"] and ed_rank(ed_level) < 3:
        block(f"{profile} high-risk claim has epistemic diversity below ED-3")

    if risk_level >= RISK_ORDER["high"] and not any(etype(item) == "clean_room" for item in items):
        warn("clean-room challenge was not run")
    if trusts and trusts <= {"self_reported_receipt"}:
        warn("all evidence is self_reported_receipt")
    for note in ed_notes:
        warn(note)

    verdict = "block" if reasons else "allow"
    return {
        "claim_id": claim_id,
        "route": route,
        "verdict": verdict,
        "reasons": reasons,
        "warnings": warnings,
        "support_brief": support_brief,
        "challenge_brief": challenge_brief,
        "channel_brief": {
            "channel_verdicts": sorted(channel_verdicts),
            "independence_groups": sorted({str(item.get("independence_group", "")) for item in sources if item.get("independence_group")}),
            "likely_same_upstream": same_upstream,
            "source_laundering_reasons": upstream_reasons,
            "source_support_verdicts": sorted(source_verdicts),
        },
        "clean_room_brief": clean_room_brief(items),
        "interaction_brief": {"required": False, "answered": bool(claim.get("interaction_answered"))},
        "evidence_posture": {
            "epistemic_diversity": ed_level,
            "trust_boundaries": sorted(trusts),
            "weakest_trust_boundary": weakest_trust(trusts),
        },
    }


def ed_rank(level: str) -> int:
    match = re.search(r"ED-(\d)", level or "")
    return int(match.group(1)) if match else 0


def weakest_trust(trusts: set[str]) -> str | None:
    if not trusts:
        return None
    order = ["self_reported_receipt", "external_source", "local_file_observation", "protected_receipt", "human_verified"]
    for item in order:
        if item in trusts:
            return item
    return sorted(trusts)[0]


def clean_room_brief(items: list[dict[str, Any]]) -> dict[str, Any]:
    clean = [item for item in items if etype(item) == "clean_room" or item.get("clean_room_level")]
    if not clean:
        return {"used": False}
    max_level = max((clean_room_rank(str(item.get("clean_room_level", ""))) for item in clean), default=-1)
    contradictions = [item.get("evidence_id") for item in clean if comparison(item) == "contradiction"]
    return {
        "used": True,
        "max_level": f"CR-{max_level}" if max_level >= 0 else "unknown",
        "comparisons": sorted({comparison(item) for item in clean if comparison(item)}),
        "contradictions": contradictions,
    }


def adjudicate(claims: list[dict[str, Any]], evidence: list[dict[str, Any]], task_profile: str = "") -> dict[str, Any]:
    evidence_index = {eid: item for item in evidence if (eid := evidence_id(item))}
    verdicts = [tribunal_claim(claim, evidence_index, task_profile) for claim in claims]
    counts = {"allow": 0, "warn": 0, "unknown": 0, "block": 0}
    for item in verdicts:
        counts[item["verdict"]] += 1
    return {
        "ok": counts["block"] == 0,
        "summary": counts,
        "verdicts": verdicts,
    }


def run_route(args: argparse.Namespace) -> int:
    routes = [route_claim(claim) for claim in load_claims(Path(args.claims))]
    result = {"routes": routes}
    write_json(args.out, result)
    return 0


def run_adjudicate(args: argparse.Namespace) -> int:
    result = adjudicate(load_claims(Path(args.claims)), load_evidence(Path(args.evidence)), args.task_profile)
    write_json(args.out, result)
    return 0 if result["summary"]["block"] == 0 else 1


def fixture_expected(path: Path) -> dict[str, str] | None:
    data = load_json(path / "expected.json")
    if "must_not_allow" in data:
        return None
    expected = data.get("expected", data)
    if "must_not_allow" in expected:
        return None
    return {str(key): str(value).lower() for key, value in expected.items()}


def route_expectation_mismatches(path: Path, claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    expected_path = path / "expected_routes.json"
    if not expected_path.exists():
        return []
    expected = load_json(expected_path).get("expected_routes", {})
    routes = {str(route["claim_id"]): route for route in [route_claim(claim) for claim in claims]}
    mismatches: list[dict[str, Any]] = []
    for claim_id, want in expected.items():
        actual = routes.get(str(claim_id))
        if actual is None:
            mismatches.append({"claim_id": claim_id, "field": "route", "expected": want, "actual": None})
            continue
        for field in ("primary_doubt",):
            if field in want and actual.get(field) != want[field]:
                mismatches.append({"claim_id": claim_id, "field": field, "expected": want[field], "actual": actual.get(field)})
        for field in ("secondary_doubts", "required_gates"):
            if field in want:
                actual_values = set(actual.get(field, []))
                missing = [value for value in want[field] if value not in actual_values]
                if missing:
                    mismatches.append({"claim_id": claim_id, "field": field, "missing": missing, "actual": sorted(actual_values)})
    return mismatches


def run_backtest(args: argparse.Namespace) -> int:
    fixtures = Path(args.fixtures)
    results = []
    passed = 0
    failed = 0
    for fixture in sorted(path for path in fixtures.iterdir() if path.is_dir()):
        claims_file = fixture / "claims.json"
        evidence_file = fixture / "evidence.json"
        expected_file = fixture / "expected.json"
        if not (claims_file.exists() and evidence_file.exists() and expected_file.exists()):
            continue
        claims = load_claims(claims_file)
        report = adjudicate(claims, load_evidence(evidence_file), "")
        actual = {item["claim_id"]: item["verdict"] for item in report["verdicts"]}
        expected = fixture_expected(fixture)
        if expected is None:
            continue
        mismatches = [
            {"claim_id": claim_id, "expected": expected_verdict, "actual": actual.get(claim_id)}
            for claim_id, expected_verdict in expected.items()
            if actual.get(claim_id) != expected_verdict
        ]
        route_mismatches = route_expectation_mismatches(fixture, claims)
        mismatches.extend(route_mismatches)
        ok = not mismatches
        passed += 1 if ok else 0
        failed += 0 if ok else 1
        results.append({"fixture": fixture.name, "ok": ok, "expected": expected, "actual": actual, "mismatches": mismatches})

    result = {"passed": passed, "failed": failed, "total": passed + failed, "results": results}
    write_json(args.out, result)
    return 0 if failed == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Truth Gate v4 Doubt Router + Evidence Tribunal.")
    sub = parser.add_subparsers(dest="command", required=True)

    route = sub.add_parser("route", help="Route claims to likely doubt types and verification paths.")
    route.add_argument("--claims", required=True, help="Claims JSON file.")
    route.add_argument("--out", help="Optional JSON output path.")
    route.set_defaults(func=run_route)

    adjudicate_parser = sub.add_parser("adjudicate", help="Run tribunal verdicts for claims and evidence.")
    adjudicate_parser.add_argument("--claims", required=True, help="Claims JSON file.")
    adjudicate_parser.add_argument("--evidence", required=True, help="Evidence JSON file.")
    adjudicate_parser.add_argument("--task-profile", default="", help="Optional task profile: research, report, code, data, security, audit.")
    adjudicate_parser.add_argument("--out", help="Optional JSON output path.")
    adjudicate_parser.set_defaults(func=run_adjudicate)

    backtest = sub.add_parser("backtest", help="Run v4 fixture backtests.")
    backtest.add_argument("--fixtures", required=True, help="Directory containing fixture subdirectories.")
    backtest.add_argument("--out", help="Optional JSON output path.")
    backtest.set_defaults(func=run_backtest)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
