"""The engine's modules import each other by bare name (they run as scripts)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jyotish"))
