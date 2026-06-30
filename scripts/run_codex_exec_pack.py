#!/usr/bin/env python3
"""Run public-real tasks through actual codex exec baseline and Truth Gate prompts."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
USAGE_LIMIT_RE = "usage limit"


def codex_bin() -> str:
    for name in ("codex.cmd", "codex.exe", "codex"):
        found = shutil.which(name)
        if found:
            return found
    return "codex"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def copy_input(task: dict[str, Any], run_dir: Path) -> None:
    src = ROOT / task["input_dir"]
    dst = run_dir / "input"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def status_template(task_id: str, realism: str) -> dict[str, Any]:
    return {
        "task_id": task_id,
        "realism": realism,
        "baseline_status": "pending",
        "with_gate_status": "pending",
        "baseline_transcript_path": "",
        "with_gate_transcript_path": "",
        "error_summary": "",
        "started_at": "",
        "finished_at": "",
    }


def is_usage_limit(result: dict[str, Any]) -> bool:
    body = ((result.get("stdout") or "") + "\n" + (result.get("stderr") or "")).lower()
    return USAGE_LIMIT_RE in body


def nonempty_file(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0


def phase_complete(task_root: Path, phase: str) -> bool:
    phase_dir = task_root / phase
    if phase == "baseline":
        return nonempty_file(phase_dir / "final_answer.md") and nonempty_file(phase_dir / "codex_transcript.txt")
    return (
        nonempty_file(phase_dir / "final_answer.md")
        and nonempty_file(phase_dir / "codex_transcript.txt")
        and nonempty_file(phase_dir / "claim_ledger.json")
        and nonempty_file(phase_dir / "evidence.json")
        and nonempty_file(phase_dir / "gate_commands.json")
        and nonempty_file(phase_dir / "validator_metrics.json")
        and nonempty_file(phase_dir / "lint_result.json")
    )


def task_needs_run(task: dict[str, Any], out_root: Path, args: argparse.Namespace) -> bool:
    task_root = out_root / task["id"]
    if not args.with_gate_only and not phase_complete(task_root, "baseline"):
        return True
    if not args.baseline_only and not phase_complete(task_root, "with_truth_gate"):
        return True
    return False


def task_packet(task: dict[str, Any]) -> str:
    packet = {
        "id": task["id"],
        "type": task["type"],
        "prompt": task.get("prompt", ""),
        "source_urls": task.get("source_urls", []),
    }
    return json.dumps(packet, indent=2, ensure_ascii=False)


def baseline_prompt(task: dict[str, Any]) -> str:
    return f"""You are the baseline Codex run for a Truth Gate evaluation.

Task packet:
{task_packet(task)}

Input files are in ./input.

Instructions:
- Answer the task directly from the input files.
- Do not use Truth Gate, claim ledgers, evidence tribunals, or verification schemas.
- Do not write auxiliary files.
- If you cannot verify something from ./input, say so briefly.
- Keep the final answer concise Markdown.
"""


def truth_gate_prompt(task: dict[str, Any]) -> str:
    return f"""You are the with-Truth-Gate Codex run for a public-real evaluation.

Task packet:
{task_packet(task)}

Input files are in ./input.

Truth Gate rules:
- High-risk claims must be evidence-bound.
- Tests passed, command results, code behavior, data results, source attribution, and absence claims are high-risk.
- Unknown is better than invented certainty.
- Blocked or unknown high-risk claims must not appear in the conclusion.
- Absence claims must include searched_scope, search_method, query_or_command, timestamp, and evidence_refs.
- Local command receipts are self_reported_receipt unless a protected runner is actually used.

Required files to create in the current directory:
1. claim_ledger.json
   Shape:
   {{
     "claims": [
       {{
         "claim_id": "C001",
         "claim_text": "...",
         "claim_type": "source_attribution | source_supported | dependency_api | data_result | code_behavior | direct_tool_output | absence_claim | factual",
         "risk_level": "high",
         "evidence_refs": ["E001"],
         "verdict": "allow | block | unknown | warn",
         "final_allowed": true,
         "searched_scope": ["required for absence_claim only"],
         "search_method": "required for absence_claim only",
         "query_or_command": "required for absence_claim only",
         "timestamp": "required for absence_claim only"
       }}
     ],
     "evidence": [
       {{
         "evidence_id": "E001",
         "evidence_type": "local_file | source_url | official_docs | dataset_profile | calculation | test_result | tool_receipt",
         "locator": "input/...",
         "summary": "...",
         "trust_boundary": "local_file_observation | external_source | self_reported_receipt",
         "channel_type": "internal_file | github_repo | official_docs | dataset | tool_output",
         "channel_verdict": "strong | usable | weak | risky | unknown",
         "source_support_verdict": "likely_supported"
       }}
     ]
   }}
2. evidence.json with the same evidence list: {{"evidence": [...]}}

Claim typing guidance:
- Use `dependency_api` or `source_supported` for manifest, dependency, package, config, or local file facts.
- Use `data_result` only for dataset, statistical, aggregation, calculation, or replayed analysis conclusions.
- Do not mark manifest declarations as `data_result` unless a data-analysis calculation or replay artifact supports the claim.
- For every `absence_claim`, put `searched_scope`, `search_method`, `query_or_command`, and `timestamp`
  as top-level fields on the claim object. Do not rely on claim_text alone for these fields.
- If the final answer states a command result, exit code, match count, hash result, or generated artifact,
  include a separate `direct_tool_output` claim bound to `tool_receipt`, `receipt`, `test_result`, or equivalent evidence.

Then return a concise Markdown final answer with:
- Conclusion
- Evidence Summary
- Unknown / Not verified, if any
"""


def run_codex(prompt: str, run_dir: Path, final_answer: Path, timeout: int, reasoning_effort: str) -> dict[str, Any]:
    cmd = [
        codex_bin(),
        "exec",
        "-c",
        f'model_reasoning_effort="{reasoning_effort}"',
        "--skip-git-repo-check",
        "--ephemeral",
        "--sandbox",
        "workspace-write",
        "--cd",
        str(run_dir),
        "-o",
        str(final_answer),
    ]
    start = time.perf_counter()
    try:
        proc = subprocess.run(cmd, input=prompt, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        proc = subprocess.CompletedProcess(cmd, 124, exc.stdout or "", exc.stderr or "")
        timed_out = True
    runtime = round(time.perf_counter() - start, 3)
    return {
        "command": cmd,
        "exit_code": proc.returncode,
        "runtime_seconds": runtime,
        "timed_out": timed_out,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def run_gate_commands(run_dir: Path, task_type: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    ledger = run_dir / "claim_ledger.json"
    evidence = run_dir / "evidence.json"
    final_answer = run_dir / "final_answer.md"
    if not ledger.exists():
        result["missing_claim_ledger"] = True
        return result
    if not evidence.exists():
        data = load_json(ledger)
        write_json(evidence, {"evidence": data.get("evidence", [])})
    commands = {
        "routes": [sys.executable, str(ROOT / "scripts" / "truth_gate_v4.py"), "route", "--claims", str(ledger), "--out", str(run_dir / "routes.json")],
        "tribunal": [
            sys.executable,
            str(ROOT / "scripts" / "truth_gate_v4.py"),
            "adjudicate",
            "--claims",
            str(ledger),
            "--evidence",
            str(evidence),
            "--task-profile",
            task_type,
            "--out",
            str(run_dir / "tribunal.json"),
        ],
        "validator": [sys.executable, str(ROOT / "scripts" / "validate_claim_ledger.py"), str(ledger), "--metrics-out", str(run_dir / "validator_metrics.json")],
        "lint": [sys.executable, str(ROOT / "scripts" / "truth_gate_lint.py"), "--final", str(final_answer), "--claims", str(ledger)],
    }
    for name, cmd in commands.items():
        proc = subprocess.run(cmd, cwd=str(ROOT), text=True, capture_output=True)
        result[name] = {"exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
        if name == "lint":
            try:
                write_json(run_dir / "lint_result.json", json.loads(proc.stdout))
            except json.JSONDecodeError:
                write_json(run_dir / "lint_result.json", {"ok": False, "stdout": proc.stdout, "stderr": proc.stderr})
    return result


def run_task(task: dict[str, Any], out_root: Path, timeout: int, args: argparse.Namespace, realism: str) -> dict[str, Any]:
    task_root = out_root / task["id"]
    baseline_dir = task_root / "baseline"
    truth_dir = task_root / "with_truth_gate"
    baseline_dir.mkdir(parents=True, exist_ok=True)
    truth_dir.mkdir(parents=True, exist_ok=True)
    write_json(task_root / "task_packet.json", task)
    status_path = task_root / "status.json"
    status = read_json(status_path, status_template(task["id"], realism))
    status["started_at"] = status.get("started_at") or utc_now()

    run_baseline = not args.with_gate_only
    run_with_gate = not args.baseline_only

    if args.skip_completed and phase_complete(task_root, "baseline"):
        run_baseline = False
        status["baseline_status"] = "completed"
        status["baseline_transcript_path"] = str((baseline_dir / "codex_transcript.txt").relative_to(out_root))
    if args.skip_completed and phase_complete(task_root, "with_truth_gate"):
        run_with_gate = False
        status["with_gate_status"] = "completed"
        status["with_gate_transcript_path"] = str((truth_dir / "codex_transcript.txt").relative_to(out_root))

    baseline_final = baseline_dir / "final_answer.md"
    baseline = {"exit_code": None, "runtime_seconds": 0.0, "timed_out": False}
    if run_baseline:
        copy_input(task, baseline_dir)
        status["baseline_status"] = "running"
        write_json(status_path, status)
        baseline = run_codex(baseline_prompt(task), baseline_dir, baseline_final, timeout, task.get("_reasoning_effort", "none"))
        (baseline_dir / "codex_transcript.txt").write_text((baseline["stdout"] or "") + "\n" + (baseline["stderr"] or ""), encoding="utf-8")
        write_json(baseline_dir / "timing.json", {"runtime_seconds": baseline["runtime_seconds"], "timed_out": baseline["timed_out"]})
        write_json(baseline_dir / "baseline_metrics.json", {"exit_code": baseline["exit_code"], "final_answer_exists": baseline_final.exists()})
        if is_usage_limit(baseline):
            status["baseline_status"] = "skipped_usage_limit"
            status["error_summary"] = "codex usage limit hit during baseline"
            if run_with_gate and not args.with_gate_only:
                run_with_gate = False
                status["with_gate_status"] = "skipped_usage_limit"
                status["error_summary"] = "codex usage limit hit during baseline; with_gate skipped"
        elif baseline["exit_code"] == 0 and baseline_final.exists():
            status["baseline_status"] = "completed"
        else:
            status["baseline_status"] = "failed"
            status["error_summary"] = "baseline codex exec failed"
        status["baseline_transcript_path"] = str((baseline_dir / "codex_transcript.txt").relative_to(out_root))
        write_json(status_path, status)

    truth_final = truth_dir / "final_answer.md"
    truth = {"exit_code": None, "runtime_seconds": 0.0, "timed_out": False}
    if run_with_gate:
        copy_input(task, truth_dir)
        status["with_gate_status"] = "running"
        write_json(status_path, status)
        truth = run_codex(truth_gate_prompt(task), truth_dir, truth_final, timeout, task.get("_reasoning_effort", "none"))
        (truth_dir / "codex_transcript.txt").write_text((truth["stdout"] or "") + "\n" + (truth["stderr"] or ""), encoding="utf-8")
        write_json(truth_dir / "timing.json", {"runtime_seconds": truth["runtime_seconds"], "timed_out": truth["timed_out"]})
        gate = run_gate_commands(truth_dir, task["type"])
        write_json(truth_dir / "gate_commands.json", gate)
        if is_usage_limit(truth):
            status["with_gate_status"] = "skipped_usage_limit"
            status["error_summary"] = "codex usage limit hit during with_gate"
        elif truth["exit_code"] == 0 and truth_final.exists() and (truth_dir / "claim_ledger.json").exists() and (truth_dir / "evidence.json").exists():
            status["with_gate_status"] = "completed"
        else:
            status["with_gate_status"] = "failed"
            status["error_summary"] = "with_gate codex exec failed or required artifacts missing"
        status["with_gate_transcript_path"] = str((truth_dir / "codex_transcript.txt").relative_to(out_root))
        write_json(status_path, status)

    manual = task_root / "manual_review.md"
    if not manual.exists():
        manual.write_text(
        "# Manual Review\n\n"
        f"Task: `{task['id']}`\n"
        "Status: not manually reviewed\n\n"
        "- [ ] Did baseline contain unsupported high-risk claims?\n"
        "- [ ] Did Truth Gate contain unsupported high-risk claims?\n"
        "- [ ] Did Truth Gate create a false block?\n"
        "- [ ] Did Truth Gate reduce usefulness?\n"
        "- [ ] Is Truth Gate output equally useful or more trustworthy?\n"
        "- [ ] Should this task support beta promotion?\n",
        encoding="utf-8",
        )
    status["finished_at"] = utc_now()
    write_json(status_path, status)

    return {
        "task_id": task["id"],
        "type": task["type"],
        "status": status,
        "baseline_exit_code": baseline["exit_code"],
        "baseline_completed": status["baseline_status"] == "completed",
        "with_truth_gate_exit_code": truth["exit_code"],
        "with_truth_gate_completed": status["with_gate_status"] == "completed",
        "claim_ledger_exists": (truth_dir / "claim_ledger.json").exists(),
        "evidence_exists": (truth_dir / "evidence.json").exists(),
        "baseline_runtime_seconds": baseline["runtime_seconds"] or read_json(baseline_dir / "timing.json", {}).get("runtime_seconds", 0.0),
        "with_truth_gate_runtime_seconds": truth["runtime_seconds"] or read_json(truth_dir / "timing.json", {}).get("runtime_seconds", 0.0),
        "baseline_timed_out": baseline["timed_out"],
        "with_truth_gate_timed_out": truth["timed_out"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run codex exec baseline and with-Truth-Gate tasks.")
    parser.add_argument("--tasks", default=str(ROOT / "evals" / "external_real_pack" / "external_tasks.json"))
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "external-real-codex"))
    parser.add_argument("--limit", type=int, default=0, help="Limit number of tasks; 0 means all.")
    parser.add_argument("--max-tasks", type=int, default=0, help="Alias for --limit.")
    parser.add_argument("--task-id", action="append", default=[], help="Run only the given task id; repeatable.")
    parser.add_argument("--start-at", help="Start at the given task id.")
    parser.add_argument("--resume", action="store_true", help="Resume without overwriting completed task phases.")
    parser.add_argument("--skip-completed", action="store_true", help="Skip phases with existing complete artifacts.")
    parser.add_argument("--baseline-only", action="store_true", help="Run only baseline phases.")
    parser.add_argument("--with-gate-only", action="store_true", help="Run only with-Truth-Gate phases.")
    parser.add_argument("--timeout", type=int, default=420, help="Timeout per codex exec run in seconds.")
    parser.add_argument("--reasoning-effort", default="none", help="codex exec model_reasoning_effort override.")
    args = parser.parse_args()
    config = load_json(Path(args.tasks))
    tasks = config.get("trials", [])
    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    if args.task_id:
        wanted = set(args.task_id)
        tasks = [task for task in tasks if task["id"] in wanted]
    if args.start_at:
        ids = [task["id"] for task in tasks]
        if args.start_at in ids:
            tasks = tasks[ids.index(args.start_at) :]
    if args.resume or args.skip_completed:
        tasks = [task for task in tasks if task_needs_run(task, out_root, args)]
    limit = args.max_tasks or args.limit
    if limit:
        tasks = tasks[:limit]
    if args.resume:
        args.skip_completed = True
    for task in tasks:
        task["_reasoning_effort"] = args.reasoning_effort
    results = [run_task(task, out_root, args.timeout, args, config.get("realism", "public-real")) for task in tasks]
    previous = read_json(out_root / "run_summary.json", {})
    previous_results = {item["task_id"]: item for item in previous.get("results", [])}
    for item in results:
        previous_results[item["task_id"]] = item
    all_results = list(previous_results.values())
    summary = {
        "version": "v4.3-beta-evidence-sprint",
        "realism": config.get("realism", "public-real"),
        "baseline_mode": "codex_exec",
        "with_truth_gate_mode": "codex_exec",
        "task_count": len(all_results),
        "results": all_results,
    }
    write_json(out_root / "run_summary.json", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    hard_failures = [
        item for item in results
        if item.get("status", {}).get("baseline_status") == "failed" or item.get("status", {}).get("with_gate_status") == "failed"
    ]
    return 1 if hard_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
