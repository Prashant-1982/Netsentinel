import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, FileSearch, Lightbulb, Wrench, CheckCircle2, Eye } from "lucide-react";
import { IncidentTimeline } from "../components/IncidentTimeline";
import { ConfirmationDialog } from "../components/ConfirmationDialog";
import { api } from "../services/api";
import type { IncidentDetail as IncidentDetailType } from "../types";

const SEVERITY_TEXT: Record<string, string> = {
  info: "text-slate-400",
  warning: "text-status-warning",
  high: "text-orange-400",
  critical: "text-status-critical",
};

export function IncidentDetail() {
  const { id } = useParams<{ id: string }>();
  const incidentId = Number(id);

  const [incident, setIncident] = useState<IncidentDetailType | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmAction, setConfirmAction] = useState<"acknowledge" | "resolve" | null>(null);

  function load() {
    api.getIncident(incidentId).then(setIncident).catch((err) => setError(err.message));
  }

  useEffect(() => {
    if (incidentId) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [incidentId]);

  async function handleAction() {
    if (!confirmAction) return;
    try {
      if (confirmAction === "acknowledge") await api.acknowledgeIncident(incidentId);
      else await api.resolveIncident(incidentId);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setConfirmAction(null);
    }
  }

  if (error) return <div className="glass-panel p-6 text-sm text-status-critical">{error}</div>;
  if (!incident) return <div className="glass-panel p-6 text-sm text-slate-500">Loading incident…</div>;

  return (
    <div className="space-y-6">
      <Link
        to="/incidents"
        className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-300 transition-colors"
      >
        <ArrowLeft size={16} />
        Back to Incidents
      </Link>

      <div className="glass-panel p-6">
        <div className="flex items-start justify-between flex-wrap gap-4">
          <div>
            <span className={`text-xs uppercase tracking-wider font-semibold ${SEVERITY_TEXT[incident.severity]}`}>
              {incident.severity} incident
            </span>
            {incident.is_simulated && (
              <span className="ml-2 text-[10px] uppercase tracking-wide text-accent-400/70 border border-accent-400/30 rounded px-1.5 py-0.5">
                Simulated
              </span>
            )}
            <h1 className="text-2xl font-semibold text-slate-100 mt-1">{incident.title}</h1>
            <p className="text-sm text-slate-500 mt-1">{incident.description}</p>
            <p className="text-xs text-slate-600 mt-2">
              Affected: {incident.affected_devices.map((d) => d.name).join(", ") || "Unknown"}
            </p>
          </div>
          <div className="flex gap-2">
            {incident.status === "open" && (
              <button
                onClick={() => setConfirmAction("acknowledge")}
                className="flex items-center gap-1.5 text-sm px-3 py-2 rounded-xl border border-line/10 text-slate-300 hover:bg-line/5 transition-colors"
              >
                <Eye size={14} /> Acknowledge
              </button>
            )}
            {incident.status !== "resolved" && (
              <button
                onClick={() => setConfirmAction("resolve")}
                className="flex items-center gap-1.5 text-sm px-3 py-2 rounded-xl bg-accent-500 hover:bg-accent-600 text-base-950 font-medium transition-colors"
              >
                <CheckCircle2 size={14} /> Resolve
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-2">
          <FileSearch size={16} className="text-accent-400" />
          <h2 className="text-sm font-medium text-slate-200">Observed Evidence</h2>
        </div>
        <p className="text-sm text-slate-400 font-mono leading-relaxed">{incident.observed_evidence}</p>
      </div>

      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-2">
          <Lightbulb size={16} className="text-status-warning" />
          <h2 className="text-sm font-medium text-slate-200">Possible Cause</h2>
        </div>
        <p className="text-sm text-slate-400 leading-relaxed">{incident.possible_cause}</p>
        <p className="text-xs text-slate-600 mt-2 italic">
          This is an inference from a rule-based engine, not a confirmed diagnosis.
        </p>
      </div>

      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-2">
          <Wrench size={16} className="text-status-healthy" />
          <h2 className="text-sm font-medium text-slate-200">Recommended Action</h2>
        </div>
        <p className="text-sm text-slate-400 leading-relaxed">{incident.recommended_action}</p>
      </div>

      <div className="glass-panel p-6">
        <h2 className="text-sm font-medium text-slate-200 mb-4">Timeline</h2>
        <IncidentTimeline events={incident.events} />
      </div>

      <ConfirmationDialog
        open={confirmAction !== null}
        title={confirmAction === "resolve" ? "Resolve this incident?" : "Acknowledge this incident?"}
        message={
          confirmAction === "resolve"
            ? "This marks the incident as resolved and closes it. It will still be visible in incident history."
            : "This marks the incident as being looked into, without closing it."
        }
        confirmLabel={confirmAction === "resolve" ? "Resolve" : "Acknowledge"}
        onConfirm={handleAction}
        onCancel={() => setConfirmAction(null)}
      />
    </div>
  );
}
