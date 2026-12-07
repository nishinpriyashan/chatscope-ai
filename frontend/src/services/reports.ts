import { apiClient } from "@/services/api";

export type ReportFormat = "pdf" | "csv" | "xlsx";

export interface ReportSummary {
  id: string;
  conversation_id: string;
  report_type: ReportFormat | string;
  generated_at: string;
}

export interface ReportListResponse {
  conversation_id: string;
  items: ReportSummary[];
}

export const PDF_SECTION_OPTIONS = [
  { id: "cover_page", label: "Cover Page" },
  { id: "conversation_overview", label: "Conversation Overview" },
  { id: "general_statistics", label: "General Statistics" },
  { id: "participant_comparison", label: "Participant Comparison" },
  { id: "activity_charts", label: "Message Activity Charts" },
  { id: "sentiment_analysis", label: "Sentiment Analysis" },
  { id: "emoji_analysis", label: "Emoji Analysis" },
  { id: "response_time_analysis", label: "Response Time Analysis" },
  { id: "ai_summary", label: "AI-Generated Summary" },
  { id: "methodology_and_limitations", label: "Methodology & Limitations" },
] as const;

export async function generateReport(
  conversationId: string,
  reportType: ReportFormat,
  sections?: string[],
  inactivityMinutes = 60
): Promise<ReportSummary> {
  const { data } = await apiClient.post<ReportSummary>(
    `/api/v1/reports/${conversationId}/generate`,
    {
      report_type: reportType,
      ...(reportType === "pdf" && sections ? { sections } : {}),
      inactivity_minutes: inactivityMinutes,
    },
    { timeout: 300000 }
  );
  return data;
}

export async function listReports(conversationId: string): Promise<ReportListResponse> {
  const { data } = await apiClient.get<ReportListResponse>(
    `/api/v1/reports/${conversationId}`
  );
  return data;
}

export async function downloadReportFile(
  reportId: string,
  reportType: string
): Promise<void> {
  const response = await apiClient.get(`/api/v1/reports/${reportId}/download`, {
    responseType: "blob",
  });
  const blobUrl = URL.createObjectURL(response.data as Blob);
  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = `chatscope-report-${reportId.slice(0, 8)}.${reportType}`;
  link.click();
  URL.revokeObjectURL(blobUrl);
}
