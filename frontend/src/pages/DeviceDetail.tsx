import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, Activity, Gauge, PackageX, Clock } from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { StatusBadge } from "../components/StatusBadge";
import { StatCard } from "../components/StatCard";
import { api } from "../services/api";
import { parseUTC } from "../utils/time";
import type { Device, MetricSummary } from "../types";

const RANGES: { key: "1h" | "6h" | "24h" | "7d"; label: string }[] = [
  { key: "1h", label: "1 hour" },
  { key: "6h", label: "6 hours" },
  { key: "24h", label: "24 hours" },
  { key: "7d", label: "7 days" },
];

function formatTick(iso: string, range: string): string {
  const d = parseUTC(iso);
  if (range === "7d") return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

export function DeviceDetail() {
  const { id } = useParams<{ id: string }>();
  const deviceId = Number(id);

  const [device, setDevice] = useState<Device | null>(null);
  const [metrics, setMetrics] = useState<MetricSummary | null>(null);
  const [range, setRange] = useState<"1h" | "6h" | "24h" | "7d">("24h");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!deviceId) return;
    api.getDevice(deviceId).then(setDevice).catch((err) => setError(err.message));
  }, [deviceId]);

  useEffect(() => {
    if (!deviceId) return;
    api
      .getDeviceMetrics(deviceId, range)
      .then(setMetrics)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load metrics"));
  }, [deviceId, range]);

  if (error) {
    return <div className="glass-panel p-6 text-sm text-status-critical">{error}</div>;
  }

  if (!device) {
    return <div className="glass-panel p-6 text-sm text-slate-500">Loading device…</div>;
  }

  const chartData = (metrics?.points || []).map((p) => ({
    time: formatTick(p.recorded_at, range),
    latency: p.latency_ms,
    packetLoss: p.packet_loss_pct,
  }));

  return (
    <div className="space-y-6">
      <Link
        to="/devices"
        className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-300 transition-colors"
      >
        <ArrowLeft size={16} />
        Back to Devices
      </Link>

      <div className="glass-panel p-6">
        <div className="flex items-start justify-between flex-wrap gap-4">
          <div>
            <span className="text-xs uppercase tracking-wider text-slate-500">Device</span>
            <h1 className="text-2xl font-semibold text-slate-100 mt-1">{device.name}</h1>
            <div className="mt-2">
              <StatusBadge status={device.status} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-x-8 gap-y-2 text-sm">
            <div>
              <span className="text-xs text-slate-500 block">IP</span>
              <span className="font-mono text-slate-300">{device.ip_address}</span>
            </div>
            <div>
              <span className="text-xs text-slate-500 block">MAC</span>
              <span className="font-mono text-slate-300">{device.mac_address || "—"}</span>
            </div>
            <div>
              <span className="text-xs text-slate-500 block">Hostname</span>
              <span className="text-slate-300">{device.hostname || "—"}</span>
            </div>
            <div>
              <span className="text-xs text-slate-500 block">Last Seen</span>
              <span className="text-slate-300">{parseUTC(device.last_seen).toLocaleString()}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Latency" value={device.latency_ms != null ? `${device.latency_ms} ms` : "—"} icon={Gauge} tone="neutral" />
        <StatCard
          label="Packet Loss"
          value={device.packet_loss_pct != null ? `${device.packet_loss_pct}%` : "—"}
          icon={PackageX}
          tone={(device.packet_loss_pct ?? 0) > 5 ? "critical" : "neutral"}
        />
        <StatCard label="Avg Latency" value={metrics?.avg_latency_ms != null ? `${metrics.avg_latency_ms} ms` : "—"} icon={Activity} tone="neutral" />
        <StatCard label="Min / Max" value={metrics?.min_latency_ms != null && metrics?.max_latency_ms != null ? `${metrics.min_latency_ms} / ${metrics.max_latency_ms} ms` : "—"} icon={Clock} tone="neutral" />
      </div>

      <div className="flex gap-1.5">
        {RANGES.map((r) => (
          <button
            key={r.key}
            onClick={() => setRange(r.key)}
            className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${
              range === r.key
                ? "bg-accent-500/15 text-accent-400 border border-accent-500/30"
                : "text-slate-400 border border-line/5 hover:bg-line/5"
            }`}
          >
            {r.label}
          </button>
        ))}
      </div>

      <div className="glass-panel p-5">
        <h2 className="text-sm font-medium text-slate-300 mb-4">Latency History</h2>
        {chartData.length === 0 ? (
          <p className="text-sm text-slate-500 py-10 text-center">
            No metric history yet for this range. Data is recorded automatically as background
            monitoring runs.
          </p>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#64748b" }} />
              <YAxis tick={{ fontSize: 11, fill: "#64748b" }} unit="ms" />
              <Tooltip
                contentStyle={{
                  background: "#101827",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: 8,
                  fontSize: 12,
                }}
              />
              <Line type="monotone" dataKey="latency" stroke="#22d3ee" strokeWidth={2} dot={false} name="Latency (ms)" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="glass-panel p-5">
        <h2 className="text-sm font-medium text-slate-300 mb-4">Packet Loss History</h2>
        {chartData.length === 0 ? (
          <p className="text-sm text-slate-500 py-10 text-center">No metric history yet for this range.</p>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#64748b" }} />
              <YAxis tick={{ fontSize: 11, fill: "#64748b" }} unit="%" />
              <Tooltip
                contentStyle={{
                  background: "#101827",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: 8,
                  fontSize: 12,
                }}
              />
              <Line type="monotone" dataKey="packetLoss" stroke="#fbbf24" strokeWidth={2} dot={false} name="Packet Loss (%)" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
