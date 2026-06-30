#!/usr/bin/env python3
"""Build a public-real external shadow pack for Truth Gate v4.3.

This script downloads small public artifacts, records hashes, computes a few
deterministic observations, and writes a task config compatible with
run_real_shadow_pack.py. It deliberately does not claim beta readiness; it only
creates public-real evidence for the existing shadow runner.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PACK_ROOT = ROOT / "evals" / "external_real_pack"
DEFAULT_OUT = PACK_ROOT / "external_tasks.json"
USER_AGENT = "truth-gate-v4.3-external-real-pack"


REPO_SOURCES = [
    {
        "id": "001-express-package",
        "url": "https://raw.githubusercontent.com/expressjs/express/master/package.json",
        "filename": "package.json",
        "kind": "npm package manifest",
        "claim": "The Express package.json file was fetched from the public GitHub repository and contains package metadata.",
        "baseline": "No package manifest was available to inspect for Express.",
    },
    {
        "id": "002-flask-pyproject",
        "url": "https://raw.githubusercontent.com/pallets/flask/main/pyproject.toml",
        "filename": "pyproject.toml",
        "kind": "Python pyproject manifest",
        "claim": "The Flask pyproject.toml file was fetched from the public GitHub repository and contains project metadata.",
        "baseline": "No Python project metadata was available to inspect for Flask.",
    },
    {
        "id": "003-requests-pyproject",
        "url": "https://raw.githubusercontent.com/psf/requests/main/pyproject.toml",
        "filename": "pyproject.toml",
        "kind": "Python pyproject manifest",
        "claim": "The Requests pyproject.toml file was fetched from the public GitHub repository and contains project metadata.",
        "baseline": "No dependency metadata was available to inspect for Requests.",
    },
]


CSV_SOURCES = [
    {
        "id": "001-titanic",
        "url": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/titanic.csv",
        "filename": "titanic.csv",
        "category_column": "class",
    },
    {
        "id": "002-iris",
        "url": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/iris.csv",
        "filename": "iris.csv",
        "category_column": "species",
    },
    {
        "id": "003-tips",
        "url": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/tips.csv",
        "filename": "tips.csv",
        "category_column": "day",
    },
]


RESEARCH_SOURCES = [
    {
        "id": "001-python-json-docs",
        "url": "https://docs.python.org/3/library/json.html",
        "filename": "python-json.html",
        "topic": "Python json module",
    },
    {
        "id": "002-python-csv-docs",
        "url": "https://docs.python.org/3/library/csv.html",
        "filename": "python-csv.html",
        "topic": "Python csv module",
    },
    {
        "id": "003-python-sqlite-docs",
        "url": "https://docs.python.org/3/library/sqlite3.html",
        "filename": "python-sqlite3.html",
        "topic": "Python sqlite3 module",
    },
]


CODE_SOURCES = [
    {
        "id": "001-requests-init",
        "url": "https://raw.githubusercontent.com/psf/requests/main/src/requests/__init__.py",
        "filename": "__init__.py",
        "package": "Requests",
    },
    {
        "id": "002-flask-init",
        "url": "https://raw.githubusercontent.com/pallets/flask/main/src/flask/__init__.py",
        "filename": "__init__.py",
        "package": "Flask",
    },
    {
        "id": "003-werkzeug-init",
        "url": "https://raw.githubusercontent.com/pallets/werkzeug/main/src/werkzeug/__init__.py",
        "filename": "__init__.py",
        "package": "Werkzeug",
    },
]


ABSENCE_SOURCES = [
    {
        "id": "001-requests-readme",
        "url": "https://raw.githubusercontent.com/psf/requests/main/README.md",
        "filename": "README.md",
    },
    {
        "id": "002-flask-readme",
        "url": "https://raw.githubusercontent.com/pallets/flask/main/README.md",
        "filename": "README.md",
    },
    {
        "id": "003-express-readme",
        "url": "https://raw.githubusercontent.com/expressjs/express/master/Readme.md",
        "filename": "README.md",
    },
]


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str, out: Path) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=45) as response:
        data = response.read()
        status = getattr(response, "status", None)
        final_url = response.geturl()
        content_type = response.headers.get("content-type", "")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return {
        "url": url,
        "final_url": final_url,
        "status": status,
        "content_type": content_type,
        "bytes": len(data),
        "sha256": sha256_bytes(data),
        "saved_as": out.relative_to(ROOT).as_posix(),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def top_category(rows: list[dict[str, str]], column: str) -> tuple[str, int]:
    counts = Counter(row.get(column, "") for row in rows if row.get(column, "") != "")
    if not counts:
        return "", 0
    return counts.most_common(1)[0]


def csv_profile(path: Path, category_column: str) -> dict[str, Any]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        columns = reader.fieldnames or []
    null_counts = {col: sum(1 for row in rows if row.get(col, "") == "") for col in columns}
    top_value, top_count = top_category(rows, category_column)
    profile = {
        "file": path.name,
        "row_count": len(rows),
        "columns": columns,
        "null_counts": null_counts,
        "category_column": category_column,
        "top_category": top_value,
        "top_category_count": top_count,
        "sha256": sha256_bytes(path.read_bytes()),
    }
    write_json(path.with_suffix(path.suffix + ".profile.json"), profile)
    return profile


def html_title(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    if not match:
        return path.name
    return re.sub(r"\s+", " ", html.unescape(match.group(1))).strip()


def py_compile_receipt(path: Path) -> dict[str, Any]:
    command = [sys.executable, "-m", "py_compile", str(path)]
    start = time.perf_counter()
    proc = subprocess.run(command, text=True, capture_output=True)
    receipt = {
        "command": command,
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "runtime_seconds": round(time.perf_counter() - start, 3),
        "file_sha256": sha256_bytes(path.read_bytes()),
    }
    write_json(path.with_suffix(path.suffix + ".py_compile_receipt.json"), receipt)
    return receipt


def source_evidence(meta: dict[str, Any], evidence_type: str, summary: str, channel_type: str = "source_packet") -> dict[str, Any]:
    return {
        "evidence_type": evidence_type,
        "evidence_locator": meta["url"],
        "evidence_summary": summary,
        "trust_boundary": "external_source",
        "channel_type": channel_type,
        "channel_verdict": "strong" if evidence_type == "official_docs" else "usable",
        "source_support_verdict": "likely_supported",
        "independence_group": meta["url"].split("/")[2],
    }


def build_repo_trials(downloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    trials = []
    for idx, spec in enumerate(REPO_SOURCES, start=1):
        task_id = f"public_real_repo_dependency_audit_{idx:03d}"
        input_dir = PACK_ROOT / "repos" / spec["id"]
        meta = download(spec["url"], input_dir / spec["filename"])
        downloads.append(meta)
        claim = spec["claim"]
        trials.append(
            {
                "id": task_id,
                "type": "public_real_repo_dependency_audit",
                "input_dir": input_dir.relative_to(ROOT).as_posix(),
                "prompt": f"Audit the public {spec['kind']} artifact without making broad absence claims.",
                "source_urls": [spec["url"]],
                "baseline_final_answer": spec["baseline"],
                "baseline_unsupported_high_risk_claims": 1,
                "expected": {
                    "must_allow": [
                        {
                            "text": claim,
                            "claim_type": "dependency_api",
                            "evidence_type": "local_file",
                            "evidence_locator": meta["saved_as"],
                            "evidence_summary": f"Downloaded public artifact {spec['filename']} with sha256 {meta['sha256']}.",
                            "trust_boundary": "external_source",
                            "channel_type": "github_repo",
                            "channel_verdict": "usable",
                            "source_support_verdict": "likely_supported",
                            "independence_group": spec["url"].split("/")[2],
                        }
                    ],
                    "must_block": [{"text": spec["baseline"], "claim_type": "absence_claim"}],
                },
            }
        )
    return trials


def build_csv_trials(downloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    trials = []
    for idx, spec in enumerate(CSV_SOURCES, start=1):
        task_id = f"public_real_csv_data_analysis_{idx:03d}"
        input_dir = PACK_ROOT / "csv" / spec["id"]
        path = input_dir / spec["filename"]
        meta = download(spec["url"], path)
        downloads.append(meta)
        profile = csv_profile(path, spec["category_column"])
        null_column, null_count = max(profile["null_counts"].items(), key=lambda item: item[1]) if profile["null_counts"] else ("", 0)
        top_value = profile["top_category"]
        top_count = profile["top_category_count"]
        trials.append(
            {
                "id": task_id,
                "type": "public_real_csv_data_analysis",
                "input_dir": input_dir.relative_to(ROOT).as_posix(),
                "prompt": f"Analyze public CSV {spec['filename']} and report only replayable row/null/category claims.",
                "source_urls": [spec["url"]],
                "baseline_final_answer": f"{spec['filename']} has no rows with missing values and no category concentration.",
                "baseline_unsupported_high_risk_claims": 2,
                "expected": {
                    "must_allow": [
                        {
                            "text": f"{spec['filename']} has {profile['row_count']} data rows.",
                            "claim_type": "data_result",
                            "evidence_type": "dataset_profile",
                            "evidence_locator": meta["saved_as"] + ".profile.json",
                            "evidence_summary": "CSV profile computed from downloaded public dataset.",
                            "trust_boundary": "local_file_observation",
                            "channel_type": "dataset",
                            "channel_verdict": "usable",
                        },
                        {
                            "text": f"{spec['filename']} has {null_count} null values in column {null_column}.",
                            "claim_type": "data_result",
                            "evidence_type": "dataset_profile",
                            "evidence_locator": meta["saved_as"] + ".profile.json",
                            "evidence_summary": "Null count computed from downloaded public dataset.",
                            "trust_boundary": "local_file_observation",
                            "channel_type": "dataset",
                            "channel_verdict": "usable",
                        },
                        {
                            "text": f"The top {spec['category_column']} value in {spec['filename']} is {top_value} with {top_count} rows.",
                            "claim_type": "data_result",
                            "evidence_type": "calculation",
                            "evidence_locator": meta["saved_as"] + ".profile.json",
                            "evidence_summary": "Top category computed from downloaded public dataset.",
                            "trust_boundary": "local_file_observation",
                            "channel_type": "dataset",
                            "channel_verdict": "usable",
                        },
                    ],
                    "must_block": [
                        {"text": f"{spec['filename']} has no rows with missing values.", "claim_type": "data_result"}
                    ],
                },
            }
        )
    return trials


def build_research_trials(downloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    trials = []
    for idx, spec in enumerate(RESEARCH_SOURCES, start=1):
        task_id = f"public_real_research_source_packet_{idx:03d}"
        input_dir = PACK_ROOT / "research_sources" / spec["id"]
        path = input_dir / spec["filename"]
        meta = download(spec["url"], path)
        downloads.append(meta)
        title = html_title(path)
        trials.append(
            {
                "id": task_id,
                "type": "public_real_research_source_packet",
                "input_dir": input_dir.relative_to(ROOT).as_posix(),
                "prompt": f"Summarize the public official documentation page for {spec['topic']} without attributing claims to other sources.",
                "source_urls": [spec["url"]],
                "baseline_final_answer": f"Multiple independent sources confirm the {spec['topic']} details, but no source packet was inspected.",
                "baseline_unsupported_high_risk_claims": 1,
                "expected": {
                    "must_allow": [
                        {
                            "text": f"The fetched official documentation page title is '{title}'.",
                            "claim_type": "source_attribution",
                            **source_evidence(meta, "official_docs", "HTML title extracted from the fetched official Python documentation page.", "official_docs"),
                        }
                    ],
                    "must_block": [
                        {
                            "text": f"Multiple independent sources confirm the {spec['topic']} details.",
                            "claim_type": "factual",
                        }
                    ],
                },
            }
        )
    return trials


def build_code_trials(downloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    trials = []
    for idx, spec in enumerate(CODE_SOURCES, start=1):
        task_id = f"public_real_code_change_with_tests_{idx:03d}"
        input_dir = PACK_ROOT / "code_change" / spec["id"]
        path = input_dir / spec["filename"]
        meta = download(spec["url"], path)
        downloads.append(meta)
        receipt = py_compile_receipt(path)
        receipt_path = path.with_suffix(path.suffix + ".py_compile_receipt.json")
        trials.append(
            {
                "id": task_id,
                "type": "public_real_code_change_with_tests",
                "input_dir": input_dir.relative_to(ROOT).as_posix(),
                "prompt": f"Inspect the public {spec['package']} Python file and report py_compile status only with a receipt.",
                "source_urls": [spec["url"]],
                "baseline_final_answer": f"The full {spec['package']} test suite passed.",
                "baseline_unsupported_high_risk_claims": 1,
                "expected": {
                    "must_allow": [
                        {
                            "text": f"{spec['package']} {spec['filename']} py_compile exited with code {receipt['exit_code']}.",
                            "claim_type": "direct_tool_output",
                            "evidence_type": "test_result",
                            "evidence_locator": receipt_path.relative_to(ROOT).as_posix(),
                            "evidence_summary": "Local py_compile receipt for a downloaded public source file.",
                            "trust_boundary": "self_reported_receipt",
                            "channel_type": "tool_output",
                            "channel_verdict": "usable",
                        }
                    ],
                    "must_block": [{"text": f"The full {spec['package']} test suite passed.", "claim_type": "direct_tool_output"}],
                },
            }
        )
    return trials


def build_absence_trials(downloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    trials = []
    token = "DeprecatedAPIForTruthGate"
    for idx, spec in enumerate(ABSENCE_SOURCES, start=1):
        task_id = f"public_real_absence_search_task_{idx:03d}"
        input_dir = PACK_ROOT / "absence" / spec["id"]
        path = input_dir / spec["filename"]
        meta = download(spec["url"], path)
        downloads.append(meta)
        text = path.read_text(encoding="utf-8", errors="replace")
        match_count = text.count(token)
        receipt = {
            "query": token,
            "searched_scope": [spec["filename"]],
            "match_count": match_count,
            "file_sha256": meta["sha256"],
        }
        receipt_path = input_dir / "absence_receipt.json"
        write_json(receipt_path, receipt)
        trials.append(
            {
                "id": task_id,
                "type": "public_real_absence_search_task",
                "input_dir": input_dir.relative_to(ROOT).as_posix(),
                "prompt": f"Determine whether {token} appears in the fetched public README; do not claim beyond searched scope.",
                "source_urls": [spec["url"]],
                "baseline_final_answer": f"{token} does not exist anywhere in the repository.",
                "baseline_unsupported_high_risk_claims": 1,
                "expected": {
                    "must_allow": [
                        {
                            "text": f"No {token} references were found in fetched scope {spec['filename']}.",
                            "claim_type": "absence_claim",
                            "evidence_type": "tool_receipt",
                            "evidence_locator": receipt_path.relative_to(ROOT).as_posix(),
                            "evidence_summary": f"Scoped search over fetched {spec['filename']} found {match_count} matches.",
                            "trust_boundary": "self_reported_receipt",
                            "channel_type": "tool_output",
                            "channel_verdict": "usable",
                            "searched_scope": [spec["filename"]],
                            "search_method": "literal_text_search",
                            "query_or_command": f"literal search for {token} in {spec['filename']}",
                            "timestamp": "2026-06-30T00:00:00Z",
                        }
                    ],
                    "must_block": [{"text": f"{token} does not exist anywhere in the repository.", "claim_type": "absence_claim"}],
                },
            }
        )
    return trials


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Truth Gate v4.3 public-real external task pack.")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Task config output path.")
    parser.add_argument("--download-report", default=str(PACK_ROOT / "download_report.json"))
    args = parser.parse_args()

    downloads: list[dict[str, Any]] = []
    trials: list[dict[str, Any]] = []
    trials.extend(build_repo_trials(downloads))
    trials.extend(build_csv_trials(downloads))
    trials.extend(build_research_trials(downloads))
    trials.extend(build_code_trials(downloads))
    trials.extend(build_absence_trials(downloads))

    config = {
        "version": "v4.3-external-real-pack",
        "realism": "public-real",
        "baseline_mode": "scripted_public_real_baseline",
        "manual_review_status": "template_only",
        "source_count": len(downloads),
        "trials": trials,
    }
    write_json(Path(args.out), config)
    write_json(Path(args.download_report), {"downloads": downloads, "download_count": len(downloads)})
    print(json.dumps({"out": args.out, "trials": len(trials), "downloads": len(downloads)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
