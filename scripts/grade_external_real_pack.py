#!/usr/bin/env python3
"""Grade the v4.3 external-real pack with the existing real-shadow grader."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Grade Truth Gate v4.3 external-real shadow pack.")
    parser.add_argument("--run", default=str(ROOT / "tests" / "out" / "external-real"))
    parser.add_argument("--mutation-report", required=True)
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "external-real" / "benchmark.json"))
    args = parser.parse_args()

    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "grade_real_shadow_pack.py"),
        "--run",
        args.run,
        "--mutation-report",
        args.mutation_report,
        "--out",
        args.out,
    ]
    return subprocess.run(cmd, cwd=str(ROOT)).returncode


if __name__ == "__main__":
    raise SystemExit(main())
