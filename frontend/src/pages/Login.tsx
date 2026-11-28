import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Lock, User, AlertCircle } from "lucide-react";
import { Logo } from "../components/Logo";
import { LoginSplash } from "../components/LoginSplash";
import { api, setToken } from "../services/api";

export function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [showSplash, setShowSplash] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { access_token } = await api.login(username, password);
      setToken(access_token);
      setShowSplash(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
      setLoading(false);
    }
  }

  if (showSplash) {
    return <LoginSplash onComplete={() => navigate("/dashboard")} />;
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-base-950 bg-grid-pattern bg-grid relative overflow-hidden">
      {/* subtle animated glow behind the card */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-1/3 left-1/2 -translate-x-1/2 w-[500px] h-[500px] rounded-full bg-accent-500/10 blur-3xl animate-pulse" />
      </div>

      <div className="relative w-full max-w-sm glass-panel glow-border p-8">
        <div className="flex flex-col items-center gap-2 mb-8">
          <Logo size={40} showWordmark={false} />
          <h1 className="text-xl font-semibold text-slate-100">NetSentinel</h1>
          <p className="text-xs text-slate-500 text-center">
            See Your Network. Understand the Problem. Take Action.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-xs uppercase tracking-wider text-slate-500 mb-1.5 block">
              Username
            </label>
            <div className="flex items-center gap-2 rounded-xl border border-line/10 bg-base-800/60 px-3 py-2.5 focus-within:border-accent-500/50 transition-colors">
              <User size={16} className="text-slate-500" />
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoFocus
                className="bg-transparent outline-none flex-1 text-sm text-slate-100 placeholder:text-slate-600"
                placeholder="admin"
              />
            </div>
          </div>

          <div>
            <label className="text-xs uppercase tracking-wider text-slate-500 mb-1.5 block">
              Password
            </label>
            <div className="flex items-center gap-2 rounded-xl border border-line/10 bg-base-800/60 px-3 py-2.5 focus-within:border-accent-500/50 transition-colors">
              <Lock size={16} className="text-slate-500" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="bg-transparent outline-none flex-1 text-sm text-slate-100 placeholder:text-slate-600"
                placeholder="••••••••"
              />
            </div>
          </div>

          {error && (
            <div className="flex items-center gap-2 text-sm text-status-critical bg-status-critical/10 border border-status-critical/20 rounded-lg px-3 py-2">
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-accent-500 hover:bg-accent-600 text-base-950 font-medium py-2.5 transition-colors disabled:opacity-50"
          >
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </div>
    </div>
  );
}
