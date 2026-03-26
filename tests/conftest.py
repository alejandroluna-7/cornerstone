import sys
from pathlib import Path

# Make the project root importable so `tools.cornerstone` resolves correctly.
sys.path.insert(0, str(Path(__file__).parent.parent))
