import type { DeviceStatus } from "../types";

const STATUS_CONFIG: Record<DeviceStatus, { label: string; dot: string; text: string }> = {
  online: { label: "Online", dot: "bg-status-healthy", text: "text-status-healthy" },
  offline: { label: "Offline", dot: "bg-status-critical", text: "text-status-critical" },
  warning: { label: "Warning", dot: "bg-status-warning", text: "text-status-warning" },
  unknown: { label: "Unknown", dot: "bg-status-unknown", text: "text-status-unknown" },
};

export function StatusBadge({ status }: { status: DeviceStatus }) {
  const config = STATUS_CONFIG[status] ?? STATUS_CONFIG.unknown;
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${config.text}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${config.dot}`} />
      {config.label}
    </span>
  );
}
