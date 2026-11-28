import { useEffect, useState } from "react";
import {
  Activity,
  Wifi,
  WifiOff,
  AlertTriangle,
  Gauge,
  PackageX,
  Info,
  TrendingUp,
  TrendingDown,
  Minus,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  YAxis,
} from "recharts";
import { StatCard } from "../components/StatCard";
import { Modal } from "../components/Modal";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import type { HealthHistoryPoint, NetworkHealth } from "../types";

const REFRESH_INTERVAL_MS = 15000;

function toneForScore(score: number): "healthy" | "warning" | "critical" {
  if (score >= 75) return "healthy";
  if (score >= 40) return "warning";
  return "critical";
}

export function Dashboard() {
  const [health, setHealth] = useState<NetworkHealth | null>(null);
  const [history, setHistory] = useState<HealthHistoryPoint[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [showInfo, setShowInfo] = useState(false);

  function load() {
    api.getNetworkHealth().then(setHealth).catch((err) => setError(err.message));
    api
      .getHealthHistory(24)
      .then(setHistory)
      .catch(() => {
        /* history is a nice-to-have; a failure here shouldn't block the dashboard */
      });
  }

  useEffect(() => {
    load();
    const interval = setInterval(load, REFRESH_INTERVAL_MS);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-100">Network Overview</h1>
        <p className="text-sm text-slate-500">
          Live status of your monitored network. Refreshes automatically every 15s.
        </p>
      </div>

      {error && (
        <div className="glass-panel border-status-warning/30 p-4 text-sm text-status-warning">
          Couldn't reach the backend API ({error}). Is the FastAPI server running on port 8000?
        </div>
      )}

      {!error && !health && (
        <div className="glass-panel p-6 text-sm text-slate-500">Loading network health…</div>
      )}

      {health && (
        <>
          <div className="glass-panel glow-border p-6">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs uppercase tracking-wider text-slate-500">
                    Network Health
                  </span>
                  <button
                    onClick={() => setShowInfo(true)}
                    aria-label="How is this calculated?"
                    className="text-slate-600 hover:text-accent-400 transition-colors"
                  >
                    <Info size={14} />
                  </button>
                </div>
                <div className="flex items-baseline gap-3 mt-1">
                  <span className={`text-5xl font-bold text-status-${toneForScore(health.score)}`}>
                    {health.score}
                  </span>
                  <span className="text-slate-500 text-lg">/ 100</span>
                  <span className={`text-sm font-medium text-status-${toneForScore(health.score)}`}>
                    {health.label.toUpperCase()}
                  </span>
                </div>
                <TrendIndicator trendPct={health.trend_pct} reference={health.trend_reference} />
              </div>

              <div className="flex items-center gap-4">
                {history.length > 1 && (
                  <div className="w-32 h-12">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={history}>
                        <YAxis domain={[0, 100]} hide />
                        <Line
                          type="monotone"
                          dataKey="score"
                          stroke="#22d3ee"
                          strokeWidth={2}
                          dot={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
                <Gauge size={40} className="text-accent-500/40" strokeWidth={1.5} />
              </div>
            </div>

            <div className="mt-4 pt-4 border-t border-line/5 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs text-slate-500">
              {health.explanation.map((line) => (
                <div key={line} className="leading-snug">
                  {line}
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
            <StatCard label="Devices Online" value={health.devices_online} icon={Wifi} tone="healthy" />
            <StatCard label="Devices Offline" value={health.devices_offline} icon={WifiOff} tone="critical" />
            <Link to="/incidents" className="block">
              <StatCard
                label="Active Incidents"
                value={health.active_incidents}
                icon={AlertTriangle}
                tone={health.active_incidents > 0 ? "warning" : "healthy"}
              />
            </Link>
            <StatCard label="Total Devices" value={health.devices_total} icon={Activity} tone="neutral" />
            <StatCard label="Packet Loss Score" value={`${health.breakdown.packet_loss}/20`} icon={PackageX} tone="neutral" />
          </div>

          <Modal open={showInfo} onClose={() => setShowInfo(false)} title="How is the health score calculated?">
            <p className="text-sm text-slate-400 mb-4">
              The score is a simple, fully transparent weighted sum out of 100 — nothing is hidden.
            </p>
            <div className="space-y-3">
              <ScoreRow label="Availability" points={health.breakdown.availability} weight={health.weights.availability} detail="Share of known devices currently online." />
              <ScoreRow label="Latency" points={health.breakdown.latency} weight={health.weights.latency} detail="Average latency across devices with a reading (0ms = full score, 300ms+ = zero)." />
              <ScoreRow label="Packet Loss" points={health.breakdown.packet_loss} weight={health.weights.packet_loss} detail="Average packet loss across devices with a reading (15%+ average = zero)." />
              <ScoreRow label="Incidents" points={health.breakdown.incidents} weight={health.weights.incidents} detail="Starts full; each open incident subtracts points based on severity, floored at 0." />
            </div>
            <p className="text-xs text-slate-600 mt-4">
              Score bands: 90-100 Excellent · 75-89 Good · 60-74 Fair · 40-59 Poor · 0-39 Critical.
            </p>
          </Modal>
        </>
      )}
    </div>
  );
}

function TrendIndicator({ trendPct, reference }: { trendPct: number | null; reference: string | null }) {
  if (trendPct === null) {
    return <p className="text-xs text-slate-600 mt-1">Not enough history yet for a trend.</p>;
  }
  const Icon = trendPct > 0 ? TrendingUp : trendPct < 0 ? TrendingDown : Minus;
  const tone = trendPct > 0 ? "text-status-healthy" : trendPct < 0 ? "text-status-critical" : "text-slate-500";
  return (
    <p className={`text-xs mt-1 flex items-center gap-1 ${tone}`}>
      <Icon size={12} />
      {trendPct > 0 ? "+" : ""}
      {trendPct}% from {reference}
    </p>
  );
}

function ScoreRow({ label, points, weight, detail }: { label: string; points: number; weight: number; detail: string }) {
  const pct = weight > 0 ? (points / weight) * 100 : 0;
  return (
    <div>
      <div className="flex items-center justify-between text-sm mb-1">
        <span className="text-slate-300">{label}</span>
        <span className="text-slate-400 font-mono text-xs">
          {points}/{weight} pts
        </span>
      </div>
      <div className="h-1.5 rounded-full bg-line/5 overflow-hidden">
        <div className="h-full bg-accent-500/70" style={{ width: `${Math.min(100, pct)}%` }} />
      </div>
      <p className="text-xs text-slate-600 mt-1">{detail}</p>
    </div>
  );
}
