import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AIInsightsPage } from "@/pages/AIInsightsPage";
import { WordAnalysisPage } from "@/pages/WordAnalysisPage";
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

describe("Phase 4 NLP Pages", () => {
  it("applies custom stopwords on WordAnalysisPage", async () => {
    vi.mocked(convService.listConversations).mockResolvedValue({
      items: [
        {
          id: "c-200",
          title: "Group Chat",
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

    vi.mocked(analysisService.fetchAnalyticsModule).mockImplementation(
      async (_cid, mod) => {
        if (mod === "words") {
          return {
            conversation_id: "c-200",
            analytics_type: "words",
            filters_applied: {},
            data: {
              total_meaningful_words: 20,
              unique_meaningful_words: 12,
              custom_stopwords_applied: [],
              top_words: [{ word: "capstone", count: 3 }],
              top_phrases: [],
              repeated_expressions: [],
              common_questions: [{ question: "Which branch should I pull from?", count: 1 }],
              word_cloud_image: null,
              participant_word_clouds: {},
            },
          };
        }
        return {
          conversation_id: "c-200",
          analytics_type: "emojis",
          filters_applied: {},
          data: {
            total_emojis: 1,
            unique_emojis: 1,
            top_emojis: [{ emoji: "🎉", count: 1 }],
            by_participant: [],
          },
        };
      }
    );

    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Routes>
            <Route path="*" element={<WordAnalysisPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText(/capstone \(3\)/i)).toBeInTheDocument();
    const input = screen.getByPlaceholderText(/machan, eka, bro/i);
    fireEvent.change(input, { target: { value: "capstone" } });
    fireEvent.click(screen.getByRole("button", { name: /Apply Exclusions/i }));

    await waitFor(() => {
      expect(analysisService.fetchAnalyticsModule).toHaveBeenCalledWith(
        "c-200",
        "words",
        { customStopwords: "capstone" }
      );
    });
  });

  it("renders metric-grounded summary and TF-IDF topics on AIInsightsPage", async () => {
    vi.mocked(analysisService.fetchAnalyticsModule).mockResolvedValue({
      conversation_id: "c-200",
      analytics_type: "insights",
      filters_applied: {},
      data: {
        generation_mode: "local_grounded",
        external_ai_status: "disabled",
        ai_generated_label: "Automated Metric-Grounded Summary (Local NLP)",
        summary: "Kasun Perera sent 33.3% of all user messages.",
        highlights: [],
        topics: [{ topic: "capstone", score: 0.42 }],
        activity_changes: ["Peak daily activity occurred on 2026-03-14 with 7 messages."],
        repeated_expressions: [],
        data_minimization_note: "Raw private messages are never transmitted externally by default.",
      },
    });

    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Routes>
            <Route path="*" element={<AIInsightsPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText(/Kasun Perera sent 33.3%/i)).toBeInTheDocument();
    expect(screen.getByText(/capstone \(0.42\)/i)).toBeInTheDocument();
  });
});
