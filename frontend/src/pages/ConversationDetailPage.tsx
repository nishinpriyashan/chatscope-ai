import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, BarChart3, Trash2, Users } from "lucide-react";
import { deleteConversation, getConversationDetail } from "@/services/conversations";
import { processConversationAnalytics } from "@/services/analysis";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export function ConversationDetailPage() {
  const { conversationId = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);

  const detailQuery = useQuery({
    queryKey: ["conversation-detail", conversationId, page],
    queryFn: () => getConversationDetail(conversationId, page, 50),
    enabled: Boolean(conversationId),
  });

  const processMutation = useMutation({
    mutationFn: () => processConversationAnalytics(conversationId, 60),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation-detail", conversationId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteConversation(conversationId),
    onSuccess: () => navigate("/history"),
  });

  if (detailQuery.isLoading) {
    return <p className="text-sm text-slate-400">Loading conversation...</p>;
  }

  if (detailQuery.isError || !detailQuery.data) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-[#EF4444]">
          Conversation not found or unavailable.
        </p>
        <Link to="/history">
          <Button variant="secondary" size="sm">
            Back to History
          </Button>
        </Link>
      </div>
    );
  }

  const { conversation, participants, messages, total_messages, page_size } =
    detailQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <Link
            to="/history"
            className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white mb-2"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Analysis History
          </Link>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            {conversation.title}
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            {conversation.original_filename} • {conversation.encoding} •{" "}
            {conversation.detected_format} • Confidence{" "}
            {conversation.parser_confidence !== null
              ? `${Math.round(conversation.parser_confidence * 100)}%`
              : "—"}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            size="sm"
            disabled={processMutation.isPending}
            onClick={() => processMutation.mutate()}
          >
            <BarChart3 className="h-4 w-4" />
            {processMutation.isPending ? "Processing..." : "Run Analytics"}
          </Button>
          <Link to={`/analysis/messages?conversationId=${conversation.id}`}>
            <Button variant="secondary" size="sm">
              Categories & Latency
            </Button>
          </Link>
          <Button
            variant="danger"
            size="sm"
            disabled={deleteMutation.isPending}
            onClick={() => deleteMutation.mutate()}
          >
            <Trash2 className="h-4 w-4" />
            Delete Conversation
          </Button>
        </div>
      </div>

      {/* Participants Strip */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-sm flex items-center gap-2">
            <Users className="h-4 w-4 text-[#21B8FF]" />
            Extracted Participants ({participants.length})
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2.5">
          {participants.map((p) => (
            <div
              key={p.display_name}
              className="rounded-xl border border-slate-800 bg-[#080D1B]/70 px-3.5 py-2 text-xs"
            >
              <span className="font-semibold text-white">{p.display_name}</span>
              <span className="text-slate-400 ml-2">
                {p.total_messages} msgs • {p.total_words} words
              </span>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Normalized Messages */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Normalized Messages ({total_messages})
          </CardTitle>
          <CardDescription>
            Showing page {page} of {Math.max(1, Math.ceil(total_messages / page_size))}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`rounded-xl border p-3.5 text-sm ${
                msg.is_system_message
                  ? "border-slate-800/80 bg-[#080D1B]/50 text-slate-400"
                  : "border-slate-800 bg-[#0B1224]/80 text-slate-200"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-[#21B8FF]">
                    {msg.participant ?? "System Notification"}
                  </span>
                  <Badge
                    variant={
                      msg.is_system_message
                        ? "neutral"
                        : msg.message_type === "media"
                          ? "secondary"
                          : "default"
                    }
                  >
                    {msg.message_type}
                  </Badge>
                </div>
                <span className="text-[11px] font-mono text-slate-500">
                  {msg.timestamp ?? "No timestamp"}
                </span>
              </div>
              <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                {msg.message}
              </p>
            </div>
          ))}

          {total_messages > page_size && (
            <div className="flex items-center justify-end gap-2 pt-3">
              <Button
                variant="secondary"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={page * page_size >= total_messages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
