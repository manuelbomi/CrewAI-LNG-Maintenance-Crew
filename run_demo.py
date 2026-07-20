#!/usr/bin/env python
"""
Build the LNG plant knowledge graph, run the three-agent maintenance
crew against it, and print the resulting report.

Usage:
    python run_demo.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from crew import main  # noqa: E402

if __name__ == "__main__":
    main()
