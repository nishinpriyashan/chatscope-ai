import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  CircleDashed,
  Database,
  FileCode2,
  MessageSquare,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";
import { fetchHealth, fetchSystemCapabilities } from "@/services/api";
import { listConversations } from "@/services/conversations";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export function DashboardPage() {
  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: fetchHealth,
    retry: 1,
  });

  const capabilitiesQuery = useQuery({
    queryKey: ["system-capabilities"],
    queryFn: fetchSystemCapabilities,
    retry: 1,
  });

  const conversationsQuery = useQuery({
    queryKey: ["dashboard-recent-conversations"],
    queryFn: () => listConversations(1, 4),
    retry: 1,
  });

  const health = healthQuery.data;
  const capabilities = capabilitiesQuery.data;
  const recentConversations = conversationsQuery.data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            ChatScope AI Workspace
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Live backend telemetry, recent analyzed chats, and modular platform readiness.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link to="/upload">
            <Button>
              <UploadCloud className="h-4 w-4" />
              Upload Conversation
            </Button>
          </Link>
        </div>
      </div>

      {/* Live System Telemetry Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <Card>
          <CardHeader className="pb-3">
            <CardDescription>Backend Service</CardDescription>
            <CardTitle className="flex items-center justify-between">
              <span>{health ? health.app_name : "ChatScope AI"}</span>
              <Badge variant={health?.status === "ok" ? "success" : "warning"}>
                {healthQuery.isLoading
                  ? "Connecting..."
                  : health?.status === "ok"
                    ? "Healthy"
                    : "Unreachable"}
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-slate-400 space-y-1">
            <p>API Version: {health?.version ?? "—"}</p>
            <p>Environment: {health?.environment ?? "—"}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardDescription>Database Engine</CardDescription>
            <CardTitle className="flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Database className="h-4 w-4 text-[#21B8FF]" />
                {health?.database_dialect?.toUpperCase() ?? "Disconnected"}
              </span>
              <Badge variant={health?.database_connected ? "success" : "danger"}>
                {health?.database_connected ? "Connected" : "Offline"}
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-slate-400 space-y-1">
            <p>ORM: SQLAlchemy 2.0 + Alembic</p>
            <p>Stored Conversations: {conversationsQuery.data?.total ?? 0}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardDescription>Privacy & Upload Guardrails</CardDescription>
            <CardTitle className="flex items-center justify-between">
              <span className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-[#22C55E]" />
                Local-First Mode
              </span>
              <Badge variant="secondary">
                Max {capabilities?.max_upload_size_mb ?? 25} MB
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-slate-400 space-y-1">
            <p>
              External AI:{" "}
              {capabilities?.external_ai_enabled ? "Enabled (Opt-in)" : "Disabled by default"}
            </p>
            <p>Supported: {capabilities?.supported_formats.join(", ") ?? ".txt (UTF-8, UTF-16)"}</p>
          </CardContent>
        </Card>
      </div>

      {/* Recent Conversations Quick Jump */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <MessageSquare className="h-4 w-4 text-[#21B8FF]" />
              Recent Conversations
            </CardTitle>
            <CardDescription>
              Open any parsed conversation directly in the interactive analytics dashboard
            </CardDescription>
          </div>
          <Link to="/history">
            <Button variant="ghost" size="sm">
              View All
              <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </CardHeader>
        <CardContent>
          {recentConversations.length === 0 ? (
            <p className="text-sm text-slate-400">
              No conversations uploaded yet. Use{" "}
              <Link to="/upload" className="text-[#21B8FF] underline">
                Upload Conversation
              </Link>{" "}
              to parse a WhatsApp export or test with synthetic samples.
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {recentConversations.map((c) => (
                <div
                  key={c.id}
                  className="rounded-xl border border-slate-800 bg-[#0B1224]/70 p-3.5 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-white truncate">{c.title}</p>
                    <p className="text-xs text-slate-400">
                      {c.total_messages} msgs • {c.participant_count} participants
                    </p>
                  </div>
                  <Link to={`/analysis/overview?conversationId=${c.id}`}>
                    <Button variant="secondary" size="sm">
                      <BarChart3 className="h-3.5 w-3.5" />
                      Analyze
                    </Button>
                  </Link>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Live Phase Roadmap Status */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileCode2 className="h-5 w-5 text-[#7C5CFC]" />
            Platform Build Readiness
          </CardTitle>
          <CardDescription>
            Live status reported by <code className="text-slate-300">/api/v1/system/capabilities</code>
          </CardDescription>
        </CardHeader>
        <CardContent>
          {capabilitiesQuery.isError ? (
            <p className="text-sm text-[#F59E0B]">
              Unable to reach backend API. Start FastAPI on port 8000 to view live capabilities.
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {(capabilities?.phases ?? []).map((item) => {
                const done = item.status === "completed";
                return (
                  <div
                    key={item.phase}
                    className="flex items-center justify-between rounded-xl border border-slate-800/80 bg-[#0B1224]/70 px-4 py-3"
                  >
                    <div className="flex items-center gap-3">
                      {done ? (
                        <CheckCircle2 className="h-4 w-4 text-[#22C55E]" />
                      ) : (
                        <CircleDashed className="h-4 w-4 text-slate-500" />
                      )}
                      <div>
                        <p className="text-xs text-slate-500">Phase {item.phase}</p>
                        <p className="text-sm font-medium text-slate-200">{item.name}</p>
                      </div>
                    </div>
                    <Badge variant={done ? "success" : "neutral"}>{item.status}</Badge>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
