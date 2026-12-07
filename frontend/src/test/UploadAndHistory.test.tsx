import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { HistoryPage } from "@/pages/HistoryPage";
import { UploadPage } from "@/pages/UploadPage";
import * as convService from "@/services/conversations";

vi.mock("@/services/conversations", () => ({
  uploadConversation: vi.fn(),
  importSampleConversation: vi.fn(),
  listConversations: vi.fn(),
  getConversationDetail: vi.fn(),
  deleteConversation: vi.fn(),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <Routes>
          <Route path="*" element={ui} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("UploadPage & HistoryPage", () => {
  it("validates non-txt files and handles low-confidence preview flow", async () => {
    renderWithProviders(<UploadPage />);
    const input = screen.getByTestId("chat-file-input") as HTMLInputElement;

    const badFile = new File(["binary"], "script.exe", { type: "application/octet-stream" });
    fireEvent.change(input, { target: { files: [badFile] } });
    expect(await screen.findByRole("alert")).toHaveTextContent(/Only exported WhatsApp .txt/i);

    const goodFile = new File(["Alice: Hi\nBob: Hello"], "chat.txt", { type: "text/plain" });
    fireEvent.change(input, { target: { files: [goodFile] } });
    expect(screen.getByText("chat.txt")).toBeInTheDocument();

    vi.mocked(convService.uploadConversation).mockResolvedValueOnce({
      status: "confirmation_required",
      conversation: null,
      parser_report: {
        encoding: "utf-8",
        bom_detected: false,
        detected_format: "unstructured_no_timestamps",
        date_order: "dmy",
        date_order_ambiguous: false,
        uses_12h_clock: false,
        confidence: 0.25,
        requires_confirmation: true,
        matched_header_lines: 0,
        total_non_empty_lines: 2,
        system_message_count: 0,
        media_message_count: 0,
        warnings: ["No standard WhatsApp timestamp headers detected."],
      },
      participants_preview: [{ display_name: "Alice", total_messages: 1, total_words: 1 }],
      preview_messages: [
        {
          id: "m1",
          conversation_id: "c1",
          participant: "Alice",
          timestamp: null,
          message: "Hi",
          message_type: "text",
          is_system_message: false,
          word_count: 1,
          character_count: 2,
        },
      ],
    });

    fireEvent.click(screen.getByRole("button", { name: /Upload & Parse/i }));
    expect(await screen.findByText(/Low Confidence — Confirmation Required/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Confirm & Save Conversation/i })).toBeInTheDocument();
  });

  it("renders conversation history and supports delete", async () => {
    vi.mocked(convService.listConversations).mockResolvedValue({
      items: [
        {
          id: "conv-1",
          title: "Capstone Group",
          original_filename: "sample_group_ios.txt",
          encoding: "utf-8",
          detected_format: "ios_bracketed",
          parser_confidence: 1.0,
          uploaded_at: "2026-12-04T06:00:00Z",
          first_message_at: "2026-03-14T10:30:12Z",
          last_message_at: "2026-03-14T10:43:48Z",
          total_messages: 9,
          participant_count: 4,
          processing_status: "parsed",
        },
      ],
      total: 1,
      page: 1,
      page_size: 12,
    });
    vi.mocked(convService.deleteConversation).mockResolvedValue();

    renderWithProviders(<HistoryPage />);
    expect(await screen.findByText("Capstone Group")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Delete/i }));
    await waitFor(() => {
      expect(convService.deleteConversation).toHaveBeenCalledWith("conv-1");
    });
  });
});
