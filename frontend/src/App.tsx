import { Suspense, lazy } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "@/context/AuthContext";
import { AppShell } from "@/layouts/AppShell";
import { LandingPage } from "@/pages/LandingPage";

const ActivityTimelinePage = lazy(() =>
  import("@/pages/ActivityTimelinePage").then((m) => ({ default: m.ActivityTimelinePage }))
);
const AIInsightsPage = lazy(() =>
  import("@/pages/AIInsightsPage").then((m) => ({ default: m.AIInsightsPage }))
);
const AnalysisOverviewPage = lazy(() =>
  import("@/pages/AnalysisOverviewPage").then((m) => ({ default: m.AnalysisOverviewPage }))
);
const AuthPage = lazy(() =>
  import("@/pages/AuthPage").then((m) => ({ default: m.AuthPage }))
);
const ConversationDetailPage = lazy(() =>
  import("@/pages/ConversationDetailPage").then((m) => ({ default: m.ConversationDetailPage }))
);
const DashboardPage = lazy(() =>
  import("@/pages/DashboardPage").then((m) => ({ default: m.DashboardPage }))
);
const HistoryPage = lazy(() =>
  import("@/pages/HistoryPage").then((m) => ({ default: m.HistoryPage }))
);
const MessageAnalyticsPage = lazy(() =>
  import("@/pages/MessageAnalyticsPage").then((m) => ({ default: m.MessageAnalyticsPage }))
);
const ParticipantsAnalysisPage = lazy(() =>
  import("@/pages/ParticipantsAnalysisPage").then((m) => ({
    default: m.ParticipantsAnalysisPage,
  }))
);
const PrivacyPage = lazy(() =>
  import("@/pages/PrivacyPage").then((m) => ({ default: m.PrivacyPage }))
);
const ReportsPage = lazy(() =>
  import("@/pages/ReportsPage").then((m) => ({ default: m.ReportsPage }))
);
const SentimentAnalysisPage = lazy(() =>
  import("@/pages/SentimentAnalysisPage").then((m) => ({ default: m.SentimentAnalysisPage }))
);
const SettingsPage = lazy(() =>
  import("@/pages/SettingsPage").then((m) => ({ default: m.SettingsPage }))
);
const UploadPage = lazy(() =>
  import("@/pages/UploadPage").then((m) => ({ default: m.UploadPage }))
);
const WordAnalysisPage = lazy(() =>
  import("@/pages/WordAnalysisPage").then((m) => ({ default: m.WordAnalysisPage }))
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 30,
      refetchOnWindowFocus: false,
    },
  },
});

function RouteLoader() {
  return (
    <div className="py-12 text-center text-sm text-slate-400">
      Loading workspace view...
    </div>
  );
}

export function AppRoutes() {
  return (
    <Suspense fallback={<RouteLoader />}>
      <Routes>
        <Route path="/" element={<LandingPage />} />

        <Route element={<AppShell />}>
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/conversations/:conversationId" element={<ConversationDetailPage />} />
          <Route path="/analysis/overview" element={<AnalysisOverviewPage />} />
          <Route path="/analysis/participants" element={<ParticipantsAnalysisPage />} />
          <Route path="/analysis/messages" element={<MessageAnalyticsPage />} />
          <Route path="/analysis/sentiment" element={<SentimentAnalysisPage />} />
          <Route path="/analysis/timeline" element={<ActivityTimelinePage />} />
          <Route path="/analysis/words" element={<WordAnalysisPage />} />
          <Route path="/analysis/insights" element={<AIInsightsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/privacy" element={<PrivacyPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Suspense>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
