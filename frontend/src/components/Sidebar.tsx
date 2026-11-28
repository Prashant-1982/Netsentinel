import { Link, NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Router,
  Network,
  AlertTriangle,
  Share2,
  BarChart3,
  FileText,
  Bot,
  Settings,
  ScrollText,
  Sparkles,
} from "lucide-react";
import { Logo } from "./Logo";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/devices", label: "Devices", icon: Router },
  { to: "/network", label: "Network", icon: Network },
  { to: "/incidents", label: "Incidents", icon: AlertTriangle },
  { to: "/topology", label: "Topology", icon: Share2 },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/ai-assistant", label: "Sentinel AI", icon: Bot },
  { to: "/demo", label: "Demo Mode", icon: Sparkles },
];

const NAV_ITEMS_BOTTOM = [
  { to: "/settings", label: "Settings", icon: Settings },
  { to: "/audit-logs", label: "Audit Logs", icon: ScrollText },
];

export function Sidebar() {
  return (
    <aside className="hidden md:flex w-60 shrink-0 flex-col border-r border-line/5 bg-base-900/80 backdrop-blur-xl">
      <div className="px-5 py-5 border-b border-line/5">
        <Link to="/dashboard" className="block hover:opacity-80 transition-opacity">
          <Logo />
        </Link>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => (
          <NavItem key={item.to} {...item} />
        ))}
      </nav>

      <div className="px-3 py-4 border-t border-line/5 space-y-1">
        {NAV_ITEMS_BOTTOM.map((item) => (
          <NavItem key={item.to} {...item} />
        ))}
      </div>
    </aside>
  );
}

function NavItem({ to, label, icon: Icon }: { to: string; label: string; icon: any }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors ${
          isActive
            ? "bg-accent-500/10 text-accent-400 shadow-[inset_0_0_0_1px_rgba(34,211,238,0.2)]"
            : "text-slate-400 hover:text-slate-100 hover:bg-line/5"
        }`
      }
    >
      <Icon size={18} strokeWidth={1.75} />
      <span>{label}</span>
    </NavLink>
  );
}
