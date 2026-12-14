"""Generate one demo sound per preset into examples/output/.

Usage (from the repository root):
    python examples/generate_demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sfx_forge.cli import main

if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "output"
    raise SystemExit(main(["generate", "--all", "--count", "1",
                           "--seed", "42", "--out", str(out)]))
