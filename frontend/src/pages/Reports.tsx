import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, Loader2, Download } from "lucide-react";
import { api } from "../services/api";
import { parseUTC } from "../utils/time";
import type { Report } from "../types";

const PERIODS: { key: "24h" | "7d" | "30d"; label: string }[] = [
  { key: "24h", label: "Last 24 hours" },
  { key: "7d", label: "Last 7 days" },
  { key: "30d", label: "Last 30 days" },
];

function toneForScore(score: number): string {
  if (score >= 75) return "text-status-healthy";
  if (score >= 40) return "text-status-warning";
  return "text-status-critical";
}

export function Reports() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    api
      .getReports()
      .then(setReports)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load reports"))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  async function handleGenerate(period: "24h" | "7d" | "30d") {
    setGenerating(period);
    setError(null);
    try {
      await api.generateReport(period);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate report");
    } finally {
      setGenerating(null);
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-100">Reports</h1>
        <p className="text-sm text-slate-500">
          Generate a summary report from real stored monitoring data at any time.
        </p>
      </div>

      <div className="glass-panel p-4 flex flex-wrap items-center gap-2">
        <span className="text-xs text-slate-500 mr-1">Generate report for:</span>
        {PERIODS.map((p) => (
          <button
            key={p.key}
            onClick={() => handleGenerate(p.key)}
            disabled={generating !== null}
            className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg bg-accent-500/15 text-accent-400 border border-accent-500/30 hover:bg-accent-500/25 transition-colors disabled:opacity-50"
          >
            {generating === p.key ? <Loader2 size={13} className="animate-spin" /> : <FileText size={13} />}
            {p.label}
          </button>
        ))}
      </div>

      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}
      {loading && <div className="glass-panel p-6 text-sm text-slate-500">Loading reports…</div>}

      {!loading && reports.length === 0 && (
        <div className="glass-panel p-10 text-center text-sm text-slate-500">
          No reports generated yet. Pick a period above to create your first one.
        </div>
      )}

      <div className="space-y-2">
        {reports.map((report) => (
          <div key={report.id} className="glass-panel p-4 flex items-center justify-between gap-4 flex-wrap">
            <Link to={`/reports/${report.id}`} className="flex items-center gap-3 min-w-0 hover:opacity-80 transition-opacity">
              <div className="shrink-0 rounded-lg p-2 bg-accent-500/10">
                <FileText size={16} className="text-accent-400" />
              </div>
              <div className="min-w-0">
                <p className="text-sm text-slate-200">
                  {report.period_label} report
                  <span className={`ml-2 text-xs font-medium ${toneForScore(report.health_score)}`}>
                    {report.health_score}/100
                  </span>
                </p>
                <p className="text-xs text-slate-500">
                  Generated {parseUTC(report.generated_at).toLocaleString()} by {report.generated_by}
                  {report.incidents_total > 0 && ` · ${report.incidents_total} incident(s)`}
                </p>
              </div>
            </Link>
            <button
              onClick={() => api.downloadReport(report.id, report.period_label)}
              className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border border-line/10 text-slate-400 hover:bg-line/5 transition-colors shrink-0"
            >
              <Download size={13} /> Download
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
