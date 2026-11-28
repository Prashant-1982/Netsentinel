import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  label: string;
  value: string | number;
  icon: LucideIcon;
  tone?: "neutral" | "healthy" | "warning" | "critical";
  sublabel?: string;
}

const TONE_STYLES: Record<NonNullable<StatCardProps["tone"]>, string> = {
  neutral: "text-accent-400",
  healthy: "text-status-healthy",
  warning: "text-status-warning",
  critical: "text-status-critical",
};

export function StatCard({ label, value, icon: Icon, tone = "neutral", sublabel }: StatCardProps) {
  return (
    <div className="glass-panel p-5 flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <span className="text-xs uppercase tracking-wider text-slate-500">{label}</span>
        <Icon size={18} className={TONE_STYLES[tone]} strokeWidth={1.75} />
      </div>
      <div className={`text-3xl font-semibold ${TONE_STYLES[tone]}`}>{value}</div>
      {sublabel && <span className="text-xs text-slate-500">{sublabel}</span>}
    </div>
  );
}
