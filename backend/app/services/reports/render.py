"""
Renders a Report as a downloadable Markdown document.

Markdown was chosen over PDF deliberately: producing a real PDF needs an
extra dependency (e.g. reportlab or weasyprint) that can't be verified in
this sandbox (see the project README's notes on the no-internet dev
environment). Markdown requires zero new dependencies, downloads cleanly,
renders readably in any editor/GitHub/Notion, and can be upgraded to PDF
later without changing the report data model.
"""
import json

from app.models.report import Report


def render_report_markdown(report: Report) -> str:
    most_affected = json.loads(report.most_affected_devices_json)
    recommendations = json.loads(report.recommendations_json)

    lines = [
        "# NetSentinel Network Report",
        "",
        f"**Period:** {report.period_label} "
        f"({report.period_start.strftime('%Y-%m-%d %H:%M')} UTC - "
        f"{report.period_end.strftime('%Y-%m-%d %H:%M')} UTC)",
        f"**Generated:** {report.generated_at.strftime('%Y-%m-%d %H:%M')} UTC by {report.generated_by}",
        "",
        "## Summary",
        "",
        f"- **Network Health Score:** {report.health_score}/100",
        f"- **Total Devices:** {report.total_devices}",
        f"- **Average Devices Online:** {report.avg_devices_online}",
        f"- **Average Devices Offline:** {report.avg_devices_offline}",
        f"- **Average Latency:** {report.avg_latency_ms if report.avg_latency_ms is not None else 'No data'} ms",
        f"- **Average Packet Loss:** {report.avg_packet_loss_pct if report.avg_packet_loss_pct is not None else 'No data'} %",
        "",
        "## Incidents",
        "",
        f"- **Total Incidents:** {report.incidents_total}",
        f"- **Critical:** {report.incidents_critical}",
        f"- **High:** {report.incidents_high}",
        "",
        "## Most Affected Devices",
        "",
    ]

    if most_affected:
        lines.append("| Device | IP Address | Unreachable Samples |")
        lines.append("|---|---|---|")
        for d in most_affected:
            lines.append(f"| {d['name']} | {d['ip_address']} | {d['unreachable_samples']} |")
    else:
        lines.append("No instability recorded this period.")

    lines += ["", "## Recommendations", ""]
    for rec in recommendations:
        lines.append(f"- {rec}")

    lines += [
        "",
        "---",
        "*Generated automatically by NetSentinel from stored monitoring data. "
        "Recommendations are rule-based, not AI-generated or professionally audited advice.*",
    ]

    return "\n".join(lines)
