import { FormEvent, useState } from "react";
import { Bot, Send, Loader2, FileSearch, Lightbulb, Wrench, AlertTriangle } from "lucide-react";
import { api } from "../services/api";
import type { SentinelAIResponse } from "../types";

interface Turn {
  question: string;
  response: SentinelAIResponse | null;
  error: string | null;
}

const EXAMPLE_QUESTIONS = [
  "Why is the network unhealthy right now?",
  "Are there any devices with high latency?",
  "What's causing the most recent incident?",
];

export function SentinelAI() {
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [loading, setLoading] = useState(false);

  async function ask(q: string) {
    const trimmed = q.trim();
    if (!trimmed || loading) return;
    setLoading(true);
    setQuestion("");
    setTurns((prev) => [...prev, { question: trimmed, response: null, error: null }]);
    try {
      const response = await api.askSentinelAI(trimmed);
      setTurns((prev) => {
        const next = [...prev];
        next[next.length - 1] = { question: trimmed, response, error: null };
        return next;
      });
    } catch (err) {
      setTurns((prev) => {
        const next = [...prev];
        next[next.length - 1] = {
          question: trimmed,
          response: null,
          error: err instanceof Error ? err.message : "Request failed",
        };
        return next;
      });
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    ask(question);
  }

  return (
    <div className="space-y-5 flex flex-col h-full">
      <div>
        <h1 className="text-xl font-semibold text-slate-100 flex items-center gap-2">
          <Bot size={20} className="text-accent-400" />
          Sentinel AI
        </h1>
        <p className="text-sm text-slate-500">
          Ask about your network. Every answer is grounded in real collected evidence — shown
          alongside the explanation, never invented.
        </p>
      </div>

      {turns.length === 0 && (
        <div className="glass-panel p-6">
          <p className="text-sm text-slate-500 mb-3">Try asking:</p>
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_QUESTIONS.map((q) => (
              <button
                key={q}
                onClick={() => ask(q)}
                className="text-xs px-3 py-2 rounded-lg border border-line/10 text-slate-400 hover:bg-line/5 hover:text-slate-200 transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="flex-1 space-y-4 overflow-y-auto">
        {turns.map((turn, idx) => (
          <TurnCard key={idx} turn={turn} />
        ))}
        {loading && (
          <div className="glass-panel p-4 flex items-center gap-2 text-sm text-slate-500">
            <Loader2 size={14} className="animate-spin" />
            Sentinel AI is analyzing your network…
          </div>
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask Sentinel AI about your network…"
          disabled={loading}
          className="flex-1 rounded-xl border border-line/10 bg-base-800/60 px-4 py-3 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-accent-500/50 transition-colors disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="rounded-xl bg-accent-500 hover:bg-accent-600 text-base-950 p-3 transition-colors disabled:opacity-50"
        >
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}

function TurnCard({ turn }: { turn: Turn }) {
  return (
    <div className="space-y-2">
      <div className="flex justify-end">
        <div className="glass-panel px-4 py-2.5 max-w-[80%] text-sm text-slate-200">{turn.question}</div>
      </div>

      {turn.error && (
        <div className="glass-panel p-4 text-sm text-status-critical flex items-center gap-2">
          <AlertTriangle size={16} />
          {turn.error}
        </div>
      )}

      {turn.response && (
        <div className="glass-panel p-5 space-y-4">
          {!turn.response.ai_configured && (
            <div className="text-xs px-3 py-2 rounded-lg bg-status-warning/10 border border-status-warning/20 text-status-warning">
              Sentinel AI isn't configured with an API key, so this is the rule-based fallback
              analysis, not an AI-generated response. Set <code>ANTHROPIC_API_KEY</code> in{" "}
              <code>backend/.env</code> and restart the backend to enable full AI explanations.
            </div>
          )}
          {turn.response.source === "ai_error" && (
            <div className="text-xs px-3 py-2 rounded-lg bg-status-critical/10 border border-status-critical/20 text-status-critical">
              The AI request didn't succeed - showing evidence-only fallback below.
            </div>
          )}

          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <Bot size={14} className="text-accent-400" />
              <h3 className="text-xs uppercase tracking-wider text-slate-500">Summary</h3>
            </div>
            <p className="text-sm text-slate-300">{turn.response.summary}</p>
          </div>

          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <Lightbulb size={14} className="text-status-warning" />
              <h3 className="text-xs uppercase tracking-wider text-slate-500">Possible Cause</h3>
            </div>
            <p className="text-sm text-slate-400">{turn.response.possible_cause}</p>
          </div>

          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <Wrench size={14} className="text-status-healthy" />
              <h3 className="text-xs uppercase tracking-wider text-slate-500">Recommended Steps</h3>
            </div>
            <ul className="space-y-1">
              {turn.response.recommended_steps.map((step, i) => (
                <li key={i} className="text-sm text-slate-400 flex gap-2">
                  <span className="text-accent-400 shrink-0">{i + 1}.</span>
                  {step}
                </li>
              ))}
            </ul>
          </div>

          <details className="text-xs">
            <summary className="flex items-center gap-2 cursor-pointer text-slate-500 hover:text-slate-300 transition-colors">
              <FileSearch size={13} />
              View raw evidence used for this answer
            </summary>
            <pre className="mt-2 p-3 rounded-lg bg-base-950/60 text-slate-500 overflow-x-auto text-[10px] leading-relaxed">
              {JSON.stringify(turn.response.evidence, null, 2)}
            </pre>
          </details>
        </div>
      )}
    </div>
  );
}
