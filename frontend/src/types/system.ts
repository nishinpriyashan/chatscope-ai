export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  database_connected: boolean;
  database_dialect: string;
  timestamp: string;
}

export interface PhaseStatusItem {
  phase: number;
  name: string;
  status: "completed" | "in_progress" | "planned" | string;
}

export interface SystemCapabilitiesResponse {
  app_name: string;
  version: string;
  max_upload_size_mb: number;
  external_ai_enabled: boolean;
  supported_formats: string[];
  phases: PhaseStatusItem[];
}
