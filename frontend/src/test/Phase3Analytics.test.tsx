import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { MessageAnalyticsPage } from "@/pages/MessageAnalyticsPage";
import * as convService from "@/services/conversations";
import * as analysisService from "@/services/analysis";

vi.mock("@/services/conversations", () => ({
  listConversations: vi.fn(),
  uploadConversation: vi.fn(),
  importSampleConversation: vi.fn(),
  getConversationDetail: vi.fn(),
  deleteConversation: vi.fn(),
}));

vi.mock("@/services/analysis", () => ({
  processConversationAnalytics: vi.fn(),
  fetchAnalyticsModule: vi.fn(),
}));

describe("MessageAnalyticsPage", () => {
  it("renders categories and response times and updates window filter", async () => {
    vi.mocked(convService.listConversations).mockResolvedValue({
      items: [
        {
          id: "c-100",
          title: "1on1 Android",
          original_filename: "sample_1on1_android.txt",
          encoding: "utf-8",
          detected_format: "android_dash",
          parser_confidence: 1.0,
          uploaded_at: "2026-12-04T06:00:00Z",
          first_message_at: null,
          last_message_at: null,
          total_messages: 10,
          participant_count: 2,
          processing_status: "analyzed",
        },
      ],
      total: 1,
      page: 1,
      page_size: 50,
    });

    vi.mocked(analysisService.fetchAnalyticsModule).mockImplementation(
      async (_cid, mod) => {
        if (mod === "categories") {
          return {
            conversation_id: "c-100",
            analytics_type: "categories",
            filters_applied: {},
            data: {
              total_classified_messages: 8,
              categories: [
                { category: "Questions", count: 3, percentage_of_text_messages: 37.5 },
              ],
              methodology: "Rule-based matching.",
            },
          };
        }
        return {
          conversation_id: "c-100",
          analytics_type: "response_times",
          filters_applied: {},
          data: {
            inactivity_threshold_minutes: 60,
            total_replies_analyzed: 4,
            average_response_seconds: 150,
            median_response_seconds: 120,
            fastest_response_seconds: 60,
            slowest_response_seconds: 300,
            comparison: [
              {
                participant: "Maya Silva",
                reply_count: 2,
                average_response_seconds: 120,
                median_response_seconds: 120,
                response_rate_percent: 100,
              },
            ],
            methodology: "Cross-participant reply latency.",
          },
        };
      }
    );

    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Routes>
            <Route path="*" element={<MessageAnalyticsPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText("Questions")).toBeInTheDocument();
    expect(await screen.findByText("Maya Silva")).toBeInTheDocument();

    const select = screen.getByLabelText("Inactivity window");
    fireEvent.change(select, { target: { value: "30" } });

    await waitFor(() => {
      expect(analysisService.fetchAnalyticsModule).toHaveBeenCalledWith(
        "c-100",
        "response-times",
        { inactivityMinutes: 30 }
      );
    });
  });
});
