import { Construction } from "lucide-react";

export function ComingSoon({ title }: { title: string }) {
  return (
    <div className="glass-panel p-10 flex flex-col items-center justify-center gap-3 text-center">
      <Construction size={32} className="text-accent-500/60" />
      <h2 className="text-lg font-semibold text-slate-200">{title}</h2>
      <p className="text-sm text-slate-500 max-w-sm">
        This section is planned for a later development phase and isn't built yet.
      </p>
    </div>
  );
}
