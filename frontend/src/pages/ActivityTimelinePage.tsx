import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { CalendarDays, Clock } from "lucide-react";
import { listConversations } from "@/services/conversations";
import { fetchAnalyticsModule } from "@/services/analysis";
import {
  AnalyticsFilterBar,
  type DashboardFilterState,
} from "@/components/AnalyticsFilterBar";
import { ChartCard } from "@/charts/ChartCard";
import {
  HourlyActivityBarChart,
  MessagesOverTimeLineChart,
  WeeklyActivityHeatmap,
} from "@/charts/ConversationCharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface ActivityData {
  timestamped_message_count: number;
  hourly: Array<{ hour: number; count: number }>;
  daily: Array<{ date: string; count: number }>;
  weekly: Array<{ day: string; count: number }>;
  heatmap: Array<{ day: string; hour: number; count: number }>;
  weekday_vs_weekend: {
    weekday: number;
    weekend: number;
    weekday_percent: number;
    weekend_percent: number;
  };
  day_periods: Array<{ period: string; count: number }>;
  most_active_dates: Array<{ date: string; count: number }>;
  inactive_periods: Array<{ start: string; end: string; duration_hours: number }>;
  note: string | null;
}

interface ParticipantsData {
  participants: Array<{ participant: string }>;
}

interface CategoriesData {
  categories: Array<{ category: string }>;
}

export function ActivityTimelinePage() {
  const [searchParams, setSearchParams] = useSearchParams();

  const conversationsQuery = useQuery({
    queryKey: ["conversations", 1, ""],
    queryFn: () => listConversations(1, 50),
  });
  const conversations = useMemo(
    () => conversationsQuery.data?.items ?? [],
    [conversationsQuery.data]
  );

  const [filters, setFilters] = useState<DashboardFilterState>({
    conversationId: searchParams.get("conversationId") || "",
    participant: "",
    dateFrom: "",
    dateTo: "",
    category: "",
  });

  useEffect(() => {
    if (!filters.conversationId && conversations.length > 0) {
      setFilters((prev) => ({ ...prev, conversationId: conversations[0].id }));
    }
  }, [conversations, filters.conversationId]);

  const cid = filters.conversationId;
  const apiFilters = {
    participant: filters.participant || undefined,
    dateFrom: filters.dateFrom ? `${filters.dateFrom}T00:00:00` : undefined,
    dateTo: filters.dateTo ? `${filters.dateTo}T23:59:59` : undefined,
    category: filters.category || undefined,
  };

  const baseParticipantsQuery = useQuery({
    queryKey: ["base-participants", cid],
    queryFn: () => fetchAnalyticsModule<ParticipantsData>(cid, "participants"),
    enabled: Boolean(cid),
  });
  const baseCategoriesQuery = useQuery({
    queryKey: ["base-categories", cid],
    queryFn: () => fetchAnalyticsModule<CategoriesData>(cid, "categories"),
    enabled: Boolean(cid),
  });

  const activityQuery = useQuery({
    queryKey: ["analysis-activity", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<ActivityData>(cid, "activity", apiFilters),
    enabled: Boolean(cid),
  });

  const activity = activityQuery.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">
          Activity Timeline
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Hourly bars, weekly 7×24 activity heatmap, daily trend lines, and inactivity windows.
        </p>
      </div>

      {!cid ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              Upload a WhatsApp conversation first to inspect activity patterns.
            </p>
            <Link to="/upload">
              <Button size="sm">Upload Conversation</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <>
          <AnalyticsFilterBar
            conversations={conversations}
            participants={(baseParticipantsQuery.data?.data.participants ?? []).map(
              (p) => p.participant
            )}
            categories={(baseCategoriesQuery.data?.data.categories ?? []).map(
              (c) => c.category
            )}
            filters={filters}
            onChange={(next) => {
              setFilters(next);
              if (next.conversationId) {
                setSearchParams({ conversationId: next.conversationId });
              }
            }}
          />

          {activityQuery.isLoading ? (
            <p className="text-sm text-slate-400">Calculating timeline metrics...</p>
          ) : activity ? (
            <>
              {activity.note && (
                <div className="rounded-xl border border-[#F59E0B]/40 bg-[#F59E0B]/10 p-3.5 text-sm text-[#FDE68A]">
                  {activity.note}
                </div>
              )}

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <ChartCard
                  title="Hourly Activity"
                  description="Message frequency across 24 hours"
                  exportFilename="timeline-hourly.png"
                >
                  <HourlyActivityBarChart data={activity.hourly} />
                </ChartCard>

                <ChartCard
                  title="Messages Over Time"
                  description="Daily message volume trajectory"
                  exportFilename="timeline-daily.png"
                >
                  <MessagesOverTimeLineChart data={activity.daily} />
                </ChartCard>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Weekly Activity Heatmap (Day × Hour)</CardTitle>
                  <CardDescription>
                    Hover any cell to inspect exact day-of-week and hourly counts
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <WeeklyActivityHeatmap data={activity.heatmap} />
                </CardContent>
              </Card>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-base">
                      <Clock className="h-4 w-4 text-[#21B8FF]" />
                      Time of Day Breakdown
                    </CardTitle>
                    <CardDescription>
                      Weekday {activity.weekday_vs_weekend.weekday_percent}% vs Weekend{" "}
                      {activity.weekday_vs_weekend.weekend_percent}%
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="grid grid-cols-2 gap-3">
                    {activity.day_periods.map((p) => (
                      <div
                        key={p.period}
                        className="rounded-xl border border-slate-800 bg-[#080D1B]/70 p-3"
                      >
                        <p className="text-xs text-slate-400">{p.period}</p>
                        <p className="text-lg font-semibold text-white mt-0.5">{p.count}</p>
                      </div>
                    ))}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-base">
                      <CalendarDays className="h-4 w-4 text-[#7C5CFC]" />
                      Most Active Dates
                    </CardTitle>
                    <CardDescription>
                      {activity.timestamped_message_count} timestamped messages analyzed
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {activity.most_active_dates.length === 0 ? (
                      <p className="text-xs text-slate-500">No dated messages available.</p>
                    ) : (
                      activity.most_active_dates.map((d) => (
                        <div
                          key={d.date}
                          className="flex items-center justify-between rounded-xl border border-slate-800 bg-[#080D1B]/70 px-3.5 py-2 text-xs"
                        >
                          <span className="font-mono text-slate-200">{d.date}</span>
                          <Badge variant="secondary">{d.count} messages</Badge>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>
              </div>
            </>
          ) : null}
        </>
      )}
    </div>
  );
}
