import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ShieldCheck, Trash2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import {
  cleanupTempFiles,
  deleteCurrentAccount,
  purgeAllConversations,
} from "@/services/auth";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export function PrivacyPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const purgeMutation = useMutation({
    mutationFn: purgeAllConversations,
    onSuccess: (res) => {
      queryClient.invalidateQueries();
      setStatusMessage(
        `Permanently deleted ${res.deleted_conversations} conversation(s) and associated reports.`
      );
    },
  });

  const cleanupMutation = useMutation({
    mutationFn: cleanupTempFiles,
    onSuccess: (res) => {
      setStatusMessage(`Cleaned up ${res.removed_files} stale temporary file(s).`);
    },
  });

  const deleteAccountMutation = useMutation({
    mutationFn: deleteCurrentAccount,
    onSuccess: () => {
      logout();
      navigate("/");
    },
  });

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">
          Privacy & Data Management
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Privacy-by-design commitments, temporary file cleanup, and permanent data deletion controls.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <ShieldCheck className="h-5 w-5 text-[#22C55E]" />
            Privacy Policy & Safeguards
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2.5 text-sm text-slate-300 leading-relaxed">
          <p>• Uploaded WhatsApp `.txt` files are validated, parsed in isolated workspaces, and immediately removed from temporary staging after database normalization.</p>
          <p>• Core analytics, VADER sentiment, emotion cues, WordClouds, and TF-IDF topics run locally with zero external API calls.</p>
          <p>• Private conversations are never logged, never executed, never exposed publicly, and strictly isolated per user account.</p>
          <p>• External AI summaries (OpenAI / Gemini) are disabled by default and require explicit opt-in, transmitting only aggregated counts and topic keywords.</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base text-[#F87171]">
            <AlertTriangle className="h-5 w-5" />
            Data Deletion Controls
          </CardTitle>
          <CardDescription>
            Irreversible actions that permanently erase stored conversation data and report artifacts
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-3">
            <Button
              variant="secondary"
              size="sm"
              disabled={cleanupMutation.isPending}
              onClick={() => cleanupMutation.mutate()}
            >
              Clean Up Stale Temp Files
            </Button>

            <Button
              variant="danger"
              size="sm"
              disabled={purgeMutation.isPending}
              onClick={() => purgeMutation.mutate()}
            >
              <Trash2 className="h-4 w-4" />
              Delete All My Conversations
            </Button>

            {user && (
              <Button
                variant="danger"
                size="sm"
                disabled={deleteAccountMutation.isPending}
                onClick={() => deleteAccountMutation.mutate()}
              >
                <Trash2 className="h-4 w-4" />
                Delete Account (@{user.username})
              </Button>
            )}
          </div>

          {statusMessage && (
            <div className="rounded-xl border border-[#22C55E]/40 bg-[#22C55E]/10 p-3 text-xs text-[#86EFAC]">
              {statusMessage}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
