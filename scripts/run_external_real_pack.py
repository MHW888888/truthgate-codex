#!/usr/bin/env python3
"""Run the v4.3 external-real pack through the existing real-shadow runner."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Truth Gate v4.3 external-real shadow pack.")
    parser.add_argument("--tasks", default=str(ROOT / "evals" / "external_real_pack" / "external_tasks.json"))
    parser.add_argument("--out", default=str(ROOT / "tests" / "out" / "external-real"))
    args = parser.parse_args()

    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "run_real_shadow_pack.py"),
        "--tasks",
        args.tasks,
        "--out",
        args.out,
    ]
    return subprocess.run(cmd, cwd=str(ROOT)).returncode


if __name__ == "__main__":
    raise SystemExit(main())
