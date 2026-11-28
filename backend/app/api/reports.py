import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.report import Report
from app.models.user import User
from app.schemas.report import ReportGenerateRequest, ReportRead
from app.services.reports.generator import generate_report
from app.services.reports.render import render_report_markdown

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _to_read(report: Report) -> ReportRead:
    return ReportRead(
        id=report.id,
        period_label=report.period_label,
        period_start=report.period_start,
        period_end=report.period_end,
        generated_at=report.generated_at,
        generated_by=report.generated_by,
        total_devices=report.total_devices,
        avg_devices_online=report.avg_devices_online,
        avg_devices_offline=report.avg_devices_offline,
        avg_latency_ms=report.avg_latency_ms,
        avg_packet_loss_pct=report.avg_packet_loss_pct,
        health_score=report.health_score,
        incidents_total=report.incidents_total,
        incidents_critical=report.incidents_critical,
        incidents_high=report.incidents_high,
        most_affected_devices=json.loads(report.most_affected_devices_json),
        recommendations=json.loads(report.recommendations_json),
    )


@router.get("", response_model=list[ReportRead])
def list_reports(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    reports = db.query(Report).order_by(Report.generated_at.desc()).all()
    return [_to_read(r) for r in reports]


@router.get("/{report_id}", response_model=ReportRead)
def get_report(report_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return _to_read(report)


@router.post("/generate", response_model=ReportRead)
def generate(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        report = generate_report(db, period_label=payload.period, generated_by=current_user.username)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _to_read(report)


@router.get("/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    markdown = render_report_markdown(report)
    filename = f"netsentinel-report-{report.period_label}-{report.generated_at.strftime('%Y%m%d-%H%M')}.md"
    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
