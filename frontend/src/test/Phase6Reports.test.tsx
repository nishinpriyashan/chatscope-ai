import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { ReportsPage } from "@/pages/ReportsPage";
import * as convService from "@/services/conversations";
import * as reportService from "@/services/reports";

vi.mock("@/services/conversations", () => ({
  listConversations: vi.fn(),
  uploadConversation: vi.fn(),
  importSampleConversation: vi.fn(),
  getConversationDetail: vi.fn(),
  deleteConversation: vi.fn(),
}));

vi.mock("@/services/reports", async () => {
  const actual = await vi.importActual<typeof reportService>("@/services/reports");
  return {
    ...actual,
    generateReport: vi.fn(),
    listReports: vi.fn(),
    downloadReportFile: vi.fn(),
  };
});

describe("Phase 6 ReportsPage", () => {
  it("generates a CSV report and lists downloadable artifacts", async () => {
    vi.mocked(convService.listConversations).mockResolvedValue({
      items: [
        {
          id: "c-600",
          title: "Capstone Chat",
          original_filename: "sample_group_ios.txt",
          encoding: "utf-8",
          detected_format: "ios_bracketed",
          parser_confidence: 1.0,
          uploaded_at: "2026-12-04T06:00:00Z",
          first_message_at: null,
          last_message_at: null,
          total_messages: 9,
          participant_count: 4,
          processing_status: "analyzed",
        },
      ],
      total: 1,
      page: 1,
      page_size: 50,
    });

    vi.mocked(reportService.listReports).mockResolvedValue({
      conversation_id: "c-600",
      items: [
        {
          id: "rep-12345678",
          conversation_id: "c-600",
          report_type: "pdf",
          generated_at: "2026-12-04T06:30:00Z",
        },
      ],
    });

    vi.mocked(reportService.generateReport).mockResolvedValue({
      id: "rep-99999999",
      conversation_id: "c-600",
      report_type: "csv",
      generated_at: "2026-12-04T06:35:00Z",
    });

    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Routes>
            <Route path="*" element={<ReportsPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText(/chatscope-report-rep-1234.pdf/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^CSV$/i }));
    fireEvent.click(screen.getByRole("button", { name: /Generate CSV Report/i }));

    await waitFor(() => {
      expect(reportService.generateReport).toHaveBeenCalledWith(
        "c-600",
        "csv",
        undefined
      );
    });
  });
});
