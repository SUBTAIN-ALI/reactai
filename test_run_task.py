#!/usr/bin/env python3
"""Run a quick test: resolve key and call run_task. Run from project root."""
import os
import sys
from pathlib import Path

# Run from project root (directory containing this script).
PROJECT_ROOT = Path(__file__).resolve().parent
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(PROJECT_ROOT))

from agent import run_task

def main():
    print("Testing run_task (travel_feasibility)...")
    result = run_task("travel_feasibility", "I have $1200 and want to visit Tokyo for a week")
    print("structured_data:", result["structured_data"])
    print("final_output (first 300 chars):", (result["final_output"] or "")[:300])
    print("OK")

if __name__ == "__main__":
    main()
