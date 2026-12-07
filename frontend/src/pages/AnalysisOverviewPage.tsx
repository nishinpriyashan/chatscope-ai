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
  HourlyActivityBarChart,
  MessagesByParticipantBarChart,
  MessagesOverTimeLineChart,
  SentimentDonutChart,
} from "@/charts/ConversationCharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

interface OverviewData {
  total_messages: number;
  user_messages: number;
  system_messages: number;
  media_messages: number;
  total_participants: number;
  total_words: number;
  average_words_per_message: number;
  conversation_duration: string;
  messages_per_day: number;
}

interface ParticipantsData {
  participants: Array<{
    participant: string;
    total_messages: number;
    total_words: number;
  }>;
}

interface ActivityData {
  hourly: Array<{ hour: number; count: number }>;
  daily: Array<{ date: string; count: number }>;
}

interface SentimentData {
  distribution: Array<{ sentiment: string; count: number; percentage: number }>;
}

interface CategoriesData {
  categories: Array<{ category: string; count: number }>;
}

export function AnalysisOverviewPage() {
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

  // Unfiltered lists for populating filter dropdowns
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

  const overviewQuery = useQuery({
    queryKey: ["overview", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<OverviewData>(cid, "overview", apiFilters),
    enabled: Boolean(cid),
  });
  const participantsQuery = useQuery({
    queryKey: ["participants-filtered", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<ParticipantsData>(cid, "participants", apiFilters),
    enabled: Boolean(cid),
  });
  const activityQuery = useQuery({
    queryKey: ["activity-filtered", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<ActivityData>(cid, "activity", apiFilters),
    enabled: Boolean(cid),
  });
  const sentimentQuery = useQuery({
    queryKey: ["sentiment-filtered", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<SentimentData>(cid, "sentiment", apiFilters),
    enabled: Boolean(cid),
  });

  const overview = overviewQuery.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">
          Analysis Overview
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Interactive conversation metrics, participant shares, daily volume, and sentiment overview.
        </p>
      </div>

      {!cid ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              Upload a WhatsApp conversation to view interactive analytics.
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

          {overview && (
            <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
              <Card>
                <CardHeader className="p-4 pb-1">
                  <CardDescription className="text-xs">Total Messages</CardDescription>
                  <CardTitle className="text-xl">{overview.total_messages}</CardTitle>
                </CardHeader>
              </Card>
              <Card>
                <CardHeader className="p-4 pb-1">
                  <CardDescription className="text-xs">Participants</CardDescription>
                  <CardTitle className="text-xl">{overview.total_participants}</CardTitle>
                </CardHeader>
              </Card>
              <Card>
                <CardHeader className="p-4 pb-1">
                  <CardDescription className="text-xs">Total Words</CardDescription>
                  <CardTitle className="text-xl">{overview.total_words}</CardTitle>
                </CardHeader>
              </Card>
              <Card>
                <CardHeader className="p-4 pb-1">
                  <CardDescription className="text-xs">Avg Words / Msg</CardDescription>
                  <CardTitle className="text-xl">{overview.average_words_per_message}</CardTitle>
                </CardHeader>
              </Card>
              <Card>
                <CardHeader className="p-4 pb-1">
                  <CardDescription className="text-xs">Msgs / Day</CardDescription>
                  <CardTitle className="text-xl">{overview.messages_per_day}</CardTitle>
                </CardHeader>
              </Card>
              <Card>
                <CardHeader className="p-4 pb-1">
                  <CardDescription className="text-xs">Media Shared</CardDescription>
                  <CardTitle className="text-xl">{overview.media_messages}</CardTitle>
                </CardHeader>
              </Card>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard
              title="Messages by Participant"
              description="Total messages sent per participant"
              exportFilename="messages-by-participant.png"
            >
              <MessagesByParticipantBarChart
                data={participantsQuery.data?.data.participants ?? []}
              />
            </ChartCard>

            <ChartCard
              title="Messages Over Time"
              description="Daily message activity trend"
              exportFilename="messages-over-time.png"
            >
              <MessagesOverTimeLineChart
                data={activityQuery.data?.data.daily ?? []}
              />
            </ChartCard>

            <ChartCard
              title="Hourly Activity"
              description="Message distribution across 24 hours"
              exportFilename="hourly-activity.png"
            >
              <HourlyActivityBarChart
                data={activityQuery.data?.data.hourly ?? []}
              />
            </ChartCard>

            <ChartCard
              title="Sentiment Distribution"
              description="Automated VADER estimate (Positive / Neutral / Negative)"
              exportFilename="sentiment-distribution.png"
            >
              <SentimentDonutChart
                data={sentimentQuery.data?.data.distribution ?? []}
              />
            </ChartCard>
          </div>
        </>
      )}
    </div>
  );
}
