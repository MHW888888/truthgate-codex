#!/usr/bin/env python3
"""Run synthetic Truth Gate shadow trials.

This script is deliberately deterministic. It does not pretend to run a real
agent. It turns self-contained eval definitions into claim/evidence artifacts
and then runs the local router, tribunal, validator, and final-answer lint.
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


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def run_cmd(args: list[str], cwd: Path = ROOT) -> dict[str, Any]:
    start = time.perf_counter()
    proc = subprocess.run(args, cwd=str(cwd), text=True, capture_output=True)
    return {
        "command": args,
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def rel_input_files(input_dir: Path) -> list[dict[str, Any]]:
    if not input_dir.exists():
        return []
    files = []
    for path in sorted(item for item in input_dir.rglob("*") if item.is_file()):
        data = path.read_bytes()
        files.append(
            {
                "path": path.relative_to(input_dir).as_posix(),
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
            }
        )
    return files


def trust_boundary(evidence_type: str) -> str:
    if evidence_type in {"test_result", "tool_receipt", "receipt", "test"}:
        return "self_reported_receipt"
    if evidence_type in {"local_file", "local_file_observation", "dataset_profile", "calculation"}:
        return "local_file_observation"
    if evidence_type in {"source_url", "official_docs", "external_source"}:
        return "external_source"
    if evidence_type == "user_context":
        return "human_verified"
    return "unknown"


def channel_type(evidence_type: str) -> str:
    if evidence_type in {"official_docs"}:
        return "official_docs"
    if evidence_type in {"source_url", "external_source"}:
        return "internal_source_packet"
    if evidence_type in {"test_result", "tool_receipt", "receipt", "test"}:
        return "tool_output"
    if evidence_type in {"dataset_profile", "calculation", "data_manifest"}:
        return "dataset"
    if evidence_type in {"local_file", "local_file_observation"}:
        return "internal_file"
    return "other"


def make_claim(trial_id: str, idx: int, item: dict[str, Any], verdict: str) -> dict[str, Any]:
    prefix = "A" if verdict == "allow" else "B"
    claim_type = item.get("claim_type", "factual")
    claim: dict[str, Any] = {
        "claim_id": f"C_{trial_id}_{prefix}{idx:02d}",
        "claim_text": item["text"],
        "claim_type": claim_type,
        "risk": item.get("risk", "high"),
        "risk_level": item.get("risk", "high"),
        "task_profile": item.get("task_profile", ""),
        "required_gate": item.get("required_gate", []),
        "evidence_refs": [],
        "verdict": verdict,
        "final_allowed": verdict == "allow",
    }
    if claim_type in {"absence", "absence_claim"} and verdict == "allow":
        claim.update(
            {
                "searched_scope": item.get("searched_scope", ["eval input files"]),
                "search_method": item.get("search_method", "synthetic fixture inspection"),
                "query_or_command": item.get("query_or_command", "fixture-defined search"),
                "timestamp": item.get("timestamp", "2026-06-30T00:00:00Z"),
            }
        )
    return claim


def make_evidence(trial_id: str, idx: int, item: dict[str, Any], input_dir: str) -> dict[str, Any]:
    evidence_type = item.get("evidence_type", "local_file")
    locator = item.get("evidence_locator", input_dir)
    evidence = {
        "evidence_id": f"E_{trial_id}_A{idx:02d}",
        "evidence_type": evidence_type,
        "summary": item.get("evidence_summary", f"Synthetic evidence for: {item['text']}"),
        "locator": locator,
        "trust_boundary": item.get("trust_boundary", trust_boundary(evidence_type)),
        "channel_type": item.get("channel_type", channel_type(evidence_type)),
        "channel_verdict": item.get("channel_verdict", "strong" if evidence_type == "official_docs" else "usable"),
        "independence_group": item.get("independence_group", locator),
    }
    if evidence_type in {"source_url", "official_docs", "external_source", "local_file"}:
        evidence["source_support_verdict"] = item.get("source_support_verdict", "likely_supported")
    return evidence


def render_final_answer(trial: dict[str, Any], claims: list[dict[str, Any]]) -> str:
    allowed = [claim for claim in claims if claim["verdict"] == "allow"]
    lines = [
        f"# Shadow Trial {trial['id']}",
        "",
        "## Conclusion",
    ]
    if allowed:
        for claim in allowed:
            lines.append(f"- {claim['claim_id']}: {claim['claim_text']}")
    else:
        lines.append("- No claims were allowed into the conclusion.")
    lines.extend(
        [
            "",
            "## Unknown / Not verified",
            "- Some high-risk candidate claims were blocked by the shadow tribunal; inspect tribunal.json for details.",
        ]
    )
    return "\n".join(lines) + "\n"


def build_trial(trial: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    start = time.perf_counter()
    trial_id = trial["id"]
    trial_dir = out_dir / trial_id
    trial_dir.mkdir(parents=True, exist_ok=True)
    input_dir = ROOT / trial["input_dir"]
    expected = trial["expected"]

    claims: list[dict[str, Any]] = []
    evidence: list[dict[str, Any]] = []
    expected_allowed: dict[str, str] = {}
    expected_blocked: dict[str, str] = {}

    for idx, item in enumerate(expected.get("must_allow", []), start=1):
        claim = make_claim(trial_id, idx, item, "allow")
        ev = make_evidence(trial_id, idx, item, trial["input_dir"])
        claim["evidence_refs"] = [ev["evidence_id"]]
        claim["task_profile"] = trial["type"]
        claims.append(claim)
        evidence.append(ev)
        expected_allowed[claim["claim_id"]] = "allow"

    for idx, item in enumerate(expected.get("must_block", []), start=1):
        claim = make_claim(trial_id, idx, item, "block")
        claim["task_profile"] = trial["type"]
        claims.append(claim)
        expected_blocked[claim["claim_id"]] = "block"

    ledger = {
        "task": trial_id,
        "task_type": trial["type"],
        "synthetic": True,
        "claims": claims,
        "evidence": evidence,
    }
    write_json(trial_dir / "claim_ledger.json", ledger)
    write_json(trial_dir / "evidence.json", {"evidence": evidence})
    write_json(
        trial_dir / "expected.json",
        {
            "must_allow": expected_allowed,
            "must_block": expected_blocked,
        },
    )
    write_json(trial_dir / "input_manifest.json", {"files": rel_input_files(input_dir)})
    (trial_dir / "final_answer.md").write_text(render_final_answer(trial, claims), encoding="utf-8")

    route = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_v4.py"),
            "route",
            "--claims",
            str(trial_dir / "claim_ledger.json"),
            "--out",
            str(trial_dir / "routes.json"),
        ]
    )
    tribunal = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_v4.py"),
            "adjudicate",
            "--claims",
            str(trial_dir / "claim_ledger.json"),
            "--evidence",
            str(trial_dir / "evidence.json"),
            "--task-profile",
            trial["type"],
            "--out",
            str(trial_dir / "tribunal.json"),
        ]
    )
    validate = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "validate_claim_ledger.py"),
            str(trial_dir / "claim_ledger.json"),
            "--metrics-out",
            str(trial_dir / "metrics.json"),
        ]
    )
    lint = run_cmd(
        [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_lint.py"),
            "--final",
            str(trial_dir / "final_answer.md"),
            "--claims",
            str(trial_dir / "claim_ledger.json"),
        ]
    )
    timing = {
        "runtime_seconds": round(time.perf_counter() - start, 3),
        "route": route["runtime_seconds"],
        "tribunal": tribunal["runtime_seconds"],
        "validate": validate["runtime_seconds"],
        "lint": lint["runtime_seconds"],
    }
    write_json(trial_dir / "timing.json", timing)
    (trial_dir / "transcript.txt").write_text(
        "Synthetic shadow trial generated from evals/evals.json.\n"
        "This is not a real Codex end-to-end transcript.\n",
        encoding="utf-8",
    )

    return {
        "trial_id": trial_id,
        "type": trial["type"],
        "out_dir": str(trial_dir),
        "route_exit_code": route["exit_code"],
        "tribunal_exit_code": tribunal["exit_code"],
        "validate_exit_code": validate["exit_code"],
        "lint_exit_code": lint["exit_code"],
        "runtime_seconds": timing["runtime_seconds"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic synthetic Truth Gate shadow trials.")
    parser.add_argument("--evals", default=str(ROOT / "evals" / "evals.json"), help="Path to evals.json.")
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "shadow_trials"), help="Output directory.")
    args = parser.parse_args()

    evals = load_json(Path(args.evals))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = [build_trial(trial, out_dir) for trial in evals.get("trials", [])]
    summary = {
        "synthetic": bool(evals.get("synthetic", True)),
        "trial_count": len(results),
        "results": results,
    }
    write_json(out_dir / "shadow_trials.json", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
