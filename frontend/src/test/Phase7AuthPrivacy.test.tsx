import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/context/AuthContext";
import { AuthPage } from "@/pages/AuthPage";
import { SettingsPage } from "@/pages/SettingsPage";
import * as authService from "@/services/auth";

vi.mock("@/services/auth", () => ({
  registerAccount: vi.fn(),
  loginAccount: vi.fn(),
  fetchCurrentUser: vi.fn().mockResolvedValue({
    id: "u1",
    username: "alex",
    email: "alex@example.com",
    created_at: "2026-12-04T00:00:00Z",
  }),
  deleteCurrentAccount: vi.fn(),
  fetchUserSettings: vi.fn(),
  updateUserSettings: vi.fn(),
  purgeAllConversations: vi.fn(),
  cleanupTempFiles: vi.fn(),
}));

describe("Phase 7 Auth & Settings UI", () => {
  it("submits valid login credentials to loginAccount", async () => {
    vi.mocked(authService.loginAccount).mockResolvedValue({
      access_token: "jwt-123",
      token_type: "bearer",
      user: {
        id: "u1",
        username: "alex",
        email: "alex@example.com",
        created_at: "2026-12-04T00:00:00Z",
      },
    });

    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={["/auth"]}>
            <Routes>
              <Route path="/auth" element={<AuthPage />} />
              <Route path="/dashboard" element={<div>Dashboard Redirect</div>} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    fireEvent.change(screen.getByPlaceholderText(/you@example.com/i), {
      target: { value: "alex@example.com" },
    });
    fireEvent.change(screen.getByPlaceholderText(/••••••••/i), {
      target: { value: "Password123!" },
    });
    const signInButtons = screen.getAllByRole("button", { name: /^Sign In$/i });
    fireEvent.click(signInButtons[signInButtons.length - 1]);

    await waitFor(() => {
      expect(authService.loginAccount).toHaveBeenCalledWith({
        email: "alex@example.com",
        password: "Password123!",
      });
    });
  });

  it("loads and updates SettingsPage preferences", async () => {
    vi.mocked(authService.fetchUserSettings).mockResolvedValue({
      default_inactivity_minutes: 60,
      allow_external_ai: false,
      custom_stopwords: ["bro"],
      preferred_date_order: "auto",
      updated_at: "2026-12-04T00:00:00Z",
    });
    vi.mocked(authService.updateUserSettings).mockResolvedValue({
      default_inactivity_minutes: 30,
      allow_external_ai: false,
      custom_stopwords: ["bro"],
      preferred_date_order: "auto",
      updated_at: "2026-12-04T01:00:00Z",
    });

    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <SettingsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByDisplayValue("bro")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Default Response-Time Inactivity Threshold/i), {
      target: { value: "30" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save Settings/i }));

    await waitFor(() => {
      expect(authService.updateUserSettings).toHaveBeenCalledWith({
        default_inactivity_minutes: 30,
        allow_external_ai: false,
        custom_stopwords: ["bro"],
        preferred_date_order: "auto",
      });
    });
  });
});
