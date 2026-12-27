
import json

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORTS_DIR = PROJECT_ROOT / "data" / "reports"


def list_change_reports() -> list[dict]:
    """Return summaries of all persisted change reports."""

    if not REPORTS_DIR.exists():
        return []

    reports = []

    for report_file in REPORTS_DIR.glob("*.json"):
        with report_file.open(
            "r",
            encoding="utf-8"
        ) as file:
            report = json.load(file)

        reports.append({
            "report_id": report_file.stem,
            "document": report["document"],
            "celex_id": report["celex_id"],
            "previous_snapshot": report["previous_snapshot"],
            "current_snapshot": report["current_snapshot"],
            "comparison_date": report["comparison_date"],
            "summary": report["summary"],
        })

    return sorted(
        reports,
        key=lambda report: report["comparison_date"],
        reverse=True
    )


def get_change_report(report_id: str) -> dict | None:
    """Retrieve a persisted change report by its ID."""

    if not report_id or Path(report_id).name != report_id:
        return None

    if Path(report_id).suffix:
        return None

    report_file = REPORTS_DIR / f"{report_id}.json"

    if not report_file.is_file():
        return None

    with report_file.open(
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)
