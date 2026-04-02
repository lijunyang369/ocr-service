from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

sys.dont_write_bytecode = True

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
