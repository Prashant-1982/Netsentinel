import { useEffect, useState } from "react";
import { Search, RadarIcon, Loader2, ShieldOff, ShieldCheck, Zap } from "lucide-react";
import { Link } from "react-router-dom";
import { parseUTC } from "../utils/time";
import { StatusBadge } from "../components/StatusBadge";
import { ConfirmationDialog } from "../components/ConfirmationDialog";
import { api } from "../services/api";
import type { Device, DeviceStatus } from "../types";

type FilterKey = "all" | DeviceStatus | "high_latency" | "packet_loss";

const FILTERS: { key: FilterKey; label: string }[] = [
  { key: "all", label: "All" },
  { key: "online", label: "Online" },
  { key: "offline", label: "Offline" },
  { key: "warning", label: "Warning" },
  { key: "high_latency", label: "High latency" },
  { key: "packet_loss", label: "Packet loss" },
];

function formatRelativeTime(iso: string): string {
  const diffMs = Date.now() - parseUTC(iso).getTime();
  const diffSec = Math.round(diffMs / 1000);
  if (diffSec < 60) return "Just now";
  const diffMin = Math.round(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.round(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  return `${Math.round(diffHr / 24)}d ago`;
}

export function Devices() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [filter, setFilter] = useState<FilterKey>("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [discovering, setDiscovering] = useState(false);
  const [discoveryMessage, setDiscoveryMessage] = useState<string | null>(null);
  const [pendingAction, setPendingAction] = useState<{ device: Device; action: "block" | "unblock" | "disconnect" } | null>(
    null
  );

  function loadDevices() {
    setLoading(true);
    setError(null);
    const params: Parameters<typeof api.getDevices>[0] = {};
    if (search) params.search = search;
    if (filter === "high_latency") params.high_latency = true;
    else if (filter === "packet_loss") params.packet_loss = true;
    else if (filter !== "all") params.status = filter;

    api
      .getDevices(params)
      .then(setDevices)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load devices"))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    const timeout = setTimeout(loadDevices, 250); // debounce search typing
    return () => clearTimeout(timeout);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter, search]);

  async function handleDiscover() {
    setDiscovering(true);
    setDiscoveryMessage(null);
    try {
      const summary = await api.discoverDevices();
      setDiscoveryMessage(
        `Scanned ${summary.network_scanned} — ${summary.hosts_checked} hosts checked, ` +
          `${summary.devices_online} online, ${summary.new_devices} new devices found.`
      );
      loadDevices();
    } catch (err) {
      setDiscoveryMessage(
        err instanceof Error ? `Discovery failed: ${err.message}` : "Discovery failed"
      );
    } finally {
      setDiscovering(false);
    }
  }

  async function handleConfirmedAction() {
    if (!pendingAction) return;
    const { device, action } = pendingAction;
    try {
      if (action === "block") await api.blockDevice(device.id);
      else if (action === "unblock") await api.unblockDevice(device.id);
      else await api.disconnectDevice(device.id);
      loadDevices();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setPendingAction(null);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">Devices</h1>
          <p className="text-sm text-slate-500">
            Devices discovered on the authorized network you're monitoring.
          </p>
        </div>
        <button
          onClick={handleDiscover}
          disabled={discovering}
          className="flex items-center gap-2 rounded-xl bg-accent-500 hover:bg-accent-600 text-base-950 font-medium text-sm px-4 py-2.5 transition-colors disabled:opacity-50"
        >
          {discovering ? <Loader2 size={16} className="animate-spin" /> : <RadarIcon size={16} />}
          {discovering ? "Scanning…" : "Discover Devices"}
        </button>
      </div>

      {discoveryMessage && (
        <div className="glass-panel p-3 text-sm text-slate-300">{discoveryMessage}</div>
      )}

      <div className="glass-panel p-4 flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="flex items-center gap-2 rounded-xl border border-line/10 bg-base-800/60 px-3 py-2 flex-1">
          <Search size={16} className="text-slate-500" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name, IP, or MAC"
            className="bg-transparent outline-none flex-1 text-sm text-slate-100 placeholder:text-slate-600"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key)}
              className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${
                filter === f.key
                  ? "bg-accent-500/15 text-accent-400 border border-accent-500/30"
                  : "text-slate-400 border border-line/5 hover:bg-line/5"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      <div className="glass-panel overflow-hidden">
        {error && <div className="p-4 text-sm text-status-critical">{error}</div>}
        {loading && <div className="p-6 text-sm text-slate-500">Loading devices…</div>}

        {!loading && !error && devices.length === 0 && (
          <div className="p-10 text-center text-sm text-slate-500">
            No devices found yet. Click "Discover Devices" to scan your network.
          </div>
        )}

        {!loading && !error && devices.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wider text-slate-500 border-b border-line/5">
                  <th className="px-4 py-3 font-medium">Name</th>
                  <th className="px-4 py-3 font-medium">IP</th>
                  <th className="px-4 py-3 font-medium">MAC</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Latency</th>
                  <th className="px-4 py-3 font-medium">Packet Loss</th>
                  <th className="px-4 py-3 font-medium">Last Seen</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.id} className="border-b border-line/5 last:border-0 hover:bg-line/[0.02]">
                    <td className="px-4 py-3 text-slate-200">
                      <Link to={`/devices/${device.id}`} className="hover:text-accent-400 transition-colors">
                        {device.name}
                      </Link>
                      {device.is_simulated && (
                        <span className="ml-2 text-[9px] uppercase tracking-wide text-accent-400/70 border border-accent-400/30 rounded px-1 py-0.5">
                          Demo
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-400 font-mono text-xs">{device.ip_address}</td>
                    <td className="px-4 py-3 text-slate-500 font-mono text-xs">
                      {device.mac_address || "—"}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={device.status} />
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {device.latency_ms != null ? `${device.latency_ms} ms` : "—"}
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {device.packet_loss_pct != null ? `${device.packet_loss_pct}%` : "—"}
                    </td>
                    <td className="px-4 py-3 text-slate-500">{formatRelativeTime(device.last_seen)}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => setPendingAction({ device, action: "disconnect" })}
                          className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg border border-status-warning/30 text-status-warning hover:bg-status-warning/10 transition-colors"
                        >
                          <Zap size={14} />
                          Disconnect
                        </button>
                        <button
                          onClick={() => setPendingAction({ device, action: device.is_blocked ? "unblock" : "block" })}
                          className={`inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg border transition-colors ${
                            device.is_blocked
                              ? "border-status-healthy/30 text-status-healthy hover:bg-status-healthy/10"
                              : "border-status-critical/30 text-status-critical hover:bg-status-critical/10"
                          }`}
                        >
                          {device.is_blocked ? <ShieldCheck size={14} /> : <ShieldOff size={14} />}
                          {device.is_blocked ? "Unblock" : "Block"}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <p className="text-xs text-slate-600">
        Device management actions are currently simulated via a mock controller — see Settings for
        integration status. MAC addresses may change over time on devices that randomize them.
      </p>

      <ConfirmationDialog
        open={pendingAction !== null}
        title={
          pendingAction?.action === "disconnect"
            ? "Force-disconnect this device?"
            : pendingAction?.action === "unblock"
            ? "Unblock this device?"
            : "Block this device?"
        }
        message={
          pendingAction
            ? `This will ${pendingAction.action} ${pendingAction.device.name} (${pendingAction.device.ip_address}). ` +
              "This action is currently simulated by the mock controller — no real network device is affected."
            : ""
        }
        confirmLabel={
          pendingAction?.action === "disconnect" ? "Disconnect" : pendingAction?.action === "unblock" ? "Unblock" : "Block"
        }
        destructive={pendingAction?.action !== "unblock"}
        onConfirm={handleConfirmedAction}
        onCancel={() => setPendingAction(null)}
      />
    </div>
  );
}
