#!/usr/bin/env python3
"""Write a baseline-vs-Truth-Gate comparison for the external-real pack."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare baseline and Truth Gate outputs for v4.3 external-real pack.")
    parser.add_argument("--run", default=str(ROOT / "tests" / "out" / "external-real"))
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "external-real" / "baseline_vs_truth_gate.md"))
    args = parser.parse_args()

    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "compare_baseline_vs_truth_gate.py"),
        "--run",
        args.run,
        "--out",
        args.out,
    ]
    return subprocess.run(cmd, cwd=str(ROOT)).returncode


if __name__ == "__main__":
    raise SystemExit(main())
