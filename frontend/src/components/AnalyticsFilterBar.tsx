import { RotateCcw } from "lucide-react";
import type { ConversationSummary } from "@/types/conversation";
import { Button } from "@/components/ui/button";

export interface DashboardFilterState {
  conversationId: string;
  participant: string;
  dateFrom: string;
  dateTo: string;
  category: string;
  inactivityMinutes?: number;
}

interface AnalyticsFilterBarProps {
  conversations: ConversationSummary[];
  participants?: string[];
  categories?: string[];
  filters: DashboardFilterState;
  onChange: (next: DashboardFilterState) => void;
  showInactivitySelector?: boolean;
}

export function AnalyticsFilterBar({
  conversations,
  participants = [],
  categories = [],
  filters,
  onChange,
  showInactivitySelector = false,
}: AnalyticsFilterBarProps) {
  const handleReset = () => {
    onChange({
      ...filters,
      participant: "",
      dateFrom: "",
      dateTo: "",
      category: "",
      ...(showInactivitySelector ? { inactivityMinutes: 60 } : {}),
    });
  };

  return (
    <div className="glass-card rounded-2xl p-4 flex flex-wrap items-end gap-3">
      <div className="flex flex-col gap-1 min-w-[190px] flex-1">
        <label className="text-[11px] font-medium text-slate-400">Conversation</label>
        <select
          aria-label="Filter conversation"
          value={filters.conversationId}
          onChange={(e) =>
            onChange({
              ...filters,
              conversationId: e.target.value,
              participant: "",
              category: "",
            })
          }
          className="rounded-xl bg-[#080D1B] border border-slate-700/70 px-3 py-2 text-xs text-white"
        >
          {conversations.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-1 min-w-[150px]">
        <label className="text-[11px] font-medium text-slate-400">Participant</label>
        <select
          aria-label="Filter participant"
          value={filters.participant}
          onChange={(e) => onChange({ ...filters, participant: e.target.value })}
          className="rounded-xl bg-[#080D1B] border border-slate-700/70 px-3 py-2 text-xs text-white"
        >
          <option value="">All Participants</option>
          {participants.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-1 min-w-[150px]">
        <label className="text-[11px] font-medium text-slate-400">Category</label>
        <select
          aria-label="Filter category"
          value={filters.category}
          onChange={(e) => onChange({ ...filters, category: e.target.value })}
          className="rounded-xl bg-[#080D1B] border border-slate-700/70 px-3 py-2 text-xs text-white"
        >
          <option value="">All Categories</option>
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-[11px] font-medium text-slate-400">From Date</label>
        <input
          aria-label="Filter from date"
          type="date"
          value={filters.dateFrom}
          onChange={(e) => onChange({ ...filters, dateFrom: e.target.value })}
          className="rounded-xl bg-[#080D1B] border border-slate-700/70 px-3 py-1.5 text-xs text-white"
        />
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-[11px] font-medium text-slate-400">To Date</label>
        <input
          aria-label="Filter to date"
          type="date"
          value={filters.dateTo}
          onChange={(e) => onChange({ ...filters, dateTo: e.target.value })}
          className="rounded-xl bg-[#080D1B] border border-slate-700/70 px-3 py-1.5 text-xs text-white"
        />
      </div>

      {showInactivitySelector && (
        <div className="flex flex-col gap-1">
          <label className="text-[11px] font-medium text-slate-400">Reply Window</label>
          <select
            aria-label="Inactivity window"
            value={filters.inactivityMinutes ?? 60}
            onChange={(e) =>
              onChange({ ...filters, inactivityMinutes: Number(e.target.value) })
            }
            className="rounded-xl bg-[#080D1B] border border-slate-700/70 px-3 py-2 text-xs text-white"
          >
            <option value={30}>30 minutes</option>
            <option value={60}>1 hour</option>
            <option value={1440}>24 hours</option>
          </select>
        </div>
      )}

      <Button type="button" variant="ghost" size="sm" onClick={handleReset}>
        <RotateCcw className="h-3.5 w-3.5" />
        Reset
      </Button>
    </div>
  );
}
