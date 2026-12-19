#!/usr/bin/env python3
"""Run the complete local Nuvio research refresh and regression suite."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
commands = [
    [sys.executable, str(ROOT / "scripts" / "update_research.py")],
    [sys.executable, str(ROOT / "scripts" / "collect_reddit.py")],
    [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests"), "-v"],
]
for command in commands:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)
print("Nuvio research refresh and tests completed.")
