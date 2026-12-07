import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Cpu, ShieldAlert, Sparkles } from "lucide-react";
import { listConversations } from "@/services/conversations";
import { fetchAnalyticsModule } from "@/services/analysis";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface InsightsData {
  generation_mode: string;
  external_ai_status: string;
  ai_generated_label: string;
  summary: string;
  highlights: string[];
  topics: Array<{ topic: string; score: number }>;
  activity_changes: string[];
  repeated_expressions: Array<{ expression: string; count: number }>;
  data_minimization_note: string;
}

export function AIInsightsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [useExternalAi, setUseExternalAi] = useState(false);

  const conversationsQuery = useQuery({
    queryKey: ["conversations", 1, ""],
    queryFn: () => listConversations(1, 50),
  });
  const conversations = conversationsQuery.data?.items ?? [];
  const selectedId = searchParams.get("conversationId") || conversations[0]?.id || "";

  const insightsQuery = useQuery({
    queryKey: ["analysis-insights", selectedId, useExternalAi],
    queryFn: () =>
      fetchAnalyticsModule<InsightsData>(selectedId, "insights", {
        useExternalAi,
        provider: "auto",
      }),
    enabled: Boolean(selectedId),
  });

  const insights = insightsQuery.data?.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            AI Conversation Insights
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Metric-grounded narrative insights, TF-IDF topics, and optional consented external AI synthesis.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {conversations.length > 0 && (
            <select
              aria-label="Select conversation"
              value={selectedId}
              onChange={(e) => setSearchParams({ conversationId: e.target.value })}
              className="rounded-xl bg-[#10182B] border border-slate-700/70 px-3 py-2 text-sm text-white"
            >
              {conversations.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
            </select>
          )}
          <label className="flex items-center gap-2 text-xs text-slate-300 rounded-xl border border-slate-700/70 bg-[#10182B] px-3 py-2 cursor-pointer">
            <input
              type="checkbox"
              checked={useExternalAi}
              onChange={(e) => setUseExternalAi(e.target.checked)}
              className="accent-[#7C5CFC]"
            />
            Opt-in External AI Summary
          </label>
        </div>
      </div>

      {!selectedId ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              Upload a WhatsApp conversation first to generate insights and topics.
            </p>
            <Link to="/upload">
              <Button size="sm">Upload Conversation</Button>
            </Link>
          </CardContent>
        </Card>
      ) : insightsQuery.isLoading ? (
        <p className="text-sm text-slate-400">Extracting TF-IDF topics and insights...</p>
      ) : insights ? (
        <>
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-5 w-5 text-[#7C5CFC]" />
                  Executive Summary
                </CardTitle>
                <Badge variant="secondary">{insights.ai_generated_label}</Badge>
              </div>
              <CardDescription>{insights.data_minimization_note}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-slate-200 leading-relaxed">{insights.summary}</p>
              {insights.external_ai_status !== "disabled" && (
                <div className="rounded-xl border border-slate-800 bg-[#080D1B]/70 px-3.5 py-2 text-xs text-slate-400 flex items-center gap-2">
                  <ShieldAlert className="h-3.5 w-3.5 text-[#21B8FF]" />
                  External AI status: {insights.external_ai_status}
                </div>
              )}
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Cpu className="h-4 w-4 text-[#21B8FF]" />
                  TF-IDF Extracted Topics
                </CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                {insights.topics.length === 0 ? (
                  <p className="text-xs text-slate-500">Not enough text for topic extraction.</p>
                ) : (
                  insights.topics.map((t) => (
                    <Badge key={t.topic} variant="default">
                      {t.topic} ({t.score.toFixed(2)})
                    </Badge>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Notable Activity Shifts</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs text-slate-300">
                {insights.activity_changes.length === 0 ? (
                  <p className="text-slate-500">Not enough dated messages to compute shifts.</p>
                ) : (
                  insights.activity_changes.map((c) => <p key={c}>• {c}</p>)
                )}
              </CardContent>
            </Card>
          </div>
        </>
      ) : null}
    </div>
  );
}
