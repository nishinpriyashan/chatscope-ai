import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Loader2,
  Sparkles,
  Trash2,
  UploadCloud,
  XCircle,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  importSampleConversation,
  uploadConversation,
} from "@/services/conversations";
import type { ConversationUploadResponse } from "@/types/conversation";

const MAX_FILE_BYTES = 25 * 1024 * 1024;

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function UploadPage() {
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [dateOrder, setDateOrder] = useState("auto");
  const [isDragging, setIsDragging] = useState(false);

  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [result, setResult] = useState<ConversationUploadResponse | null>(null);

  const validateAndSelectFile = (file: File | null) => {
    setErrorMessage(null);
    setResult(null);
    setUploadProgress(0);

    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".txt")) {
      setErrorMessage("Invalid file type. Only exported WhatsApp .txt files are allowed.");
      return;
    }
    if (file.size === 0) {
      setErrorMessage("Selected file is empty (0 bytes).");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setErrorMessage("File exceeds the 25 MB maximum upload limit.");
      return;
    }
    setSelectedFile(file);
  };

  const handleUpload = async (options?: {
    previewOnly?: boolean;
    confirmLowConfidence?: boolean;
  }) => {
    if (!selectedFile) return;

    const controller = new AbortController();
    abortControllerRef.current = controller;

    setIsUploading(true);
    setErrorMessage(null);
    setUploadProgress(0);

    try {
      const response = await uploadConversation({
        file: selectedFile,
        title,
        dateOrder,
        previewOnly: options?.previewOnly ?? false,
        confirmLowConfidence: options?.confirmLowConfidence ?? false,
        signal: controller.signal,
        onProgress: setUploadProgress,
      });
      setResult(response);
    } catch (err) {
      if (axios.isCancel(err)) {
        setErrorMessage("Upload cancelled by user.");
      } else if (axios.isAxiosError(err)) {
        const apiMsg =
          (err.response?.data as { error?: { message?: string } } | undefined)
            ?.error?.message || err.message;
        setErrorMessage(apiMsg || "Failed to upload and parse conversation.");
      } else {
        setErrorMessage("An unexpected error occurred while uploading.");
      }
    } finally {
      setIsUploading(false);
      abortControllerRef.current = null;
    }
  };

  const handleCancel = () => {
    abortControllerRef.current?.abort();
  };

  const handleSampleImport = async (
    sampleId: "1on1_android" | "group_ios" | "multilingual_singlish"
  ) => {
    setIsUploading(true);
    setErrorMessage(null);
    setResult(null);
    try {
      const response = await importSampleConversation(sampleId);
      setResult(response);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setErrorMessage(
          (err.response?.data as { error?: { message?: string } } | undefined)
            ?.error?.message || "Failed to import sample conversation."
        );
      } else {
        setErrorMessage("Failed to import sample conversation.");
      }
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Upload WhatsApp Conversation
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Upload an exported <code className="text-slate-300">.txt</code> file. Temporary files are deleted automatically after parsing.
          </p>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={() => navigate("/history")}
        >
          View Analysis History
        </Button>
      </div>

      {/* Dropzone Card */}
      <Card>
        <CardHeader>
          <CardTitle>Select or Drop Exported Chat</CardTitle>
          <CardDescription>
            Supports UTF-8 & UTF-16 encodings, Android/iOS timestamps, 12h/24h clocks, multiline messages, and group chats (Max 25 MB).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div
            role="button"
            tabIndex={0}
            aria-label="WhatsApp file dropzone"
            onClick={() => fileInputRef.current?.click()}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setIsDragging(false);
              const file = e.dataTransfer.files?.[0] ?? null;
              validateAndSelectFile(file);
            }}
            className={`rounded-2xl border-2 border-dashed p-8 text-center transition-all cursor-pointer ${
              isDragging
                ? "border-[#21B8FF] bg-[#21B8FF]/10"
                : "border-slate-700/80 bg-[#080D1B]/60 hover:border-[#7C5CFC]/60"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,text/plain"
              className="hidden"
              data-testid="chat-file-input"
              onChange={(e) => validateAndSelectFile(e.target.files?.[0] ?? null)}
            />
            <div className="mx-auto mb-3 h-12 w-12 rounded-2xl bg-[#7C5CFC]/15 border border-[#7C5CFC]/30 flex items-center justify-center text-[#B4A2FF]">
              <UploadCloud className="h-6 w-6" />
            </div>
            <p className="text-sm font-medium text-white">
              Drag and drop your WhatsApp <span className="text-[#21B8FF]">.txt</span> file here, or click to browse
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Uploaded files are never executed or exposed publicly.
            </p>
          </div>

          {selectedFile && (
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1224] px-4 py-3">
              <div className="flex items-center gap-3 min-w-0">
                <FileText className="h-5 w-5 text-[#21B8FF] shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-white truncate">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-slate-400">
                    {formatBytes(selectedFile.size)}
                  </p>
                </div>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setSelectedFile(null);
                  setResult(null);
                  setUploadProgress(0);
                }}
                disabled={isUploading}
              >
                <Trash2 className="h-4 w-4 text-slate-400" />
                Clear
              </Button>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label
                htmlFor="chat-title-input"
                className="text-xs font-medium text-slate-300"
              >
                Conversation Title (optional)
              </label>
              <input
                id="chat-title-input"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Capstone Project Group"
                className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
              />
            </div>

            <div className="space-y-1.5">
              <label
                htmlFor="date-order-select"
                className="text-xs font-medium text-slate-300"
              >
                Date Format Preference
              </label>
              <select
                id="date-order-select"
                value={dateOrder}
                onChange={(e) => setDateOrder(e.target.value)}
                className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
              >
                <option value="auto">Auto-detect (Recommended)</option>
                <option value="dmy">DD/MM/YYYY (Day first)</option>
                <option value="mdy">MM/DD/YYYY (Month first)</option>
                <option value="ymd">YYYY-MM-DD (ISO)</option>
              </select>
            </div>
          </div>

          {isUploading && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-slate-300">
                <span className="flex items-center gap-2">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-[#21B8FF]" />
                  Uploading & parsing conversation...
                </span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-[#7C5CFC] to-[#21B8FF] transition-all duration-200"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Button
              disabled={!selectedFile || isUploading}
              onClick={() => handleUpload({ previewOnly: false })}
            >
              <UploadCloud className="h-4 w-4" />
              Upload & Parse
            </Button>
            <Button
              variant="secondary"
              disabled={!selectedFile || isUploading}
              onClick={() => handleUpload({ previewOnly: true })}
            >
              Preview Parsing First
            </Button>
            {isUploading && (
              <Button variant="danger" onClick={handleCancel}>
                <XCircle className="h-4 w-4" />
                Cancel
              </Button>
            )}
          </div>

          {errorMessage && (
            <div
              role="alert"
              className="rounded-xl border border-[#EF4444]/40 bg-[#EF4444]/10 p-3.5 text-sm text-[#FCA5A5] flex items-start gap-2.5"
            >
              <XCircle className="h-4 w-4 mt-0.5 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Quick Synthetic Sample Loader */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-sm flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[#21B8FF]" />
            Test With Synthetic Sample Conversations
          </CardTitle>
          <CardDescription>
            Try the parser immediately using built-in synthetic fixtures (no private data).
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2.5">
          <Button
            variant="secondary"
            size="sm"
            disabled={isUploading}
            onClick={() => handleSampleImport("1on1_android")}
          >
            1:1 Android Sample
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={isUploading}
            onClick={() => handleSampleImport("group_ios")}
          >
            Group iOS Sample
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={isUploading}
            onClick={() => handleSampleImport("multilingual_singlish")}
          >
            Multilingual Sinhala/Singlish Sample
          </Button>
        </CardContent>
      </Card>

      {/* Parser Confidence & Preview Result */}
      {result && (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  {result.status === "saved" ? (
                    <CheckCircle2 className="h-5 w-5 text-[#22C55E]" />
                  ) : (
                    <AlertTriangle className="h-5 w-5 text-[#F59E0B]" />
                  )}
                  {result.status === "saved"
                    ? "Conversation Parsed & Saved"
                    : result.status === "confirmation_required"
                      ? "Low Confidence — Confirmation Required"
                      : "Parsing Preview"}
                </CardTitle>
                <CardDescription>
                  Encoding: {result.parser_report.encoding} • Format:{" "}
                  {result.parser_report.detected_format} • Date Order:{" "}
                  {result.parser_report.date_order.toUpperCase()}
                </CardDescription>
              </div>

              <Badge
                variant={
                  result.parser_report.confidence >= 0.85
                    ? "success"
                    : result.parser_report.confidence >= 0.7
                      ? "warning"
                      : "danger"
                }
              >
                Confidence: {Math.round(result.parser_report.confidence * 100)}%
              </Badge>
            </div>
          </CardHeader>

          <CardContent className="space-y-5">
            {result.parser_report.warnings.length > 0 && (
              <div className="rounded-xl border border-[#F59E0B]/35 bg-[#F59E0B]/10 p-3.5 space-y-1 text-xs text-[#FDE68A]">
                {result.parser_report.warnings.map((w) => (
                  <p key={w}>• {w}</p>
                ))}
              </div>
            )}

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                <p className="text-slate-400">Participants</p>
                <p className="text-lg font-semibold text-white mt-0.5">
                  {result.participants_preview.length}
                </p>
              </div>
              <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                <p className="text-slate-400">Matched Headers</p>
                <p className="text-lg font-semibold text-white mt-0.5">
                  {result.parser_report.matched_header_lines}
                </p>
              </div>
              <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                <p className="text-slate-400">System Notices</p>
                <p className="text-lg font-semibold text-white mt-0.5">
                  {result.parser_report.system_message_count}
                </p>
              </div>
              <div className="rounded-xl bg-[#080D1B]/70 border border-slate-800 p-3">
                <p className="text-slate-400">Media Placeholders</p>
                <p className="text-lg font-semibold text-white mt-0.5">
                  {result.parser_report.media_message_count}
                </p>
              </div>
            </div>

            {result.status !== "saved" && selectedFile && (
              <div className="flex flex-wrap gap-3">
                <Button
                  onClick={() =>
                    handleUpload({
                      previewOnly: false,
                      confirmLowConfidence: true,
                    })
                  }
                  disabled={isUploading}
                >
                  Confirm & Save Conversation
                </Button>
              </div>
            )}

            {result.conversation && (
              <div className="flex flex-wrap gap-3">
                <Button
                  onClick={() =>
                    navigate(`/conversations/${result.conversation!.id}`)
                  }
                >
                  Inspect Parsed Messages
                </Button>
              </div>
            )}

            {/* Preview Messages Table */}
            <div className="overflow-x-auto rounded-xl border border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#080D1B] text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-3 py-2.5">Timestamp</th>
                    <th className="px-3 py-2.5">Participant</th>
                    <th className="px-3 py-2.5">Type</th>
                    <th className="px-3 py-2.5">Message</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {result.preview_messages.slice(0, 8).map((msg) => (
                    <tr key={msg.id} className="hover:bg-white/[0.02]">
                      <td className="px-3 py-2 text-slate-400 whitespace-nowrap font-mono">
                        {msg.timestamp ?? "No timestamp"}
                      </td>
                      <td className="px-3 py-2 text-slate-200 whitespace-nowrap">
                        {msg.participant ?? "System"}
                      </td>
                      <td className="px-3 py-2">
                        <Badge
                          variant={
                            msg.is_system_message
                              ? "neutral"
                              : msg.message_type === "media"
                                ? "secondary"
                                : "default"
                          }
                        >
                          {msg.message_type}
                        </Badge>
                      </td>
                      <td className="px-3 py-2 text-slate-300 max-w-md whitespace-pre-wrap break-words">
                        {msg.message}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
