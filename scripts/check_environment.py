"""
Part 1: verify the Python environment and print the version of every required library.
Run from the project root:  python scripts/check_environment.py

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with checking version compatibility between Python and the required libraries.
Prompts used: "I am on Python 3.13 with pandas 3.1, numpy 2.5, matplotlib 3.11, scikit-learn 1.9 and
yfinance 1.8. Are these versions compatible with each other, and is there anything I should pin?"
I manually verified all AI-generated outputs by running this script and the test notebook and
confirming every import and the small test calculations succeeded.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import importlib
import platform
import sys
from datetime import datetime

from config import LOG_DIR

REQUIRED = ["pandas", "numpy", "matplotlib", "sklearn", "yfinance", "requests", "jupyterlab"]
MIN_PYTHON = (3, 10)


def main():
    lines = [
        f"Environment check run at {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Python     : {platform.python_version()} ({sys.executable})",
        f"Platform   : {platform.system()} {platform.release()} ({platform.machine()})",
    ]
    ok = sys.version_info[:2] >= MIN_PYTHON
    lines.append(f"Python >= {MIN_PYTHON[0]}.{MIN_PYTHON[1]} : {'PASS' if ok else 'FAIL'}")

    for name in REQUIRED:
        try:
            module = importlib.import_module(name)
            version = getattr(module, "__version__", "installed")
            lines.append(f"  [PASS] {name:<11} {version}")
        except ImportError as err:
            ok = False
            lines.append(f"  [FAIL] {name:<11} not installed ({err})")

    lines.append("RESULT: all checks passed" if ok else "RESULT: fix the failures above")
    report = "\n".join(lines)
    print(report)
    (LOG_DIR / "environment_check.txt").write_text(report + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
