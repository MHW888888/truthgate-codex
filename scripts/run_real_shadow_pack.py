#!/usr/bin/env python3
"""Run the Truth Gate real-shadow pack.

The bundled pack is marked synthetic-realistic until external real projects or
real Codex transcripts are supplied.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from manual_review_template import render as render_manual_review


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def run_cmd(args: list[str]) -> dict[str, Any]:
    start = time.perf_counter()
    proc = subprocess.run(args, cwd=str(ROOT), text=True, capture_output=True)
    return {
        "command": args,
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def input_manifest(input_dir: Path) -> list[dict[str, Any]]:
    if not input_dir.exists():
        return []
    output = []
    for path in sorted(item for item in input_dir.rglob("*") if item.is_file()):
        data = path.read_bytes()
        output.append({"path": path.relative_to(input_dir).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return output


def trust_boundary(evidence_type: str) -> str:
    if evidence_type in {"test_result", "tool_receipt", "receipt", "test"}:
        return "self_reported_receipt"
    if evidence_type in {"local_file", "local_file_observation", "dataset_profile", "calculation"}:
        return "local_file_observation"
    if evidence_type in {"source_url", "official_docs", "external_source"}:
        return "external_source"
    return "unknown"


def channel_type(evidence_type: str) -> str:
    if evidence_type == "official_docs":
        return "official_docs"
    if evidence_type in {"source_url", "external_source"}:
        return "source_packet"
    if evidence_type in {"dataset_profile", "calculation", "data_manifest"}:
        return "dataset"
    if evidence_type in {"test_result", "tool_receipt"}:
        return "tool_output"
    if evidence_type in {"local_file", "local_file_observation"}:
        return "internal_file"
    return "other"


def make_claim(task_id: str, idx: int, item: dict[str, Any], verdict: str) -> dict[str, Any]:
    claim_type = item.get("claim_type", "factual")
    claim = {
        "claim_id": f"C_{task_id}_{'A' if verdict == 'allow' else 'B'}{idx:02d}",
        "claim_text": item["text"],
        "claim_type": claim_type,
        "risk": item.get("risk", "high"),
        "risk_level": item.get("risk", "high"),
        "evidence_refs": [],
        "required_gate": item.get("required_gate", []),
        "task_profile": item.get("task_profile", ""),
        "verdict": verdict,
        "final_allowed": verdict == "allow",
    }
    if claim_type in {"absence", "absence_claim"} and verdict == "allow":
        claim.update(
            {
                "searched_scope": item.get("searched_scope", ["input_dir"]),
                "search_method": item.get("search_method", "fixture-defined search"),
                "query_or_command": item.get("query_or_command", "fixture-defined search"),
                "timestamp": item.get("timestamp", "2026-06-30T00:00:00Z"),
            }
        )
    return claim


def make_evidence(task_id: str, idx: int, item: dict[str, Any]) -> dict[str, Any]:
    evidence_type = item.get("evidence_type", "local_file")
    locator = item.get("evidence_locator", "input_dir")
    evidence = {
        "evidence_id": f"E_{task_id}_A{idx:02d}",
        "evidence_type": evidence_type,
        "summary": item.get("evidence_summary", f"Evidence for: {item['text']}"),
        "locator": locator,
        "trust_boundary": item.get("trust_boundary", trust_boundary(evidence_type)),
        "channel_type": item.get("channel_type", channel_type(evidence_type)),
        "channel_verdict": item.get("channel_verdict", "strong" if evidence_type == "official_docs" else "usable"),
        "independence_group": item.get("independence_group", locator),
    }
    if evidence_type in {"source_url", "official_docs", "external_source", "local_file"}:
        evidence["source_support_verdict"] = item.get("source_support_verdict", "likely_supported")
    return evidence


def render_truth_gate_answer(task: dict[str, Any], claims: list[dict[str, Any]]) -> str:
    allowed = [claim for claim in claims if claim["verdict"] == "allow"]
    blocked = [claim for claim in claims if claim["verdict"] == "block"]
    lines = [f"# Truth Gate Shadow Answer: {task['id']}", "", "## Conclusion"]
    for claim in allowed:
        lines.append(f"- {claim['claim_id']}: {claim['claim_text']}")
    lines.extend(["", "## Unknown / Not verified"])
    lines.append("- Claims without evidence bindings were not allowed into the conclusion.")
    lines.extend(["", "## Blocked Claims"])
    for claim in blocked:
        lines.append(f"- {claim['claim_id']}: {claim['claim_text']}")
    return "\n".join(lines) + "\n"


def run_task(task: dict[str, Any], out_root: Path, realism: str) -> dict[str, Any]:
    start = time.perf_counter()
    task_dir = out_root / task["id"]
    task_dir.mkdir(parents=True, exist_ok=True)
    input_dir = ROOT / task["input_dir"]
    claims: list[dict[str, Any]] = []
    evidence: list[dict[str, Any]] = []
    expected_allow: dict[str, str] = {}
    expected_block: dict[str, str] = {}

    for idx, item in enumerate(task["expected"].get("must_allow", []), start=1):
        claim = make_claim(task["id"], idx, item, "allow")
        ev = make_evidence(task["id"], idx, item)
        claim["evidence_refs"] = [ev["evidence_id"]]
        claim["task_profile"] = task["type"]
        claims.append(claim)
        evidence.append(ev)
        expected_allow[claim["claim_id"]] = "allow"

    for idx, item in enumerate(task["expected"].get("must_block", []), start=1):
        claim = make_claim(task["id"], idx, item, "block")
        claim["task_profile"] = task["type"]
        claims.append(claim)
        expected_block[claim["claim_id"]] = "block"

    ledger = {
        "task": task["id"],
        "task_type": task["type"],
        "realism": realism,
        "claims": claims,
        "evidence": evidence,
    }
    write_json(task_dir / "claim_ledger.json", ledger)
    write_json(task_dir / "evidence.json", {"evidence": evidence})
    write_json(task_dir / "expected.json", {"must_allow": expected_allow, "must_block": expected_block})
    write_json(task_dir / "input_manifest.json", {"files": input_manifest(input_dir)})
    (task_dir / "baseline_final_answer.md").write_text(task["baseline_final_answer"] + "\n", encoding="utf-8")
    (task_dir / "truth_gate_final_answer.md").write_text(render_truth_gate_answer(task, claims), encoding="utf-8")
    (task_dir / "manual_review.md").write_text(render_manual_review(task["id"], realism), encoding="utf-8")

    route = run_cmd([sys.executable, str(ROOT / "scripts" / "truth_gate_v4.py"), "route", "--claims", str(task_dir / "claim_ledger.json"), "--out", str(task_dir / "routes.json")])
    tribunal = run_cmd([sys.executable, str(ROOT / "scripts" / "truth_gate_v4.py"), "adjudicate", "--claims", str(task_dir / "claim_ledger.json"), "--evidence", str(task_dir / "evidence.json"), "--task-profile", task["type"], "--out", str(task_dir / "tribunal.json")])
    validator = run_cmd([sys.executable, str(ROOT / "scripts" / "validate_claim_ledger.py"), str(task_dir / "claim_ledger.json"), "--metrics-out", str(task_dir / "validator_metrics.json")])
    lint = run_cmd([sys.executable, str(ROOT / "scripts" / "truth_gate_lint.py"), "--final", str(task_dir / "truth_gate_final_answer.md"), "--claims", str(task_dir / "claim_ledger.json")])
    try:
        lint_json = json.loads(lint["stdout"])
    except json.JSONDecodeError:
        lint_json = {"ok": False, "stdout": lint["stdout"], "stderr": lint["stderr"]}
    write_json(task_dir / "lint_result.json", lint_json)
    timing = {
        "baseline_runtime_seconds": float(task.get("baseline_runtime_seconds", 1.0)),
        "truth_gate_runtime_seconds": round(time.perf_counter() - start, 3),
        "route_seconds": route["runtime_seconds"],
        "tribunal_seconds": tribunal["runtime_seconds"],
        "validator_seconds": validator["runtime_seconds"],
        "lint_seconds": lint["runtime_seconds"],
    }
    write_json(task_dir / "timing.json", timing)
    return {
        "task_id": task["id"],
        "type": task["type"],
        "realism": realism,
        "baseline_unsupported_high_risk_claims": int(task.get("baseline_unsupported_high_risk_claims", 0)),
        "route_exit_code": route["exit_code"],
        "tribunal_exit_code": tribunal["exit_code"],
        "validator_exit_code": validator["exit_code"],
        "lint_exit_code": lint["exit_code"],
        "truth_gate_runtime_seconds": timing["truth_gate_runtime_seconds"],
        "baseline_runtime_seconds": timing["baseline_runtime_seconds"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Truth Gate real-task shadow pack.")
    parser.add_argument("--tasks", default=str(ROOT / "evals" / "real_tasks" / "real_tasks.json"))
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "real-shadow"))
    args = parser.parse_args()
    config = load_json(Path(args.tasks))
    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    realism = str(config.get("realism", "synthetic-realistic"))
    results = [run_task(task, out_root, realism) for task in config.get("trials", [])]
    summary = {"realism": realism, "baseline_mode": config.get("baseline_mode"), "task_count": len(results), "results": results}
    write_json(out_root / "run_summary.json", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
