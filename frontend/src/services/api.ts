import axios from "axios";
import type { HealthResponse, SystemCapabilitiesResponse } from "@/types/system";

const baseURL = import.meta.env.VITE_API_BASE_URL || "";

export const AUTH_TOKEN_STORAGE_KEY = "chatscope_access_token";

export const apiClient = axios.create({
  baseURL,
  timeout: 120000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  try {
    const token = localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
    if (token) {
      config.headers = config.headers ?? {};
      config.headers.Authorization = `Bearer ${token}`;
    }
  } catch {
    // Ignore storage access failures in restricted environments
  }
  return config;
});

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/api/health");
  return data;
}

export async function fetchSystemCapabilities(): Promise<SystemCapabilitiesResponse> {
  const { data } = await apiClient.get<SystemCapabilitiesResponse>(
    "/api/v1/system/capabilities"
  );
  return data;
}
