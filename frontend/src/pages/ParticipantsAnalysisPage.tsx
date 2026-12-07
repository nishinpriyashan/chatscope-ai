import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { listConversations } from "@/services/conversations";
import { fetchAnalyticsModule } from "@/services/analysis";
import {
  AnalyticsFilterBar,
  type DashboardFilterState,
} from "@/components/AnalyticsFilterBar";
import { ChartCard } from "@/charts/ChartCard";
import {
  MessagesByParticipantBarChart,
  ParticipantRadarChart,
  ResponseTimeComparisonBarChart,
} from "@/charts/ConversationCharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface ParticipantRow {
  participant: string;
  total_messages: number;
  total_words: number;
  average_message_length: number;
  percentage_of_messages: number;
  most_active_day: string | null;
  most_active_hour: number | null;
  emoji_count: number;
  media_count: number;
  question_count: number;
  conversations_started: number;
  average_response_seconds: number | null;
  response_rate_percent: number;
}

interface ParticipantsData {
  participants: ParticipantRow[];
  communication_summary: {
    most_messages: string | null;
    longest_average_messages: string | null;
    most_conversation_initiations: string | null;
    most_questions: string | null;
    most_emojis: string | null;
    highest_response_rate: string | null;
    methodology: string;
  };
}

interface ResponseTimesData {
  comparison: Array<{
    participant: string;
    average_response_seconds: number | null;
    median_response_seconds: number | null;
    response_rate_percent: number;
  }>;
}

interface CategoriesData {
  categories: Array<{ category: string }>;
}

export function ParticipantsAnalysisPage() {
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
    inactivityMinutes: 60,
  });

  useEffect(() => {
    if (!filters.conversationId && conversations.length > 0) {
      setFilters((prev) => ({ ...prev, conversationId: conversations[0].id }));
    }
  }, [conversations, filters.conversationId]);

  const cid = filters.conversationId;
  const apiFilters = {
    inactivityMinutes: filters.inactivityMinutes ?? 60,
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

  const participantsQuery = useQuery({
    queryKey: ["participants-detail", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<ParticipantsData>(cid, "participants", apiFilters),
    enabled: Boolean(cid),
  });

  const responseQuery = useQuery({
    queryKey: ["response-comparison", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<ResponseTimesData>(cid, "response-times", apiFilters),
    enabled: Boolean(cid),
  });

  const pData = participantsQuery.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">
          Participants Analysis
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Compare participant message volume, reply latency, initiations, questions, and multi-axis activity.
        </p>
      </div>

      {!cid ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              Upload a WhatsApp conversation to compare participants.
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
            showInactivitySelector
            onChange={(next) => {
              setFilters(next);
              if (next.conversationId) {
                setSearchParams({ conversationId: next.conversationId });
              }
            }}
          />

          {pData && (
            <>
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base">Communication Leaderboards</CardTitle>
                  <CardDescription className="text-xs">
                    {pData.communication_summary.methodology}
                  </CardDescription>
                </CardHeader>
                <CardContent className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
                  <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                    <p className="text-slate-400">Most Messages</p>
                    <p className="text-sm font-semibold text-white mt-1 truncate">
                      {pData.communication_summary.most_messages ?? "—"}
                    </p>
                  </div>
                  <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                    <p className="text-slate-400">Longest Avg</p>
                    <p className="text-sm font-semibold text-white mt-1 truncate">
                      {pData.communication_summary.longest_average_messages ?? "—"}
                    </p>
                  </div>
                  <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                    <p className="text-slate-400">Most Initiations</p>
                    <p className="text-sm font-semibold text-white mt-1 truncate">
                      {pData.communication_summary.most_conversation_initiations ?? "—"}
                    </p>
                  </div>
                  <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                    <p className="text-slate-400">Most Questions</p>
                    <p className="text-sm font-semibold text-white mt-1 truncate">
                      {pData.communication_summary.most_questions ?? "—"}
                    </p>
                  </div>
                  <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                    <p className="text-slate-400">Most Emojis</p>
                    <p className="text-sm font-semibold text-white mt-1 truncate">
                      {pData.communication_summary.most_emojis ?? "—"}
                    </p>
                  </div>
                  <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                    <p className="text-slate-400">Top Response Rate</p>
                    <p className="text-sm font-semibold text-white mt-1 truncate">
                      {pData.communication_summary.highest_response_rate ?? "—"}
                    </p>
                  </div>
                </CardContent>
              </Card>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <ChartCard
                  title="Participant Activity Radar"
                  description="Normalized relative share (0–100) across top participants"
                  exportFilename="participant-radar.png"
                >
                  <ParticipantRadarChart participants={pData.participants} />
                </ChartCard>

                <ChartCard
                  title="Response Time Comparison"
                  description="Average & median reply latency in minutes"
                  exportFilename="response-time-comparison.png"
                >
                  <ResponseTimeComparisonBarChart
                    data={responseQuery.data?.data.comparison ?? []}
                  />
                </ChartCard>
              </div>

              <ChartCard
                title="Total Messages by Participant"
                description="Message volume share across participants"
                exportFilename="participant-message-totals.png"
              >
                <MessagesByParticipantBarChart data={pData.participants} />
              </ChartCard>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Detailed Participant Metrics</CardTitle>
                </CardHeader>
                <CardContent className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="text-slate-400 border-b border-slate-800">
                      <tr>
                        <th className="py-2 pr-3">Participant</th>
                        <th className="py-2 pr-3">Messages</th>
                        <th className="py-2 pr-3">Share</th>
                        <th className="py-2 pr-3">Words</th>
                        <th className="py-2 pr-3">Avg Chars</th>
                        <th className="py-2 pr-3">Questions</th>
                        <th className="py-2 pr-3">Emojis</th>
                        <th className="py-2 pr-3">Media</th>
                        <th className="py-2">Response Rate</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {pData.participants.map((p) => (
                        <tr key={p.participant}>
                          <td className="py-2 pr-3 font-medium text-white">{p.participant}</td>
                          <td className="py-2 pr-3 text-slate-300">{p.total_messages}</td>
                          <td className="py-2 pr-3">
                            <Badge variant="default">{p.percentage_of_messages}%</Badge>
                          </td>
                          <td className="py-2 pr-3 text-slate-300">{p.total_words}</td>
                          <td className="py-2 pr-3 text-slate-300">{p.average_message_length}</td>
                          <td className="py-2 pr-3 text-slate-300">{p.question_count}</td>
                          <td className="py-2 pr-3 text-slate-300">{p.emoji_count}</td>
                          <td className="py-2 pr-3 text-slate-300">{p.media_count}</td>
                          <td className="py-2">
                            <Badge variant="secondary">{p.response_rate_percent}%</Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </CardContent>
              </Card>
            </>
          )}
        </>
      )}
    </div>
  );
}
