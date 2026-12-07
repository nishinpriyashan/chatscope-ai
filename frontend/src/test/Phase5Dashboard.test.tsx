import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AnalysisOverviewPage } from "@/pages/AnalysisOverviewPage";
import { ParticipantsAnalysisPage } from "@/pages/ParticipantsAnalysisPage";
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

function mockConversationsAndModules() {
  vi.mocked(convService.listConversations).mockResolvedValue({
    items: [
      {
        id: "c-500",
        title: "Alex & Maya",
        original_filename: "sample_1on1_android.txt",
        encoding: "utf-8",
        detected_format: "android_dash",
        parser_confidence: 1.0,
        uploaded_at: "2026-12-04T06:00:00Z",
        first_message_at: "2026-03-12T09:15:00Z",
        last_message_at: "2026-03-13T10:12:00Z",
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
      if (mod === "overview") {
        return {
          conversation_id: "c-500",
          analytics_type: "overview",
          filters_applied: {},
          data: {
            total_messages: 10,
            user_messages: 9,
            system_messages: 1,
            media_messages: 1,
            total_participants: 2,
            total_words: 88,
            average_words_per_message: 9.7,
            conversation_duration: "1 day",
            messages_per_day: 4.5,
          },
        };
      }
      if (mod === "participants") {
        return {
          conversation_id: "c-500",
          analytics_type: "participants",
          filters_applied: {},
          data: {
            participants: [
              {
                participant: "Alex Carter",
                total_messages: 5,
                total_words: 45,
                average_message_length: 42,
                percentage_of_messages: 55.56,
                most_active_day: "2026-03-12",
                most_active_hour: 9,
                emoji_count: 2,
                media_count: 1,
                question_count: 2,
                conversations_started: 1,
                average_response_seconds: 120,
                response_rate_percent: 100,
              },
              {
                participant: "Maya Silva",
                total_messages: 4,
                total_words: 43,
                average_message_length: 40,
                percentage_of_messages: 44.44,
                most_active_day: "2026-03-12",
                most_active_hour: 9,
                emoji_count: 2,
                media_count: 0,
                question_count: 1,
                conversations_started: 1,
                average_response_seconds: 180,
                response_rate_percent: 100,
              },
            ],
            communication_summary: {
              most_messages: "Alex Carter",
              longest_average_messages: "Alex Carter",
              most_conversation_initiations: "Alex Carter",
              most_questions: "Alex Carter",
              most_emojis: "Alex Carter",
              highest_response_rate: "Alex Carter",
              methodology: "Methodology description.",
            },
          },
        };
      }
      if (mod === "activity") {
        return {
          conversation_id: "c-500",
          analytics_type: "activity",
          filters_applied: {},
          data: {
            hourly: [{ hour: 9, count: 5 }],
            daily: [{ date: "2026-03-12", count: 7 }],
          },
        };
      }
      if (mod === "categories") {
        return {
          conversation_id: "c-500",
          analytics_type: "categories",
          filters_applied: {},
          data: { categories: [{ category: "Questions", count: 3 }] },
        };
      }
      if (mod === "response-times") {
        return {
          conversation_id: "c-500",
          analytics_type: "response-times",
          filters_applied: {},
          data: {
            comparison: [
              {
                participant: "Alex Carter",
                average_response_seconds: 120,
                median_response_seconds: 120,
                response_rate_percent: 100,
              },
            ],
          },
        };
      }
      return {
        conversation_id: "c-500",
        analytics_type: "sentiment",
        filters_applied: {},
        data: {
          distribution: [
            { sentiment: "Positive", count: 6, percentage: 75 },
            { sentiment: "Neutral", count: 2, percentage: 25 },
            { sentiment: "Negative", count: 0, percentage: 0 },
          ],
        },
      };
    }
  );
}

describe("Phase 5 Interactive Dashboard Pages", () => {
  it("renders AnalysisOverviewPage charts and applies participant filter", async () => {
    mockConversationsAndModules();
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Routes>
            <Route path="*" element={<AnalysisOverviewPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText("Messages by Participant")).toBeInTheDocument();
    expect(screen.getByText("Messages Over Time")).toBeInTheDocument();
    expect(screen.getByText("Hourly Activity")).toBeInTheDocument();
    expect(screen.getByText("Sentiment Distribution")).toBeInTheDocument();

    await screen.findByRole("option", { name: "Alex Carter" });
    const participantSelect = screen.getByLabelText("Filter participant");
    fireEvent.change(participantSelect, { target: { value: "Alex Carter" } });

    await waitFor(() => {
      expect(analysisService.fetchAnalyticsModule).toHaveBeenCalledWith(
        "c-500",
        "overview",
        expect.objectContaining({ participant: "Alex Carter" })
      );
    });
  });

  it("renders ParticipantsAnalysisPage radar, response comparison, and table", async () => {
    mockConversationsAndModules();
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Routes>
            <Route path="*" element={<ParticipantsAnalysisPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText("Participant Activity Radar")).toBeInTheDocument();
    expect(screen.getByText("Response Time Comparison")).toBeInTheDocument();
    expect(await screen.findByText("Detailed Participant Metrics")).toBeInTheDocument();
  });
});
