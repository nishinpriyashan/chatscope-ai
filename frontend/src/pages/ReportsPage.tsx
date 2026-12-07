import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileSpreadsheet, FileText, Loader2 } from "lucide-react";
import { listConversations } from "@/services/conversations";
import {
  downloadReportFile,
  generateReport,
  listReports,
  PDF_SECTION_OPTIONS,
  type ReportFormat,
} from "@/services/reports";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export function ReportsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const conversationsQuery = useQuery({
    queryKey: ["conversations", 1, ""],
    queryFn: () => listConversations(1, 50),
  });
  const conversations = useMemo(
    () => conversationsQuery.data?.items ?? [],
    [conversationsQuery.data]
  );

  const [selectedId, setSelectedId] = useState(searchParams.get("conversationId") || "");
  const [format, setFormat] = useState<ReportFormat>("pdf");
  const [selectedSections, setSelectedSections] = useState<string[]>(
    PDF_SECTION_OPTIONS.map((s) => s.id)
  );

  useEffect(() => {
    if (!selectedId && conversations.length > 0) {
      setSelectedId(conversations[0].id);
    }
  }, [conversations, selectedId]);

  const reportsQuery = useQuery({
    queryKey: ["reports-list", selectedId],
    queryFn: () => listReports(selectedId),
    enabled: Boolean(selectedId),
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      generateReport(
        selectedId,
        format,
        format === "pdf" ? selectedSections : undefined
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["reports-list", selectedId] });
    },
  });

  const toggleSection = (sectionId: string) => {
    setSelectedSections((prev) =>
      prev.includes(sectionId)
        ? prev.filter((id) => id !== sectionId)
        : [...prev, sectionId]
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Reports & Exports
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Generate customizable PDF reports, UTF-8 CSV data, or multi-sheet Excel workbooks.
          </p>
        </div>

        {conversations.length > 0 && (
          <select
            aria-label="Select conversation"
            value={selectedId}
            onChange={(e) => {
              setSelectedId(e.target.value);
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
              Upload a WhatsApp conversation first to generate downloadable reports.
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
              <CardTitle className="flex items-center gap-2 text-base">
                <FileSpreadsheet className="h-4 w-4 text-[#21B8FF]" />
                Configure Report Export
              </CardTitle>
              <CardDescription>
                Choose output format and (for PDF) which sections to include
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="flex flex-wrap gap-2">
                {(["pdf", "csv", "xlsx"] as const).map((fmt) => (
                  <button
                    key={fmt}
                    type="button"
                    onClick={() => setFormat(fmt)}
                    className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors uppercase ${
                      format === fmt
                        ? "bg-[#7C5CFC] text-white border-[#7C5CFC]"
                        : "bg-[#080D1B] text-slate-300 border-slate-800 hover:border-slate-600"
                    }`}
                  >
                    {fmt === "xlsx" ? "Excel (.xlsx)" : fmt.toUpperCase()}
                  </button>
                ))}
              </div>

              {format === "pdf" && (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-medium text-slate-300">
                      Included PDF Sections ({selectedSections.length}/{PDF_SECTION_OPTIONS.length})
                    </p>
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() =>
                          setSelectedSections(PDF_SECTION_OPTIONS.map((s) => s.id))
                        }
                      >
                        Select All
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => setSelectedSections(["conversation_overview"])}
                      >
                        Minimal
                      </Button>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                    {PDF_SECTION_OPTIONS.map((sec) => (
                      <label
                        key={sec.id}
                        className="flex items-center gap-2.5 rounded-xl border border-slate-800 bg-[#080D1B]/70 px-3 py-2 text-xs text-slate-200 cursor-pointer"
                      >
                        <input
                          type="checkbox"
                          checked={selectedSections.includes(sec.id)}
                          onChange={() => toggleSection(sec.id)}
                          className="accent-[#7C5CFC]"
                        />
                        <span>{sec.label}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}

              <Button
                disabled={
                  generateMutation.isPending ||
                  (format === "pdf" && selectedSections.length === 0)
                }
                onClick={() => generateMutation.mutate()}
              >
                {generateMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <FileText className="h-4 w-4" />
                )}
                {generateMutation.isPending
                  ? "Generating Report..."
                  : `Generate ${format.toUpperCase()} Report`}
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Generated Reports</CardTitle>
              <CardDescription>
                Download previously generated artifacts for this conversation
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {reportsQuery.isLoading ? (
                <p className="text-xs text-slate-400">Loading report history...</p>
              ) : (reportsQuery.data?.items.length ?? 0) === 0 ? (
                <p className="text-xs text-slate-500">
                  No reports generated yet for this conversation.
                </p>
              ) : (
                reportsQuery.data?.items.map((rep) => (
                  <div
                    key={rep.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#080D1B]/70 px-4 py-3"
                  >
                    <div className="flex items-center gap-3">
                      <Badge variant="secondary">{rep.report_type.toUpperCase()}</Badge>
                      <div className="text-xs">
                        <p className="font-medium text-white">
                          chatscope-report-{rep.id.slice(0, 8)}.{rep.report_type}
                        </p>
                        <p className="text-slate-400">
                          {new Date(rep.generated_at).toLocaleString()}
                        </p>
                      </div>
                    </div>

                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => downloadReportFile(rep.id, rep.report_type)}
                    >
                      <Download className="h-3.5 w-3.5" />
                      Download
                    </Button>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
