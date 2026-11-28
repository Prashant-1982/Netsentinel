import { useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles, Gauge, PackageX, WifiOff, ServerCrash, RotateCcw, Loader2, Info } from "lucide-react";
import { api } from "../services/api";
import type { DemoScenarioResult } from "../types";

const SCENARIOS: {
  key: string;
  label: string;
  description: string;
  icon: typeof Gauge;
  tone: string;
}[] = [
  {
    key: "normal",
    label: "Normal Network",
    description: "Resets all demo devices to healthy and resolves any open demo incidents.",
    icon: RotateCcw,
    tone: "text-status-healthy",
  },
  {
    key: "high_latency",
    label: "Simulate High Latency",
    description: "Pushes one demo device's latency to 380ms, well above threshold.",
    icon: Gauge,
    tone: "text-status-warning",
  },
  {
    key: "packet_loss",
    label: "Simulate Packet Loss",
    description: "Pushes one demo device's packet loss to 35%.",
    icon: PackageX,
    tone: "text-status-warning",
  },
  {
    key: "device_offline",
    label: "Simulate Device Offline",
    description: "Takes one demo device offline entirely.",
    icon: WifiOff,
    tone: "text-status-critical",
  },
  {
    key: "segment_failure",
    label: "Simulate Network Segment Failure",
    description: "Takes 3 demo devices on the same subnet offline at once - triggers a single grouped incident.",
    icon: ServerCrash,
    tone: "text-status-critical",
  },
];

export function Demo() {
  const [running, setRunning] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<DemoScenarioResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function trigger(scenario: string) {
    setRunning(scenario);
    setError(null);
    try {
      const result = await api.triggerDemoScenario(scenario);
      setLastResult(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scenario failed");
    } finally {
      setRunning(null);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-100 flex items-center gap-2">
          <Sparkles size={20} className="text-accent-400" />
          Demo Mode
        </h1>
        <p className="text-sm text-slate-500">
          Trigger controlled scenarios on a dedicated set of simulated devices — safe to use
          anytime, never touches your real network data.
        </p>
      </div>

      <div className="glass-panel p-4 flex items-start gap-2 text-xs text-slate-500">
        <Info size={14} className="shrink-0 mt-0.5 text-accent-400" />
        <span>
          Demo devices (named "DEMO-...") live on a dedicated 10.99.99.x range and are tagged{" "}
          <code>is_simulated</code> everywhere - on the <Link to="/devices" className="text-accent-400 hover:underline">Devices</Link> table,{" "}
          <Link to="/incidents" className="text-accent-400 hover:underline">Incidents</Link>, and the Dashboard. They never interfere with
          real discovery or monitoring.
        </span>
      </div>

      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}

      <div className="grid sm:grid-cols-2 gap-4">
        {SCENARIOS.map((s) => {
          const Icon = s.icon;
          return (
            <button
              key={s.key}
              onClick={() => trigger(s.key)}
              disabled={running !== null}
              className="glass-panel p-5 text-left hover:bg-line/[0.03] transition-colors disabled:opacity-50"
            >
              <div className="flex items-center justify-between mb-2">
                <Icon size={20} className={s.tone} />
                {running === s.key && <Loader2 size={16} className="animate-spin text-slate-500" />}
              </div>
              <h3 className="text-sm font-medium text-slate-200">{s.label}</h3>
              <p className="text-xs text-slate-500 mt-1">{s.description}</p>
            </button>
          );
        })}
      </div>

      {lastResult && (
        <div className="glass-panel p-5">
          <h2 className="text-sm font-medium text-slate-200 mb-3">Last Scenario Result</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
            <div>
              <p className="text-xs text-slate-500">Scenario</p>
              <p className="text-slate-300">{lastResult.scenario.replace(/_/g, " ")}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Devices Affected</p>
              <p className="text-slate-300">{lastResult.devices_affected.join(", ") || "None"}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Incidents Created / Resolved</p>
              <p className="text-slate-300">
                {lastResult.incidents_created} / {lastResult.incidents_resolved}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Health Score After</p>
              <p className="text-slate-300">{lastResult.health_score}/100</p>
            </div>
          </div>
          <div className="flex gap-3 mt-4">
            <Link to="/dashboard" className="text-xs text-accent-400 hover:underline">
              View Dashboard →
            </Link>
            <Link to="/incidents" className="text-xs text-accent-400 hover:underline">
              View Incidents →
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
