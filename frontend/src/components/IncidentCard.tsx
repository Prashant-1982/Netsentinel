import { Link } from "react-router-dom";
import { AlertOctagon, AlertTriangle, Info, ShieldAlert } from "lucide-react";
import { parseUTC } from "../utils/time";
import type { Incident, IncidentSeverity } from "../types";

const SEVERITY_CONFIG: Record<IncidentSeverity, { icon: typeof Info; text: string; bg: string; border: string }> = {
  info: { icon: Info, text: "text-slate-400", bg: "bg-slate-500/10", border: "border-slate-500/20" },
  warning: { icon: AlertTriangle, text: "text-status-warning", bg: "bg-status-warning/10", border: "border-status-warning/20" },
  high: { icon: ShieldAlert, text: "text-orange-400", bg: "bg-orange-500/10", border: "border-orange-500/20" },
  critical: { icon: AlertOctagon, text: "text-status-critical", bg: "bg-status-critical/10", border: "border-status-critical/20" },
};

function formatRelativeTime(iso: string): string {
  const diffMs = Date.now() - parseUTC(iso).getTime();
  const diffMin = Math.round(diffMs / 60000);
  if (diffMin < 1) return "Just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.round(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  return `${Math.round(diffHr / 24)}d ago`;
}

export function IncidentCard({ incident }: { incident: Incident }) {
  const config = SEVERITY_CONFIG[incident.severity];
  const Icon = config.icon;

  return (
    <Link
      to={`/incidents/${incident.id}`}
      className={`block glass-panel p-4 border-l-2 ${config.border} hover:bg-line/[0.03] transition-colors`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3 min-w-0">
          <div className={`shrink-0 rounded-lg p-2 ${config.bg}`}>
            <Icon size={16} className={config.text} />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-sm font-medium text-slate-200 truncate">{incident.title}</h3>
              <span className={`text-[10px] uppercase tracking-wider font-semibold ${config.text}`}>
                {incident.severity}
              </span>
              {incident.status !== "open" && (
                <span className="text-[10px] uppercase tracking-wider text-slate-500 border border-line/10 rounded px-1.5 py-0.5">
                  {incident.status}
                </span>
              )}
              {incident.is_simulated && (
                <span className="text-[9px] uppercase tracking-wide text-accent-400/70 border border-accent-400/30 rounded px-1 py-0.5">
                  Simulated
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-1 truncate">
              {incident.affected_devices.map((d) => d.name).join(", ") || "Unknown device"}
            </p>
          </div>
        </div>
        <span className="text-xs text-slate-600 whitespace-nowrap shrink-0">
          {formatRelativeTime(incident.created_at)}
        </span>
      </div>
    </Link>
  );
}
