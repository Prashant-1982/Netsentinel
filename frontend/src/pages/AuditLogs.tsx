import { useEffect, useState } from "react";
import { ScrollText } from "lucide-react";
import { api } from "../services/api";
import { parseUTC } from "../utils/time";
import type { AuditLog } from "../types";

const ACTION_FILTERS = [
  { key: "", label: "All Actions" },
  { key: "BLOCK_DEVICE", label: "Block" },
  { key: "UNBLOCK_DEVICE", label: "Unblock" },
  { key: "DISCONNECT_DEVICE", label: "Disconnect" },
  { key: "ACKNOWLEDGE_INCIDENT", label: "Acknowledge Incident" },
  { key: "RESOLVE_INCIDENT", label: "Resolve Incident" },
];

function resultTone(result: string): string {
  if (result.includes("FAILED")) return "text-status-critical";
  if (result.includes("SIMULATED")) return "text-status-warning";
  return "text-status-healthy";
}

export function AuditLogs() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [action, setAction] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    api
      .getAuditLogs({ action: action || undefined })
      .then(setLogs)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load audit logs"))
      .finally(() => setLoading(false));
  }, [action]);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-100">Audit Logs</h1>
        <p className="text-sm text-slate-500">
          An immutable record of every management action taken, regardless of outcome.
        </p>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {ACTION_FILTERS.map((f) => (
          <button
            key={f.key}
            onClick={() => setAction(f.key)}
            className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${
              action === f.key
                ? "bg-accent-500/15 text-accent-400 border border-accent-500/30"
                : "text-slate-400 border border-line/5 hover:bg-line/5"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}
      {loading && <div className="glass-panel p-6 text-sm text-slate-500">Loading audit logs…</div>}

      {!loading && !error && logs.length === 0 && (
        <div className="glass-panel p-10 text-center text-sm text-slate-500">
          No audit log entries yet. They're created automatically whenever a management action is
          taken (block/unblock/disconnect a device, acknowledge/resolve an incident).
        </div>
      )}

      {!loading && !error && logs.length > 0 && (
        <div className="glass-panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wider text-slate-500 border-b border-line/5">
                  <th className="px-4 py-3 font-medium">Time</th>
                  <th className="px-4 py-3 font-medium">Actor</th>
                  <th className="px-4 py-3 font-medium">Action</th>
                  <th className="px-4 py-3 font-medium">Target</th>
                  <th className="px-4 py-3 font-medium">Result</th>
                  <th className="px-4 py-3 font-medium">Reason</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log) => (
                  <tr key={log.id} className="border-b border-line/5 last:border-0 hover:bg-line/[0.02]">
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                      {parseUTC(log.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-slate-300">{log.actor}</td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1.5 text-xs text-slate-300">
                        <ScrollText size={12} className="text-accent-400" />
                        {log.action.replace(/_/g, " ")}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-400 font-mono text-xs">{log.target}</td>
                    <td className={`px-4 py-3 text-xs font-medium ${resultTone(log.result)}`}>{log.result}</td>
                    <td className="px-4 py-3 text-slate-500 text-xs">{log.reason || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
