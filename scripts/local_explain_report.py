"""Build the explanation report: .venv/bin/python scripts/local_explain_report.py"""
import sys

sys.path.insert(0, ".")
from thirdangle.interp.explain_report import main  # noqa: E402

if __name__ == "__main__":
    main()
