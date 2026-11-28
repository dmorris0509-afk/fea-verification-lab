#!/usr/bin/env python3
"""Convenience launcher; run without installing the package first."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from fea_lab.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
