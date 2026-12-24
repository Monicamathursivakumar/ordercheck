import ipaddress
import json
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ElementTree

from flask import Blueprint, abort, current_app, render_template, request, send_from_directory
from flask_login import current_user, login_required


qa_dashboard_bp = Blueprint("qa_dashboard", __name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "qa" / "reports"
SCREENSHOTS_DIR = PROJECT_ROOT / "qa" / "screenshots"
TRACEABILITY_FILE = PROJECT_ROOT / "requirements_traceability.xlsx"
DEFECT_REPORT_FILE = PROJECT_ROOT / "DEFECT_REPORT.md"


def _is_local_request():
    host = urlsplit(f"//{request.host}").hostname
    if host not in ("localhost", "127.0.0.1", "::1"):
        return False
    remote_addr = request.remote_addr
    if not remote_addr:
        return False
    try:
        return ipaddress.ip_address(remote_addr).is_loopback
    except ValueError:
        return False


def _read_junit(path):
    if not path.is_file():
        return {"available": False, "status": "No JUnit report", "path": str(path)}
    try:
        root = ElementTree.parse(path).getroot()
    except (ElementTree.ParseError, OSError):
        return {"available": False, "status": "JUnit report is unreadable", "path": str(path)}

    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    if not suites:
        suites = root.findall(".//testsuite")
    tests = sum(int(suite.attrib.get("tests", 0)) for suite in suites)
    failures = sum(int(suite.attrib.get("failures", 0)) for suite in suites)
    errors = sum(int(suite.attrib.get("errors", 0)) for suite in suites)
    skipped = sum(int(suite.attrib.get("skipped", 0)) for suite in suites)
    duration = sum(float(suite.attrib.get("time", 0)) for suite in suites)
    return {
        "available": True,
        "status": "Available",
        "tests": tests,
        "passed": max(0, tests - failures - errors - skipped),
        "failed": failures + errors,
        "skipped": skipped,
        "duration_seconds": duration,
        "path": str(path.relative_to(PROJECT_ROOT)),
    }


def _read_coverage(report_dir=REPORTS_DIR):
    path = report_dir / "coverage.json"
    if not path.is_file():
        return None
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    totals = content.get("totals", {})
    return totals.get("percent_covered")


def _read_requirement_coverage():
    if not TRACEABILITY_FILE.is_file():
        return None
    from openpyxl import load_workbook

    workbook = load_workbook(TRACEABILITY_FILE, read_only=True, data_only=True)
    try:
        if "Requirement Traceability" not in workbook.sheetnames:
            return None
        sheet = workbook["Requirement Traceability"]
        rows = sheet.iter_rows(values_only=True)
        headers = next(rows, ())
        status_index = next(
            (index for index, value in enumerate(headers)
             if str(value).strip().lower() == "status"),
            None,
        )
        if status_index is None:
            return None
        statuses = [
            str(row[status_index]).strip().lower()
            for row in rows
            if len(row) > status_index and row[0]
        ]
        if not statuses:
            return None
        covered = sum(status in ("verified", "covered") for status in statuses)
        return {
            "covered": covered,
            "total": len(statuses),
            "percent": round(covered * 100 / len(statuses), 1),
        }
    finally:
        workbook.close()


def _read_defects():
    if not DEFECT_REPORT_FILE.is_file():
        return None
    defects = []
    for line in DEFECT_REPORT_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) >= 4 and cells[0].isdigit():
            defects.append({
                "id": cells[0],
                "summary": cells[1],
                "severity": cells[2],
                "status": cells[3],
            })
    return defects


def _dashboard_data():
    latest = _read_junit(REPORTS_DIR / "junit.xml")
    history = []
    before = REPORTS_DIR / "before-fix" / "junit.xml"
    if before.is_file():
        history.append({"label": "Before fixes", **_read_junit(before)})
    after_fix_runs = []
    for directory in sorted(REPORTS_DIR.glob("after-fix*"), key=lambda item: item.stat().st_mtime):
        report = _read_junit(directory / "junit.xml")
        if report["available"]:
            after_fix_runs.append((directory, report))
            history.append({"label": directory.name, **report})
    if after_fix_runs:
        latest_dir, latest = after_fix_runs[-1]
    if latest["available"] and not after_fix_runs:
        history.append({"label": "Latest run", **latest})

    screenshots = sorted(
        file.name for file in SCREENSHOTS_DIR.glob("*.png")
        if file.is_file()
    ) if SCREENSHOTS_DIR.is_dir() else []
    return {
        "latest": latest,
        "code_coverage": _read_coverage(latest_dir if after_fix_runs else REPORTS_DIR),
        "requirement_coverage": _read_requirement_coverage(),
        "defects": _read_defects(),
        "screenshots": screenshots,
        "history": history,
    }


def _require_local_admin():
    if not current_app.config.get("QA_DASHBOARD_ENABLED", False):
        abort(404)
    if current_user.role_name != "Administrator":
        abort(403)
    if not _is_local_request():
        abort(404)


@qa_dashboard_bp.route("/qa-dashboard")
@login_required
def dashboard():
    _require_local_admin()
    return render_template("qa_dashboard/index.html", data=_dashboard_data())


@qa_dashboard_bp.route("/qa-dashboard/screenshots/<path:filename>")
@login_required
def screenshot(filename):
    _require_local_admin()
    if Path(filename).name != filename or not filename.lower().endswith(".png"):
        abort(404)
    return send_from_directory(SCREENSHOTS_DIR, filename, mimetype="image/png")
