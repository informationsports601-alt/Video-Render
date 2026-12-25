from pathlib import Path
import sys

# Ensure the repository root is importable when pytest collects tests from /tests.
ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
