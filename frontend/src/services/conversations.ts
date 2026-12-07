import { apiClient } from "@/services/api";
import type {
  ConversationDetailResponse,
  ConversationListResponse,
  ConversationUploadResponse,
} from "@/types/conversation";

export interface UploadConversationParams {
  file: File;
  title?: string;
  dateOrder?: string;
  confirmLowConfidence?: boolean;
  previewOnly?: boolean;
  signal?: AbortSignal;
  onProgress?: (percent: number) => void;
}

export async function uploadConversation({
  file,
  title,
  dateOrder = "auto",
  confirmLowConfidence = false,
  previewOnly = false,
  signal,
  onProgress,
}: UploadConversationParams): Promise<ConversationUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (title && title.trim()) {
    formData.append("title", title.trim());
  }
  formData.append("date_order", dateOrder);
  formData.append("confirm_low_confidence", String(confirmLowConfidence));
  formData.append("preview_only", String(previewOnly));

  const { data } = await apiClient.post<ConversationUploadResponse>(
    "/api/v1/conversations/upload",
    formData,
    {
      signal,
      timeout: 300000,
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    }
  );
  return data;
}

export async function importSampleConversation(
  sampleId: "1on1_android" | "group_ios" | "multilingual_singlish"
): Promise<ConversationUploadResponse> {
  const { data } = await apiClient.post<ConversationUploadResponse>(
    `/api/v1/conversations/sample/${sampleId}`
  );
  return data;
}

export async function listConversations(
  page = 1,
  pageSize = 20,
  search?: string
): Promise<ConversationListResponse> {
  const { data } = await apiClient.get<ConversationListResponse>(
    "/api/v1/conversations",
    {
      params: {
        page,
        page_size: pageSize,
        ...(search && search.trim() ? { search: search.trim() } : {}),
      },
    }
  );
  return data;
}

export async function getConversationDetail(
  conversationId: string,
  page = 1,
  pageSize = 50
): Promise<ConversationDetailResponse> {
  const { data } = await apiClient.get<ConversationDetailResponse>(
    `/api/v1/conversations/${conversationId}`,
    {
      params: { page, page_size: pageSize },
    }
  );
  return data;
}

export async function deleteConversation(conversationId: string): Promise<void> {
  await apiClient.delete(`/api/v1/conversations/${conversationId}`);
}
