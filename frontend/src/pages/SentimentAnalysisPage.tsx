import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, HeartHandshake, Smile } from "lucide-react";
import { listConversations } from "@/services/conversations";
import { fetchAnalyticsModule } from "@/services/analysis";
import {
  AnalyticsFilterBar,
  type DashboardFilterState,
} from "@/components/AnalyticsFilterBar";
import { ChartCard } from "@/charts/ChartCard";
import {
  SentimentDonutChart,
  SentimentOverTimeAreaChart,
} from "@/charts/ConversationCharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface SentimentData {
  model_used: string;
  total_analyzed_messages: number;
  distribution: Array<{ sentiment: string; count: number; percentage: number }>;
  by_participant: Array<{
    participant: string;
    total_analyzed: number;
    positive: number;
    neutral: number;
    negative: number;
    positive_percent: number;
    neutral_percent: number;
    negative_percent: number;
    average_compound: number;
  }>;
  over_time: Array<{
    date: string;
    positive: number;
    neutral: number;
    negative: number;
  }>;
  limitations_notice: string;
  emotion_summary?: {
    total_text_messages: number;
    messages_with_detected_emotion: number;
    distribution: Array<{ emotion: string; count: number; percentage_of_text_messages: number }>;
  };
}

interface ParticipantsData {
  participants: Array<{ participant: string }>;
}

interface CategoriesData {
  categories: Array<{ category: string }>;
}

export function SentimentAnalysisPage() {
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

  const sentimentQuery = useQuery({
    queryKey: ["analysis-sentiment", cid, apiFilters],
    queryFn: () => fetchAnalyticsModule<SentimentData>(cid, "sentiment", apiFilters),
    enabled: Boolean(cid),
  });

  const sentiment = sentimentQuery.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">
          Sentiment & Emotion Analysis
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Interactive sentiment distribution, area trends over time, participant comparisons, and 8-emotion signals.
        </p>
      </div>

      {!cid ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              Upload a WhatsApp conversation first to inspect sentiment and emotion trends.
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

          {sentimentQuery.isLoading ? (
            <p className="text-sm text-slate-400">Computing sentiment & emotion estimates...</p>
          ) : sentiment ? (
            <>
              <div className="rounded-xl border border-[#F59E0B]/35 bg-[#F59E0B]/10 p-3.5 text-xs text-[#FDE68A] flex items-start gap-2.5">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{sentiment.limitations_notice}</span>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <ChartCard
                  title="Sentiment Distribution"
                  description="Share of Positive, Neutral, and Negative text messages"
                  exportFilename="sentiment-donut.png"
                >
                  <SentimentDonutChart data={sentiment.distribution} />
                </ChartCard>

                <ChartCard
                  title="Sentiment Over Time"
                  description="Daily stacked sentiment area chart"
                  exportFilename="sentiment-over-time.png"
                >
                  <SentimentOverTimeAreaChart data={sentiment.over_time} />
                </ChartCard>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-base">
                      <Smile className="h-4 w-4 text-[#21B8FF]" />
                      Sentiment by Participant
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="text-slate-400 border-b border-slate-800">
                        <tr>
                          <th className="py-2 pr-3">Participant</th>
                          <th className="py-2 pr-3">Positive</th>
                          <th className="py-2 pr-3">Neutral</th>
                          <th className="py-2 pr-3">Negative</th>
                          <th className="py-2">Avg Compound</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/70">
                        {sentiment.by_participant.map((p) => (
                          <tr key={p.participant}>
                            <td className="py-2 pr-3 font-medium text-white">{p.participant}</td>
                            <td className="py-2 pr-3 text-[#4ADE80]">{p.positive_percent}%</td>
                            <td className="py-2 pr-3 text-slate-300">{p.neutral_percent}%</td>
                            <td className="py-2 pr-3 text-[#F87171]">{p.negative_percent}%</td>
                            <td className="py-2 font-mono text-slate-300">{p.average_compound}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-base">
                      <HeartHandshake className="h-4 w-4 text-[#7C5CFC]" />
                      Estimated Emotion Signals
                    </CardTitle>
                    <CardDescription>
                      {sentiment.emotion_summary?.messages_with_detected_emotion ?? 0} of{" "}
                      {sentiment.emotion_summary?.total_text_messages ?? 0} text messages showed lexical emotion cues
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="grid grid-cols-2 gap-2.5">
                    {(sentiment.emotion_summary?.distribution ?? []).map((em) => (
                      <div
                        key={em.emotion}
                        className="rounded-xl border border-slate-800 bg-[#080D1B]/70 px-3 py-2 flex items-center justify-between text-xs"
                      >
                        <span className="text-slate-200">{em.emotion}</span>
                        <Badge variant="default">{em.count}</Badge>
                      </div>
                    ))}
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
