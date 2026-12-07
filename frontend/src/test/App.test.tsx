import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/App";
import { AuthProvider } from "@/context/AuthContext";

vi.mock("@/services/conversations", () => ({
  listConversations: vi.fn().mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 4,
  }),
  uploadConversation: vi.fn(),
  importSampleConversation: vi.fn(),
  getConversationDetail: vi.fn(),
  deleteConversation: vi.fn(),
}));

vi.mock("@/services/api", () => ({
  fetchHealth: vi.fn().mockResolvedValue({
    status: "ok",
    app_name: "ChatScope AI",
    version: "0.1.0",
    environment: "test",
    database_connected: true,
    database_dialect: "sqlite",
    timestamp: "2026-12-04T06:00:00Z",
  }),
  fetchSystemCapabilities: vi.fn().mockResolvedValue({
    app_name: "ChatScope AI",
    version: "0.1.0",
    max_upload_size_mb: 25,
    external_ai_enabled: false,
    supported_formats: [".txt (UTF-8, UTF-16)"],
    phases: [{ phase: 1, name: "Project Foundation", status: "completed" }],
  }),
}));

function renderAt(route: string) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <MemoryRouter initialEntries={[route]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe("ChatScope AI Phase 1 Shell", () => {
  it("renders the landing page headline", () => {
    renderAt("/");
    expect(
      screen.getByText(/Turn Raw WhatsApp Exports into/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Launch Dashboard/i)).toBeInTheDocument();
  });

  it("renders the dashboard workspace and navigation", async () => {
    renderAt("/dashboard");
    expect(await screen.findByText(/ChatScope AI Workspace/i)).toBeInTheDocument();
    expect(await screen.findByText(/API & DB Online/i)).toBeInTheDocument();
    expect(screen.getByText(/Platform Build Readiness/i)).toBeInTheDocument();
  });
});
