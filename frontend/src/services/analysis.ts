import { apiClient } from "@/services/api";

export interface AnalyticsFilterParams {
  inactivityMinutes?: number;
  participant?: string;
  dateFrom?: string;
  dateTo?: string;
  category?: string;
  customStopwords?: string;
  useExternalAi?: boolean;
  provider?: string;
}

export interface AnalyticsPayload<T = Record<string, unknown>> {
  conversation_id: string;
  analytics_type: string;
  filters_applied: Record<string, unknown>;
  data: T;
}

export interface ProcessAnalysisResponse {
  conversation_id: string;
  status: string;
  inactivity_minutes: number;
  generated_types: string[];
  generated_at: string;
}

export type AnalyticsModuleName =
  | "overview"
  | "participants"
  | "activity"
  | "categories"
  | "response-times"
  | "sentiment"
  | "emojis"
  | "words"
  | "insights";

function toQueryParams(filters?: AnalyticsFilterParams): Record<string, unknown> {
  if (!filters) return {};
  return {
    ...(filters.inactivityMinutes ? { inactivity_minutes: filters.inactivityMinutes } : {}),
    ...(filters.participant ? { participant: filters.participant } : {}),
    ...(filters.dateFrom ? { date_from: filters.dateFrom } : {}),
    ...(filters.dateTo ? { date_to: filters.dateTo } : {}),
    ...(filters.category ? { category: filters.category } : {}),
    ...(filters.customStopwords ? { custom_stopwords: filters.customStopwords } : {}),
    ...(filters.useExternalAi !== undefined ? { use_external_ai: filters.useExternalAi } : {}),
    ...(filters.provider ? { provider: filters.provider } : {}),
  };
}

export async function processConversationAnalytics(
  conversationId: string,
  inactivityMinutes = 60
): Promise<ProcessAnalysisResponse> {
  const { data } = await apiClient.post<ProcessAnalysisResponse>(
    `/api/v1/analysis/${conversationId}/process`,
    { inactivity_minutes: inactivityMinutes },
    { timeout: 300000 }
  );
  return data;
}

export async function fetchAnalyticsModule<T = Record<string, unknown>>(
  conversationId: string,
  module: AnalyticsModuleName,
  filters?: AnalyticsFilterParams
): Promise<AnalyticsPayload<T>> {
  const { data } = await apiClient.get<AnalyticsPayload<T>>(
    `/api/v1/analysis/${conversationId}/${module}`,
    { params: toQueryParams(filters) }
  );
  return data;
}
