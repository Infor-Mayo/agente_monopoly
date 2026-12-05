#!/usr/bin/env python3
"""Alias histórico de ``launch_training.py``.

Se conserva para accesos directos antiguos. El lanzador actual está en
``launch_training.py``.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    from launch_training import main as launcher_main
    launcher_main()


if __name__ == "__main__":
    main()
