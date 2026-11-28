import { useEffect, useState } from "react";
import { Save, Loader2, CheckCircle2, Sun, Moon } from "lucide-react";
import { api } from "../services/api";
import { useTheme } from "../context/ThemeContext";
import type { EditableSettings, ReadOnlySettingsInfo } from "../types";

export function Settings() {
  const { theme, setTheme } = useTheme();
  const [editable, setEditable] = useState<EditableSettings | null>(null);
  const [readOnly, setReadOnly] = useState<ReadOnlySettingsInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api
      .getSettings()
      .then((res) => {
        setEditable(res.editable);
        setReadOnly(res.read_only);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load settings"));
  }, []);

  function updateField<K extends keyof EditableSettings>(key: K, value: number) {
    setEditable((prev) => (prev ? { ...prev, [key]: value } : prev));
  }

  async function handleSave() {
    if (!editable) return;
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const res = await api.updateSettings(editable);
      setEditable(res.editable);
      setReadOnly(res.read_only);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save settings");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-semibold text-slate-100">Settings</h1>
        <p className="text-sm text-slate-500">
          Changes here take effect immediately - no backend restart needed.
        </p>
      </div>

      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}

      <div className="glass-panel p-6">
        <h2 className="text-sm font-medium text-slate-200 mb-1">Appearance</h2>
        <p className="text-xs text-slate-500 mb-4">Choose how NetSentinel looks on this device.</p>
        <div className="flex gap-2">
          <button
            onClick={() => setTheme("dark")}
            className={`flex items-center gap-2 text-sm px-4 py-2.5 rounded-xl border transition-colors ${
              theme === "dark"
                ? "bg-accent-500/15 text-accent-400 border-accent-500/30"
                : "text-slate-400 border-line/10 hover:bg-line/5"
            }`}
          >
            <Moon size={15} /> Dark
          </button>
          <button
            onClick={() => setTheme("light")}
            className={`flex items-center gap-2 text-sm px-4 py-2.5 rounded-xl border transition-colors ${
              theme === "light"
                ? "bg-accent-500/15 text-accent-400 border-accent-500/30"
                : "text-slate-400 border-line/10 hover:bg-line/5"
            }`}
          >
            <Sun size={15} /> Light
          </button>
        </div>
      </div>

      {!editable && !error && (
        <div className="glass-panel p-6 text-sm text-slate-500">Loading settings…</div>
      )}

      {editable && (
        <div className="glass-panel p-6 space-y-5">
          <div>
            <h2 className="text-sm font-medium text-slate-200">Monitoring</h2>
            <p className="text-xs text-slate-500 mb-3">How often background monitoring re-checks devices.</p>
            <NumberField
              label="Monitoring Interval (seconds)"
              value={editable.monitor_interval_seconds}
              min={5}
              max={3600}
              onChange={(v) => updateField("monitor_interval_seconds", v)}
            />
          </div>

          <div className="pt-4 border-t border-line/5">
            <h2 className="text-sm font-medium text-slate-200">Latency Thresholds</h2>
            <p className="text-xs text-slate-500 mb-3">Used by incident detection and the Devices filter.</p>
            <div className="grid grid-cols-2 gap-4">
              <NumberField
                label="Warning (ms)"
                value={editable.latency_warning_ms}
                min={0}
                onChange={(v) => updateField("latency_warning_ms", v)}
              />
              <NumberField
                label="Critical (ms)"
                value={editable.latency_critical_ms}
                min={0}
                onChange={(v) => updateField("latency_critical_ms", v)}
              />
            </div>
          </div>

          <div className="pt-4 border-t border-line/5">
            <h2 className="text-sm font-medium text-slate-200">Packet Loss Thresholds</h2>
            <p className="text-xs text-slate-500 mb-3">Percentage thresholds for incident detection.</p>
            <div className="grid grid-cols-2 gap-4">
              <NumberField
                label="Warning (%)"
                value={editable.packet_loss_warning_pct}
                min={0}
                max={100}
                onChange={(v) => updateField("packet_loss_warning_pct", v)}
              />
              <NumberField
                label="Critical (%)"
                value={editable.packet_loss_critical_pct}
                min={0}
                max={100}
                onChange={(v) => updateField("packet_loss_critical_pct", v)}
              />
            </div>
          </div>

          <div className="pt-4 border-t border-line/5 flex items-center gap-3">
            <button
              onClick={handleSave}
              disabled={saving}
              className="flex items-center gap-2 text-sm px-4 py-2.5 rounded-xl bg-accent-500 hover:bg-accent-600 text-base-950 font-medium transition-colors disabled:opacity-50"
            >
              {saving ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />}
              Save Changes
            </button>
            {saved && (
              <span className="flex items-center gap-1.5 text-xs text-status-healthy">
                <CheckCircle2 size={14} /> Saved
              </span>
            )}
          </div>
        </div>
      )}

      {readOnly && (
        <div className="glass-panel p-6">
          <h2 className="text-sm font-medium text-slate-200 mb-1">Integration Status</h2>
          <p className="text-xs text-slate-500 mb-4">Read-only - these depend on your backend .env configuration.</p>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <InfoRow label="Network Range (auto-detected)" value={readOnly.network_range} />
            <InfoRow label="Environment" value={readOnly.environment} />
            <InfoRow
              label="Sentinel AI"
              value={readOnly.ai_configured ? `${readOnly.ai_provider} — ${readOnly.ai_model}` : `Not configured (provider: ${readOnly.ai_provider})`}
              tone={readOnly.ai_configured ? "text-status-healthy" : "text-status-warning"}
            />
            <InfoRow
              label="Network Controller"
              value={readOnly.network_controller_is_real ? readOnly.network_controller : `${readOnly.network_controller} (simulated)`}
              tone={readOnly.network_controller_is_real ? "text-status-healthy" : "text-status-warning"}
            />
            <InfoRow label="Demo Mode Available" value={readOnly.demo_mode ? "Yes" : "No"} />
          </div>
        </div>
      )}
    </div>
  );
}

function NumberField({
  label,
  value,
  onChange,
  min,
  max,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
}) {
  return (
    <div>
      <label className="text-xs text-slate-500 mb-1.5 block">{label}</label>
      <input
        type="number"
        value={value}
        min={min}
        max={max}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full rounded-xl border border-line/10 bg-base-800/60 px-3 py-2 text-sm text-slate-100 outline-none focus:border-accent-500/50 transition-colors"
      />
    </div>
  );
}

function InfoRow({ label, value, tone }: { label: string; value: string; tone?: string }) {
  return (
    <div>
      <p className="text-xs text-slate-500">{label}</p>
      <p className={`mt-0.5 ${tone || "text-slate-300"}`}>{value}</p>
    </div>
  );
}
