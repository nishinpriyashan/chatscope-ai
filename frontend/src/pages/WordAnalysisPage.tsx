import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { HelpCircle, Type } from "lucide-react";
import { listConversations } from "@/services/conversations";
import { fetchAnalyticsModule } from "@/services/analysis";
import { ChartCard } from "@/charts/ChartCard";
import { TopEmojisBarChart } from "@/charts/ConversationCharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface WordsData {
  total_meaningful_words: number;
  unique_meaningful_words: number;
  custom_stopwords_applied: string[];
  top_words: Array<{ word: string; count: number }>;
  top_phrases: Array<{ phrase: string; count: number }>;
  repeated_expressions: Array<{ expression: string; count: number }>;
  common_questions: Array<{ question: string; count: number }>;
  word_cloud_image: string | null;
  participant_word_clouds: Record<string, string | null>;
}

interface EmojisData {
  total_emojis: number;
  unique_emojis: number;
  top_emojis: Array<{ emoji: string; count: number }>;
  by_participant: Array<{
    participant: string;
    total_emojis: number;
    unique_emojis: number;
    top_emojis: Array<{ emoji: string; count: number }>;
  }>;
}

export function WordAnalysisPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [stopwordInput, setStopwordInput] = useState("");
  const [appliedStopwords, setAppliedStopwords] = useState("");
  const [cloudParticipant, setCloudParticipant] = useState("overall");

  const conversationsQuery = useQuery({
    queryKey: ["conversations", 1, ""],
    queryFn: () => listConversations(1, 50),
  });
  const conversations = conversationsQuery.data?.items ?? [];
  const selectedId = searchParams.get("conversationId") || conversations[0]?.id || "";

  const wordsQuery = useQuery({
    queryKey: ["analysis-words", selectedId, appliedStopwords],
    queryFn: () =>
      fetchAnalyticsModule<WordsData>(selectedId, "words", {
        customStopwords: appliedStopwords || undefined,
      }),
    enabled: Boolean(selectedId),
  });

  const emojisQuery = useQuery({
    queryKey: ["analysis-emojis", selectedId],
    queryFn: () => fetchAnalyticsModule<EmojisData>(selectedId, "emojis"),
    enabled: Boolean(selectedId),
  });

  const words = wordsQuery.data?.data;
  const emojis = emojisQuery.data?.data;

  const participantNames = Object.keys(words?.participant_word_clouds ?? {});
  const activeCloudSrc =
    cloudParticipant === "overall"
      ? words?.word_cloud_image ?? null
      : words?.participant_word_clouds?.[cloudParticipant] ?? null;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Word & Emoji Analysis
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Stopword-filtered vocabulary, n-gram phrases, participant word clouds, and interactive emoji charts.
          </p>
        </div>

        {conversations.length > 0 && (
          <select
            aria-label="Select conversation"
            value={selectedId}
            onChange={(e) => {
              setCloudParticipant("overall");
              setSearchParams({ conversationId: e.target.value });
            }}
            className="rounded-xl bg-[#10182B] border border-slate-700/70 px-3 py-2 text-sm text-white"
          >
            {conversations.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
        )}
      </div>

      {!selectedId ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              Upload a WhatsApp conversation first to inspect word and emoji usage.
            </p>
            <Link to="/upload">
              <Button size="sm">Upload Conversation</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Custom Excluded Stopwords</CardTitle>
              <CardDescription>
                Common English stopwords are automatically removed. Add comma-separated custom words to exclude.
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col sm:flex-row gap-3">
              <input
                type="text"
                value={stopwordInput}
                onChange={(e) => setStopwordInput(e.target.value)}
                placeholder="e.g., machan, eka, bro"
                className="flex-1 rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2 text-sm text-white"
              />
              <Button size="sm" onClick={() => setAppliedStopwords(stopwordInput)}>
                Apply Exclusions
              </Button>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {words && (
              <ChartCard
                title={`Word Cloud (${words.unique_meaningful_words} unique terms)`}
                description="Switch between overall and participant-specific word clouds"
                exportFilename={`wordcloud-${cloudParticipant}.png`}
                imageUrl={activeCloudSrc}
              >
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      aria-label="Word cloud scope"
                      value={cloudParticipant}
                      onChange={(e) => setCloudParticipant(e.target.value)}
                      className="rounded-xl bg-[#080D1B] border border-slate-700/70 px-3 py-1.5 text-xs text-white"
                    >
                      <option value="overall">Overall Conversation</option>
                      {participantNames.map((name) => (
                        <option key={name} value={name}>
                          {name}
                        </option>
                      ))}
                    </select>
                  </div>
                  {activeCloudSrc ? (
                    <img
                      src={activeCloudSrc}
                      alt="Conversation Word Cloud"
                      className="w-full rounded-xl border border-slate-800"
                    />
                  ) : (
                    <p className="text-xs text-slate-500 py-10 text-center">
                      Not enough words to render word cloud.
                    </p>
                  )}
                </div>
              </ChartCard>
            )}

            <ChartCard
              title={`Top Emojis (${emojis?.total_emojis ?? 0} total)`}
              description="Most frequently used emojis across the conversation"
              exportFilename="top-emojis.png"
            >
              <TopEmojisBarChart data={emojis?.top_emojis ?? []} />
            </ChartCard>
          </div>

          {words && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Type className="h-4 w-4 text-[#7C5CFC]" />
                    Top Meaningful Words & Phrases
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex flex-wrap gap-2">
                    {words.top_words.slice(0, 20).map((w) => (
                      <Badge key={w.word} variant="secondary">
                        {w.word} ({w.count})
                      </Badge>
                    ))}
                  </div>
                  {words.top_phrases.length > 0 && (
                    <div className="space-y-1.5 pt-2">
                      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Frequent N-Gram Phrases
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {words.top_phrases.slice(0, 10).map((p) => (
                          <Badge key={p.phrase} variant="neutral">
                            {p.phrase} ({p.count})
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Common Questions</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {words.common_questions.length === 0 ? (
                    <p className="text-xs text-slate-500">No question messages detected.</p>
                  ) : (
                    words.common_questions.slice(0, 6).map((q) => (
                      <div
                        key={q.question}
                        className="rounded-xl border border-slate-800 bg-[#080D1B]/70 px-3 py-2 text-xs text-slate-300 flex items-start gap-2"
                      >
                        <HelpCircle className="h-3.5 w-3.5 text-[#21B8FF] shrink-0 mt-0.5" />
                        <span>{q.question}</span>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>
          )}
        </>
      )}
    </div>
  );
}
