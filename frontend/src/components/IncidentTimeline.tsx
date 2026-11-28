import { Circle, CheckCircle2, Eye, PlusCircle } from "lucide-react";
import { parseUTC } from "../utils/time";
import type { IncidentEvent } from "../types";

const EVENT_ICONS: Record<string, typeof Circle> = {
  created: PlusCircle,
  acknowledged: Eye,
  resolved: CheckCircle2,
};

export function IncidentTimeline({ events }: { events: IncidentEvent[] }) {
  if (events.length === 0) {
    return <p className="text-sm text-slate-500">No timeline events yet.</p>;
  }

  return (
    <ol className="space-y-4">
      {events.map((event, idx) => {
        const Icon = EVENT_ICONS[event.event_type] || Circle;
        const isLast = idx === events.length - 1;
        return (
          <li key={event.id} className="flex gap-3">
            <div className="flex flex-col items-center">
              <Icon size={16} className="text-accent-400 shrink-0" />
              {!isLast && <div className="w-px flex-1 bg-line/10 mt-1" />}
            </div>
            <div className="pb-4">
              <p className="text-sm text-slate-300">{event.message}</p>
              <p className="text-xs text-slate-600 mt-0.5">
                {parseUTC(event.created_at).toLocaleString()}
              </p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
