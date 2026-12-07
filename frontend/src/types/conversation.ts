export interface ParserReport {
  encoding: string;
  bom_detected: boolean;
  detected_format: string;
  date_order: string;
  date_order_ambiguous: boolean;
  uses_12h_clock: boolean;
  confidence: number;
  requires_confirmation: boolean;
  matched_header_lines: number;
  total_non_empty_lines: number;
  system_message_count: number;
  media_message_count: number;
  warnings: string[];
}

export interface NormalizedMessage {
  id: string;
  conversation_id: string;
  participant: string | null;
  timestamp: string | null;
  message: string;
  message_type: string;
  is_system_message: boolean;
  word_count: number;
  character_count: number;
}

export interface ParticipantSummary {
  id?: string | null;
  display_name: string;
  total_messages: number;
  total_words: number;
}

export interface ConversationSummary {
  id: string;
  title: string;
  original_filename: string;
  encoding: string | null;
  detected_format: string | null;
  parser_confidence: number | null;
  uploaded_at: string;
  first_message_at: string | null;
  last_message_at: string | null;
  total_messages: number;
  participant_count: number;
  processing_status: string;
}

export interface ConversationUploadResponse {
  status: "saved" | "confirmation_required" | "preview";
  conversation: ConversationSummary | null;
  parser_report: ParserReport;
  participants_preview: ParticipantSummary[];
  preview_messages: NormalizedMessage[];
}

export interface ConversationListResponse {
  items: ConversationSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface ConversationDetailResponse {
  conversation: ConversationSummary;
  participants: ParticipantSummary[];
  messages: NormalizedMessage[];
  total_messages: number;
  page: number;
  page_size: number;
}
