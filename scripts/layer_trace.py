"""Run the layer recorder: .venv/bin/python scripts/layer_trace.py --per-family 8 (see thirdangle/interp/layer_trace.py)."""
import sys

sys.path.insert(0, ".")
from thirdangle.interp.layer_trace import main  # noqa: E402

if __name__ == "__main__":
    main()
