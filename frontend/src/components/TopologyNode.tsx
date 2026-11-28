import { Handle, Position } from "reactflow";
import { Router, Server, Wifi, Laptop, Monitor, Smartphone, Tv, Printer, HelpCircle } from "lucide-react";
import { Link } from "react-router-dom";
import type { TopologyNodeType } from "../types";

const ICONS: Record<TopologyNodeType, typeof Router> = {
  gateway: Router,
  switch: Server,
  access_point: Wifi,
  laptop: Laptop,
  desktop: Monitor,
  phone: Smartphone,
  tv: Tv,
  printer: Printer,
  device: HelpCircle,
};

const STATUS_COLORS: Record<string, string> = {
  online: "#34d399",
  offline: "#f87171",
  warning: "#fbbf24",
  unknown: "#64748b",
};

export interface TopologyNodeData {
  label: string;
  node_type: TopologyNodeType;
  status: string;
  ip_address: string | null;
  device_id: number | null;
  is_simulated: boolean;
}

export function TopologyNodeComponent({ data }: { data: TopologyNodeData }) {
  const Icon = ICONS[data.node_type] || HelpCircle;
  const color = STATUS_COLORS[data.status] || STATUS_COLORS.unknown;

  const content = (
    <div
      className="glass-panel px-3 py-2.5 flex items-center gap-2.5 min-w-[140px]"
      style={{ boxShadow: `0 0 0 1.5px ${color}55, 0 0 16px ${color}22` }}
    >
      <Handle type="target" position={Position.Top} style={{ opacity: 0 }} />
      <div className="shrink-0 rounded-lg p-1.5" style={{ backgroundColor: `${color}22` }}>
        <Icon size={16} style={{ color }} />
      </div>
      <div className="min-w-0">
        <p className="text-xs font-medium text-slate-200 truncate">{data.label}</p>
        {data.ip_address && <p className="text-[10px] text-slate-500 font-mono truncate">{data.ip_address}</p>}
        {data.is_simulated && <p className="text-[9px] text-accent-400/70 uppercase tracking-wide">Simulated</p>}
      </div>
      <Handle type="source" position={Position.Bottom} style={{ opacity: 0 }} />
    </div>
  );

  if (data.device_id) {
    return (
      <Link to={`/devices/${data.device_id}`} className="block">
        {content}
      </Link>
    );
  }
  return content;
}
