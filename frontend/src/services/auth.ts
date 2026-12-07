import { apiClient } from "@/services/api";

export interface UserProfile {
  id: string;
  username: string;
  email: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface UserSettings {
  default_inactivity_minutes: number;
  allow_external_ai: boolean;
  custom_stopwords: string[];
  preferred_date_order: "auto" | "dmy" | "mdy" | "ymd";
  updated_at: string;
}

export async function registerAccount(payload: {
  username: string;
  email: string;
  password: string;
}): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/api/v1/auth/register", payload);
  return data;
}

export async function loginAccount(payload: {
  email: string;
  password: string;
}): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/api/v1/auth/login", payload);
  return data;
}

export async function fetchCurrentUser(): Promise<UserProfile> {
  const { data } = await apiClient.get<UserProfile>("/api/v1/auth/me");
  return data;
}

export async function deleteCurrentAccount(): Promise<void> {
  await apiClient.delete("/api/v1/auth/me");
}

export async function fetchUserSettings(): Promise<UserSettings> {
  const { data } = await apiClient.get<UserSettings>("/api/v1/settings");
  return data;
}

export async function updateUserSettings(payload: {
  default_inactivity_minutes: number;
  allow_external_ai: boolean;
  custom_stopwords: string[];
  preferred_date_order: "auto" | "dmy" | "mdy" | "ymd";
}): Promise<UserSettings> {
  const { data } = await apiClient.put<UserSettings>("/api/v1/settings", payload);
  return data;
}

export async function purgeAllConversations(): Promise<{ deleted_conversations: number }> {
  const { data } = await apiClient.post<{ deleted_conversations: number }>(
    "/api/v1/privacy/purge-conversations"
  );
  return data;
}

export async function cleanupTempFiles(): Promise<{ removed_files: number }> {
  const { data } = await apiClient.post<{ removed_files: number }>(
    "/api/v1/privacy/cleanup-temp-files"
  );
  return data;
}
