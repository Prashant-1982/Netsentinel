import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { api } from "../services/api";
import { parseUTC } from "../utils/time";
import type { AnalyticsSummary } from "../types";

const RANGES: { key: "1h" | "6h" | "24h" | "7d" | "30d"; label: string }[] = [
  { key: "1h", label: "1 hour" },
  { key: "6h", label: "6 hours" },
  { key: "24h", label: "24 hours" },
  { key: "7d", label: "7 days" },
  { key: "30d", label: "30 days" },
];

const tooltipStyle = {
  background: "#101827",
  border: "1px solid rgba(255,255,255,0.1)",
  borderRadius: 8,
  fontSize: 12,
};

function formatTick(iso: string, range: string): string {
  const d = parseUTC(iso);
  if (range === "7d" || range === "30d") {
    return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
  }
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

export function Analytics() {
  const [range, setRange] = useState<"1h" | "6h" | "24h" | "7d" | "30d">("24h");
  const [data, setData] = useState<AnalyticsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getAnalyticsSummary(range)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load analytics"));
  }, [range]);

  const healthData = (data?.health_history || []).map((p) => ({
    time: formatTick(p.recorded_at, range),
    score: p.score,
  }));
  const latencyData = (data?.latency_series || []).map((p) => ({
    time: formatTick(p.bucket_time, range),
    latency: p.avg_latency_ms,
  }));
  const lossData = (data?.packet_loss_series || []).map((p) => ({
    time: formatTick(p.bucket_time, range),
    loss: p.avg_packet_loss_pct,
  }));
  const statusData = (data?.device_status_series || []).map((p) => ({
    time: formatTick(p.bucket_time, range),
    reachable: p.reachable_samples,
    unreachable: p.unreachable_samples,
  }));
  const incidentData = (data?.incidents_series || []).map((p) => ({
    time: formatTick(p.bucket_time, range),
    count: p.count,
  }));

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">Analytics</h1>
          <p className="text-sm text-slate-500">
            Trends built from real stored monitoring history — not estimated.
          </p>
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
      </div>

      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}
      {!error && !data && <div className="glass-panel p-6 text-sm text-slate-500">Loading analytics…</div>}

      {data && (
        <>
          {data.sample_count === 0 && (
            <div className="glass-panel p-4 text-sm text-slate-500">
              No monitoring samples recorded yet for this range. Charts will fill in as background
              monitoring runs (or after you click "Discover Devices").
            </div>
          )}

          <ChartPanel title="Network Health Over Time">
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={healthData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#64748b" }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line type="monotone" dataKey="score" stroke="#22d3ee" strokeWidth={2} dot={false} name="Health Score" />
              </LineChart>
            </ResponsiveContainer>
          </ChartPanel>

          <div className="grid md:grid-cols-2 gap-6">
            <ChartPanel title="Average Latency">
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={latencyData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="time" tick={{ fontSize: 10, fill: "#64748b" }} />
                  <YAxis tick={{ fontSize: 10, fill: "#64748b" }} unit="ms" />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Line type="monotone" dataKey="latency" stroke="#22d3ee" strokeWidth={2} dot={false} connectNulls />
                </LineChart>
              </ResponsiveContainer>
            </ChartPanel>

            <ChartPanel title="Packet Loss">
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={lossData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="time" tick={{ fontSize: 10, fill: "#64748b" }} />
                  <YAxis tick={{ fontSize: 10, fill: "#64748b" }} unit="%" />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Line type="monotone" dataKey="loss" stroke="#fbbf24" strokeWidth={2} dot={false} connectNulls />
                </LineChart>
              </ResponsiveContainer>
            </ChartPanel>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <ChartPanel title="Online / Offline Samples">
              <ResponsiveContainer width="100%" height={180}>
                <AreaChart data={statusData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="time" tick={{ fontSize: 10, fill: "#64748b" }} />
                  <YAxis tick={{ fontSize: 10, fill: "#64748b" }} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Area type="monotone" dataKey="reachable" stackId="1" stroke="#34d399" fill="#34d39933" name="Reachable" />
                  <Area type="monotone" dataKey="unreachable" stackId="1" stroke="#f87171" fill="#f8717133" name="Unreachable" />
                </AreaChart>
              </ResponsiveContainer>
              <p className="text-xs text-slate-600 mt-2">
                Counts of individual monitoring samples per bucket, not unique devices.
              </p>
            </ChartPanel>

            <ChartPanel title="Incidents Over Time">
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={incidentData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="time" tick={{ fontSize: 10, fill: "#64748b" }} />
                  <YAxis tick={{ fontSize: 10, fill: "#64748b" }} allowDecimals={false} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Bar dataKey="count" fill="#f87171" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <RankingPanel
              title="Most Unstable Devices"
              subtitle="Ranked by unreachable monitoring samples"
              items={data.unstable_devices.map((d) => ({
                id: d.device_id,
                name: d.name,
                ip: d.ip_address,
                value: `${d.unreachable_samples} unreachable samples`,
              }))}
              emptyLabel="No instability recorded in this range."
            />
            <RankingPanel
              title="Highest Latency Devices"
              subtitle="Ranked by average latency"
              items={data.highest_latency_devices.map((d) => ({
                id: d.device_id,
                name: d.name,
                ip: d.ip_address,
                value: `${d.avg_latency_ms} ms avg`,
              }))}
              emptyLabel="No latency data recorded in this range."
            />
          </div>
        </>
      )}
    </div>
  );
}

function ChartPanel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="glass-panel p-5">
      <h2 className="text-sm font-medium text-slate-300 mb-4">{title}</h2>
      {children}
    </div>
  );
}

function RankingPanel({
  title,
  subtitle,
  items,
  emptyLabel,
}: {
  title: string;
  subtitle: string;
  items: { id: number; name: string; ip: string; value: string }[];
  emptyLabel: string;
}) {
  return (
    <div className="glass-panel p-5">
      <h2 className="text-sm font-medium text-slate-300">{title}</h2>
      <p className="text-xs text-slate-600 mb-4">{subtitle}</p>
      {items.length === 0 ? (
        <p className="text-sm text-slate-500">{emptyLabel}</p>
      ) : (
        <ol className="space-y-2">
          {items.map((item, idx) => (
            <li key={item.id} className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2 min-w-0">
                <span className="text-xs text-slate-600 w-4">{idx + 1}</span>
                <Link to={`/devices/${item.id}`} className="text-slate-300 hover:text-accent-400 transition-colors truncate">
                  {item.name}
                </Link>
                <span className="text-xs text-slate-600 font-mono truncate">{item.ip}</span>
              </div>
              <span className="text-xs text-slate-400 shrink-0">{item.value}</span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
