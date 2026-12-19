"""Build the replay page: .venv/bin/python scripts/build_layer_replay.py -> docs/results/layers/index.html"""
import sys

sys.path.insert(0, ".")
from thirdangle.interp.replay import main  # noqa: E402

if __name__ == "__main__":
    main()
