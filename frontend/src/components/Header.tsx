import { ShieldCheck, LogOut } from "lucide-react";
import { clearToken } from "../services/api";
import { useNavigate } from "react-router-dom";
import { ThemeToggle } from "./ThemeToggle";

interface HeaderProps {
  username?: string;
}

export function Header({ username = "admin" }: HeaderProps) {
  const navigate = useNavigate();

  function handleLogout() {
    clearToken();
    navigate("/login");
  }

  return (
    <header className="h-16 border-b border-line/5 bg-base-900/60 backdrop-blur-xl flex items-center justify-between px-6">
      <div className="flex items-center gap-2 text-xs text-slate-500">
        <span className="hidden sm:inline">See Your Network. Understand the Problem. Take Action.</span>
      </div>

      <div className="flex items-center gap-4">
        <ThemeToggle />
        <div className="flex items-center gap-2 text-sm text-slate-300">
          <ShieldCheck size={16} className="text-status-healthy" />
          <span className="capitalize">{username}</span>
        </div>
        <button
          onClick={handleLogout}
          className="flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-200 transition-colors"
        >
          <LogOut size={16} />
          <span className="hidden sm:inline">Sign out</span>
        </button>
      </div>
    </header>
  );
}
