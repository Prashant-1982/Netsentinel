import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, Download, Lightbulb } from "lucide-react";
import { api } from "../services/api";
import { parseUTC } from "../utils/time";
import type { Report } from "../types";

function toneForScore(score: number): string {
  if (score >= 75) return "text-status-healthy";
  if (score >= 40) return "text-status-warning";
  return "text-status-critical";
}

export function ReportDetail() {
  const { id } = useParams<{ id: string }>();
  const reportId = Number(id);
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (reportId) {
      api.getReport(reportId).then(setReport).catch((err) => setError(err.message));
    }
  }, [reportId]);

  if (error) return <div className="glass-panel p-6 text-sm text-status-critical">{error}</div>;
  if (!report) return <div className="glass-panel p-6 text-sm text-slate-500">Loading report…</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <Link
          to="/reports"
          className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-300 transition-colors"
        >
          <ArrowLeft size={16} />
          Back to Reports
        </Link>
        <button
          onClick={() => api.downloadReport(report.id, report.period_label)}
          className="flex items-center gap-1.5 text-sm px-3 py-2 rounded-xl bg-accent-500 hover:bg-accent-600 text-base-950 font-medium transition-colors"
        >
          <Download size={14} /> Download Markdown
        </button>
      </div>

      <div className="glass-panel glow-border p-6">
        <p className="text-xs uppercase tracking-wider text-slate-500">NetSentinel Network Report</p>
        <h1 className="text-2xl font-semibold text-slate-100 mt-1">
          {report.period_label} — {parseUTC(report.period_start).toLocaleDateString()} to{" "}
          {parseUTC(report.period_end).toLocaleDateString()}
        </h1>
        <p className="text-xs text-slate-500 mt-2">
          Generated {parseUTC(report.generated_at).toLocaleString()} by {report.generated_by}
        </p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <SummaryStat label="Health Score" value={`${report.health_score}/100`} tone={toneForScore(report.health_score)} />
        <SummaryStat label="Total Devices" value={report.total_devices} />
        <SummaryStat label="Avg Online" value={report.avg_devices_online} />
        <SummaryStat label="Avg Offline" value={report.avg_devices_offline} />
        <SummaryStat label="Avg Latency" value={report.avg_latency_ms != null ? `${report.avg_latency_ms} ms` : "No data"} />
        <SummaryStat label="Avg Packet Loss" value={report.avg_packet_loss_pct != null ? `${report.avg_packet_loss_pct}%` : "No data"} />
        <SummaryStat label="Total Incidents" value={report.incidents_total} />
        <SummaryStat
          label="Critical / High"
          value={`${report.incidents_critical} / ${report.incidents_high}`}
          tone={report.incidents_critical > 0 ? "text-status-critical" : undefined}
        />
      </div>

      <div className="glass-panel p-6">
        <h2 className="text-sm font-medium text-slate-200 mb-4">Most Affected Devices</h2>
        {report.most_affected_devices.length === 0 ? (
          <p className="text-sm text-slate-500">No instability recorded this period.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wider text-slate-500 border-b border-line/5">
                <th className="py-2 font-medium">Device</th>
                <th className="py-2 font-medium">IP Address</th>
                <th className="py-2 font-medium text-right">Unreachable Samples</th>
              </tr>
            </thead>
            <tbody>
              {report.most_affected_devices.map((d) => (
                <tr key={d.device_id} className="border-b border-line/5 last:border-0">
                  <td className="py-2">
                    <Link to={`/devices/${d.device_id}`} className="text-slate-300 hover:text-accent-400 transition-colors">
                      {d.name}
                    </Link>
                  </td>
                  <td className="py-2 text-slate-500 font-mono text-xs">{d.ip_address}</td>
                  <td className="py-2 text-right text-slate-400">{d.unreachable_samples}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-4">
          <Lightbulb size={16} className="text-status-warning" />
          <h2 className="text-sm font-medium text-slate-200">Recommendations</h2>
        </div>
        <ul className="space-y-2">
          {report.recommendations.map((rec, idx) => (
            <li key={idx} className="text-sm text-slate-400 flex gap-2">
              <span className="text-accent-400 shrink-0">•</span>
              <span>{rec}</span>
            </li>
          ))}
        </ul>
        <p className="text-xs text-slate-600 mt-4 italic">
          Rule-based recommendations generated from stored monitoring data - not AI-generated or
          professionally audited advice.
        </p>
      </div>
    </div>
  );
}

function SummaryStat({ label, value, tone }: { label: string; value: string | number; tone?: string }) {
  return (
    <div className="glass-panel p-4">
      <p className="text-xs uppercase tracking-wider text-slate-500">{label}</p>
      <p className={`text-xl font-semibold mt-1 ${tone || "text-slate-200"}`}>{value}</p>
    </div>
  );
}
