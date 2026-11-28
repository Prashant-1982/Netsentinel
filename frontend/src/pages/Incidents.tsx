import { useEffect, useState } from "react";
import { IncidentCard } from "../components/IncidentCard";
import { api } from "../services/api";
import type { Incident } from "../types";

const STATUS_FILTERS = [
  { key: "", label: "All" },
  { key: "open", label: "Open" },
  { key: "acknowledged", label: "Acknowledged" },
  { key: "resolved", label: "Resolved" },
];

const SEVERITY_FILTERS = [
  { key: "", label: "All Severities" },
  { key: "critical", label: "Critical" },
  { key: "high", label: "High" },
  { key: "warning", label: "Warning" },
  { key: "info", label: "Info" },
];

export function Incidents() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [status, setStatus] = useState("");
  const [severity, setSeverity] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    api
      .getIncidents({ status: status || undefined, severity: severity || undefined })
      .then(setIncidents)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load incidents"))
      .finally(() => setLoading(false));
  }

  useEffect(load, [status, severity]);

  const openCount = incidents.filter((i) => i.status !== "resolved").length;
  const criticalCount = incidents.filter((i) => i.severity === "critical" && i.status !== "resolved").length;
  const highCount = incidents.filter((i) => i.severity === "high" && i.status !== "resolved").length;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-100">Incidents</h1>
        <p className="text-sm text-slate-500">
          Automatically detected from monitoring data — evidence-based, not guessed.
        </p>
      </div>

      <div className="glass-panel p-4 flex items-center gap-6 flex-wrap">
        <div>
          <span className="text-2xl font-semibold text-slate-100">{openCount}</span>
          <span className="text-xs text-slate-500 ml-2">Active</span>
        </div>
        <div className="text-sm text-slate-400">
          {criticalCount} <span className="text-status-critical">Critical</span>
        </div>
        <div className="text-sm text-slate-400">
          {highCount} <span className="text-orange-400">High</span>
        </div>
      </div>

      <div className="flex flex-wrap gap-4">
        <div className="flex gap-1.5">
          {STATUS_FILTERS.map((f) => (
            <button
              key={f.key}
              onClick={() => setStatus(f.key)}
              className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${
                status === f.key
                  ? "bg-accent-500/15 text-accent-400 border border-accent-500/30"
                  : "text-slate-400 border border-line/5 hover:bg-line/5"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
        <div className="flex gap-1.5">
          {SEVERITY_FILTERS.map((f) => (
            <button
              key={f.key}
              onClick={() => setSeverity(f.key)}
              className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${
                severity === f.key
                  ? "bg-accent-500/15 text-accent-400 border border-accent-500/30"
                  : "text-slate-400 border border-line/5 hover:bg-line/5"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}
      {loading && <div className="glass-panel p-6 text-sm text-slate-500">Loading incidents…</div>}

      {!loading && !error && incidents.length === 0 && (
        <div className="glass-panel p-10 text-center text-sm text-slate-500">
          No incidents match this filter. Detection runs automatically every monitoring cycle.
        </div>
      )}

      <div className="space-y-2">
        {incidents.map((incident) => (
          <IncidentCard key={incident.id} incident={incident} />
        ))}
      </div>
    </div>
  );
}
