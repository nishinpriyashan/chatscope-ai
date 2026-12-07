import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Calendar,
  ExternalLink,
  MessageSquare,
  Search,
  Trash2,
  UploadCloud,
  Users,
} from "lucide-react";
import { deleteConversation, listConversations } from "@/services/conversations";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export function HistoryPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const conversationsQuery = useQuery({
    queryKey: ["conversations", page, search],
    queryFn: () => listConversations(page, 12, search),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => deleteConversation(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const data = conversationsQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Analysis History
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Inspect parsed conversations or permanently delete stored chat records.
          </p>
        </div>

        <Link to="/upload">
          <Button>
            <UploadCloud className="h-4 w-4" />
            Upload New Chat
          </Button>
        </Link>
      </div>

      <div className="relative max-w-md">
        <Search className="h-4 w-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          placeholder="Search conversations by title or filename..."
          className="w-full rounded-xl bg-[#10182B] border border-slate-700/70 pl-10 pr-4 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
        />
      </div>

      {conversationsQuery.isLoading ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-slate-400">
            Loading conversations...
          </CardContent>
        </Card>
      ) : conversationsQuery.isError ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-[#EF4444]">
            Failed to load conversations. Ensure the backend API is running.
          </CardContent>
        </Card>
      ) : data && data.items.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <p className="text-sm text-slate-400">
              No uploaded conversations found yet.
            </p>
            <Link to="/upload">
              <Button size="sm">Upload Your First WhatsApp Export</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {data?.items.map((conv) => (
            <Card key={conv.id} className="hover:border-[#7C5CFC]/40">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <CardTitle className="truncate">{conv.title}</CardTitle>
                    <CardDescription className="truncate text-xs mt-0.5">
                      {conv.original_filename}
                    </CardDescription>
                  </div>
                  <Badge variant="success">{conv.processing_status}</Badge>
                </div>
              </CardHeader>

              <CardContent className="space-y-4">
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <div className="rounded-lg bg-[#080D1B]/70 border border-slate-800 px-3 py-2">
                    <span className="text-slate-400 flex items-center gap-1">
                      <MessageSquare className="h-3 w-3" /> Messages
                    </span>
                    <p className="text-sm font-semibold text-white mt-0.5">
                      {conv.total_messages}
                    </p>
                  </div>
                  <div className="rounded-lg bg-[#080D1B]/70 border border-slate-800 px-3 py-2">
                    <span className="text-slate-400 flex items-center gap-1">
                      <Users className="h-3 w-3" /> People
                    </span>
                    <p className="text-sm font-semibold text-white mt-0.5">
                      {conv.participant_count}
                    </p>
                  </div>
                  <div className="rounded-lg bg-[#080D1B]/70 border border-slate-800 px-3 py-2">
                    <span className="text-slate-400">Confidence</span>
                    <p className="text-sm font-semibold text-white mt-0.5">
                      {conv.parser_confidence !== null
                        ? `${Math.round(conv.parser_confidence * 100)}%`
                        : "—"}
                    </p>
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span className="flex items-center gap-1.5">
                    <Calendar className="h-3.5 w-3.5" />
                    {conv.detected_format ?? "unknown"} • {conv.encoding ?? "utf-8"}
                  </span>
                </div>

                <div className="flex items-center justify-between gap-2 pt-1">
                  <Link to={`/conversations/${conv.id}`}>
                    <Button variant="secondary" size="sm">
                      <ExternalLink className="h-3.5 w-3.5" />
                      Inspect Messages
                    </Button>
                  </Link>
                  <Button
                    variant="danger"
                    size="sm"
                    disabled={deleteMutation.isPending}
                    onClick={() => deleteMutation.mutate(conv.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {data && data.total > data.page_size && (
        <div className="flex items-center justify-between pt-2">
          <p className="text-xs text-slate-400">
            Page {data.page} of {Math.ceil(data.total / data.page_size)} ({data.total} total)
          </p>
          <div className="flex gap-2">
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
              disabled={page * data.page_size >= data.total}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
