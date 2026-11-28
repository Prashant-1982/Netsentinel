import { useEffect, useState } from "react";
import { Loader2, RadarIcon, Router, Activity, AlertTriangle, CheckCircle2 } from "lucide-react";
import { api } from "../services/api";
import { parseUTC } from "../utils/time";
import type { MonitoringStatus, NetworkInterfacesResponse, SystemStatus } from "../types";

export function NetworkPage() {
  const [interfaces, setInterfaces] = useState<NetworkInterfacesResponse | null>(null);
  const [monitoring, setMonitoring] = useState<MonitoringStatus | null>(null);
  const [system, setSystem] = useState<SystemStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [discovering, setDiscovering] = useState(false);
  const [discoveryMessage, setDiscoveryMessage] = useState<string | null>(null);

  function load() {
    api.getNetworkInterfaces().then(setInterfaces).catch((err) => setError(err.message));
    api.getMonitoringStatus().then(setMonitoring).catch(() => {});
    api.getSystemStatus().then(setSystem).catch(() => {});
  }

  useEffect(() => {
    load();
    const interval = setInterval(load, 15000);
    return () => clearInterval(interval);
  }, []);

  async function handleDiscover() {
    setDiscovering(true);
    setDiscoveryMessage(null);
    try {
      const summary = await api.discoverDevices();
      setDiscoveryMessage(
        `Scanned ${summary.network_scanned} — ${summary.hosts_checked} hosts checked, ${summary.devices_online} online.`
      );
      load();
    } catch (err) {
      setDiscoveryMessage(err instanceof Error ? `Discovery failed: ${err.message}` : "Discovery failed");
    } finally {
      setDiscovering(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">Network</h1>
          <p className="text-sm text-slate-500">Local interfaces, monitoring loop status, and manual discovery.</p>
        </div>
        <button
          onClick={handleDiscover}
          disabled={discovering}
          className="flex items-center gap-2 rounded-xl bg-accent-500 hover:bg-accent-600 text-base-950 font-medium text-sm px-4 py-2.5 transition-colors disabled:opacity-50"
        >
          {discovering ? <Loader2 size={16} className="animate-spin" /> : <RadarIcon size={16} />}
          {discovering ? "Scanning…" : "Run Discovery Now"}
        </button>
      </div>

      {discoveryMessage && <div className="glass-panel p-3 text-sm text-slate-300">{discoveryMessage}</div>}
      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}

      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-1">
          <Router size={16} className="text-accent-400" />
          <h2 className="text-sm font-medium text-slate-200">Local Interfaces</h2>
        </div>
        <p className="text-xs text-slate-500 mb-4">
          Auto-detected networks this machine can see. Discovery scans the suggested target unless
          overridden.
        </p>

        {!interfaces && !error && <p className="text-sm text-slate-500">Loading…</p>}

        {interfaces && interfaces.interfaces.length === 0 && (
          <p className="text-sm text-slate-500">
            No local interfaces could be auto-detected on this system. Discovery will fall back to
            the <code>NETWORK_RANGE</code> configured in <code>backend/.env</code>.
          </p>
        )}

        {interfaces && interfaces.interfaces.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wider text-slate-500 border-b border-line/5">
                  <th className="py-2 font-medium">Interface</th>
                  <th className="py-2 font-medium">IP Address</th>
                  <th className="py-2 font-medium">Network</th>
                </tr>
              </thead>
              <tbody>
                {interfaces.interfaces.map((iface) => (
                  <tr key={iface.name} className="border-b border-line/5 last:border-0">
                    <td className="py-2 text-slate-300">{iface.name}</td>
                    <td className="py-2 text-slate-400 font-mono text-xs">{iface.ip_address}</td>
                    <td className="py-2 text-slate-400 font-mono text-xs">
                      {iface.network_cidr}
                      {iface.network_cidr === interfaces.suggested_target && (
                        <span className="ml-2 text-[10px] uppercase text-accent-400/80 border border-accent-400/30 rounded px-1 py-0.5">
                          Scan Target
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-1">
          <Activity size={16} className="text-accent-400" />
          <h2 className="text-sm font-medium text-slate-200">Background Monitoring</h2>
        </div>
        <p className="text-xs text-slate-500 mb-4">
          Runs automatically on the interval configured in{" "}
          <a href="/settings" className="text-accent-400 hover:underline">
            Settings
          </a>
          .
        </p>

        {!monitoring && <p className="text-sm text-slate-500">Loading…</p>}

        {monitoring && (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
            <div>
              <p className="text-xs text-slate-500">Interval</p>
              <p className="text-slate-300">{monitoring.interval_seconds}s</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Last Run</p>
              <p className="text-slate-300">
                {monitoring.last_run_at ? parseUTC(monitoring.last_run_at).toLocaleString() : "Not yet run"}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Status</p>
              <p
                className={`flex items-center gap-1.5 ${
                  monitoring.last_error ? "text-status-critical" : "text-status-healthy"
                }`}
              >
                {monitoring.last_error ? <AlertTriangle size={13} /> : <CheckCircle2 size={13} />}
                {monitoring.last_error ? "Error" : "Healthy"}
              </p>
            </div>
            {monitoring.last_run_summary && (
              <div className="col-span-2 sm:col-span-3 text-xs text-slate-500">
                Last scan: {monitoring.last_run_summary.network_scanned} —{" "}
                {monitoring.last_run_summary.hosts_checked} hosts,{" "}
                {monitoring.last_run_summary.devices_online} online,{" "}
                {monitoring.last_run_summary.new_devices} new
              </div>
            )}
            {monitoring.last_error && (
              <div className="col-span-2 sm:col-span-3 text-xs text-status-critical">{monitoring.last_error}</div>
            )}
          </div>
        )}
      </div>

      {system && (
        <div className="glass-panel p-6">
          <h2 className="text-sm font-medium text-slate-200 mb-4">System</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
            <InfoItem label="App" value={system.app_name} />
            <InfoItem label="Environment" value={system.environment} />
            <InfoItem label="Demo Mode" value={system.demo_mode ? "Enabled" : "Disabled"} />
            <InfoItem
              label="Network Controller"
              value={system.network_controller_is_real ? system.network_controller : `${system.network_controller} (simulated)`}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function InfoItem({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-slate-300 mt-0.5">{value}</p>
    </div>
  );
}
