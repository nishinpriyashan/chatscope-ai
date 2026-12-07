import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { MessageSquare, Tags } from "lucide-react";
import { listConversations } from "@/services/conversations";
import { fetchAnalyticsModule } from "@/services/analysis";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface CategoryItem {
  category: string;
  count: number;
  percentage_of_text_messages: number;
}

interface CategoriesData {
  total_classified_messages: number;
  categories: CategoryItem[];
  methodology: string;
}

interface ResponseTimesData {
  inactivity_threshold_minutes: number;
  total_replies_analyzed: number;
  average_response_seconds: number | null;
  median_response_seconds: number | null;
  fastest_response_seconds: number | null;
  slowest_response_seconds: number | null;
  comparison: Array<{
    participant: string;
    reply_count: number;
    average_response_seconds: number | null;
    median_response_seconds: number | null;
    response_rate_percent: number;
  }>;
  methodology: string;
}

function formatSeconds(sec: number | null | undefined): string {
  if (sec === null || sec === undefined) return "—";
  if (sec < 60) return `${sec.toFixed(1)}s`;
  if (sec < 3600) return `${(sec / 60).toFixed(1)}m`;
  return `${(sec / 3600).toFixed(2)}h`;
}

export function MessageAnalyticsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [inactivityMinutes, setInactivityMinutes] = useState(60);

  const conversationsQuery = useQuery({
    queryKey: ["conversations", 1, ""],
    queryFn: () => listConversations(1, 50),
  });

  const conversations = conversationsQuery.data?.items ?? [];
  const selectedId = searchParams.get("conversationId") || conversations[0]?.id || "";

  const categoriesQuery = useQuery({
    queryKey: ["analysis-categories", selectedId],
    queryFn: () => fetchAnalyticsModule<CategoriesData>(selectedId, "categories"),
    enabled: Boolean(selectedId),
  });

  const responseQuery = useQuery({
    queryKey: ["analysis-response-times", selectedId, inactivityMinutes],
    queryFn: () =>
      fetchAnalyticsModule<ResponseTimesData>(selectedId, "response-times", {
        inactivityMinutes,
      }),
    enabled: Boolean(selectedId),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Message Categories & Response Latency
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Transparent rule-based classification and configurable cross-participant reply latency.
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

          <select
            aria-label="Inactivity window"
            value={inactivityMinutes}
            onChange={(e) => setInactivityMinutes(Number(e.target.value))}
            className="rounded-xl bg-[#10182B] border border-slate-700/70 px-3 py-2 text-sm text-white"
          >
            <option value={30}>30 min window</option>
            <option value={60}>1 hour window</option>
            <option value={1440}>24 hour window</option>
          </select>
        </div>
      </div>

      {!selectedId ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              Upload a WhatsApp conversation first to inspect message categories and response times.
            </p>
            <Link to="/upload">
              <Button size="sm">Upload Conversation</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Tags className="h-5 w-5 text-[#7C5CFC]" />
                Multi-Label Message Categories
              </CardTitle>
              <CardDescription>
                {categoriesQuery.data?.data.methodology ?? "Loading category rules..."}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {categoriesQuery.isLoading ? (
                <p className="text-sm text-slate-400">Computing categories...</p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {(categoriesQuery.data?.data.categories ?? []).map((cat) => (
                    <div
                      key={cat.category}
                      className="rounded-xl border border-slate-800 bg-[#080D1B]/70 px-4 py-3 flex items-center justify-between"
                    >
                      <div>
                        <p className="text-sm font-medium text-white">{cat.category}</p>
                        <p className="text-xs text-slate-400">
                          {cat.percentage_of_text_messages}% of text messages
                        </p>
                      </div>
                      <Badge variant="default">{cat.count}</Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <MessageSquare className="h-5 w-5 text-[#21B8FF]" />
                Response Time Summary ({inactivityMinutes} min threshold)
              </CardTitle>
              <CardDescription>
                {responseQuery.data?.data.methodology ?? "Computing response times..."}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {responseQuery.data && (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                    <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                      <p className="text-slate-400">Replies Analyzed</p>
                      <p className="text-lg font-semibold text-white mt-0.5">
                        {responseQuery.data.data.total_replies_analyzed}
                      </p>
                    </div>
                    <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                      <p className="text-slate-400">Average Latency</p>
                      <p className="text-lg font-semibold text-white mt-0.5">
                        {formatSeconds(responseQuery.data.data.average_response_seconds)}
                      </p>
                    </div>
                    <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                      <p className="text-slate-400">Median Latency</p>
                      <p className="text-lg font-semibold text-white mt-0.5">
                        {formatSeconds(responseQuery.data.data.median_response_seconds)}
                      </p>
                    </div>
                    <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                      <p className="text-slate-400">Fastest Reply</p>
                      <p className="text-lg font-semibold text-white mt-0.5">
                        {formatSeconds(responseQuery.data.data.fastest_response_seconds)}
                      </p>
                    </div>
                  </div>

                  <div className="overflow-x-auto rounded-xl border border-slate-800">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-[#080D1B] text-slate-400 border-b border-slate-800">
                        <tr>
                          <th className="px-3 py-2.5">Participant</th>
                          <th className="px-3 py-2.5">Replies</th>
                          <th className="px-3 py-2.5">Avg Delay</th>
                          <th className="px-3 py-2.5">Median Delay</th>
                          <th className="px-3 py-2.5">Response Rate</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/70">
                        {responseQuery.data.data.comparison.map((row) => (
                          <tr key={row.participant}>
                            <td className="px-3 py-2 font-medium text-white">
                              {row.participant}
                            </td>
                            <td className="px-3 py-2 text-slate-300">{row.reply_count}</td>
                            <td className="px-3 py-2 text-slate-300">
                              {formatSeconds(row.average_response_seconds)}
                            </td>
                            <td className="px-3 py-2 text-slate-300">
                              {formatSeconds(row.median_response_seconds)}
                            </td>
                            <td className="px-3 py-2">
                              <Badge variant="secondary">{row.response_rate_percent}%</Badge>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
