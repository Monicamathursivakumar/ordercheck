from pathlib import Path
import os
import sys
import pytest


ROOT = Path(__file__).resolve().parent
REPORTS = Path(os.environ.get("ORDERCHECK_QA_REPORT_DIR", ROOT / "qa" / "reports"))


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    arguments = [
        "--cov=app",
        "--cov-report=term-missing",
        f"--cov-report=html:{REPORTS / 'coverage'}",
        f"--cov-report=json:{REPORTS / 'coverage.json'}",
        f"--junitxml={REPORTS / 'junit.xml'}",
        f"--html={REPORTS / 'pytest.html'}",
        "--self-contained-html",
    ]
    arguments.extend(sys.argv[1:])
    return pytest.main(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
