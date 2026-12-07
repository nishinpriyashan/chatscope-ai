import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Settings as SettingsIcon } from "lucide-react";
import { fetchUserSettings, updateUserSettings } from "@/services/auth";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const settingsQuery = useQuery({
    queryKey: ["user-settings"],
    queryFn: fetchUserSettings,
  });

  const [inactivityMinutes, setInactivityMinutes] = useState(60);
  const [allowExternalAi, setAllowExternalAi] = useState(false);
  const [stopwordsText, setStopwordsText] = useState("");
  const [dateOrder, setDateOrder] = useState<"auto" | "dmy" | "mdy" | "ymd">("auto");
  const [savedNotice, setSavedNotice] = useState(false);

  useEffect(() => {
    if (settingsQuery.data) {
      setInactivityMinutes(settingsQuery.data.default_inactivity_minutes);
      setAllowExternalAi(settingsQuery.data.allow_external_ai);
      setStopwordsText((settingsQuery.data.custom_stopwords ?? []).join(", "));
      setDateOrder(settingsQuery.data.preferred_date_order);
    }
  }, [settingsQuery.data]);

  const saveMutation = useMutation({
    mutationFn: () =>
      updateUserSettings({
        default_inactivity_minutes: inactivityMinutes,
        allow_external_ai: allowExternalAi,
        custom_stopwords: stopwordsText
          .split(",")
          .map((w) => w.trim())
          .filter(Boolean),
        preferred_date_order: dateOrder,
      }),
    onSuccess: () => {
      setSavedNotice(true);
      queryClient.invalidateQueries({ queryKey: ["user-settings"] });
      setTimeout(() => setSavedNotice(false), 3000);
    },
  });

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">Settings</h1>
        <p className="text-sm text-slate-400 mt-1">
          Configure default analytics thresholds, stopword exclusions, date order, and external AI opt-in.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <SettingsIcon className="h-4 w-4 text-[#7C5CFC]" />
            Workspace Preferences
          </CardTitle>
          <CardDescription>
            Persisted securely per user in the backend database
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="space-y-1.5">
            <label htmlFor="pref-inactivity" className="text-xs font-medium text-slate-300">
              Default Response-Time Inactivity Threshold
            </label>
            <select
              id="pref-inactivity"
              value={inactivityMinutes}
              onChange={(e) => setInactivityMinutes(Number(e.target.value))}
              className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2 text-sm text-white"
            >
              <option value={30}>30 minutes</option>
              <option value={60}>1 hour (Default)</option>
              <option value={1440}>24 hours</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="pref-date-order" className="text-xs font-medium text-slate-300">
              Preferred Date Order
            </label>
            <select
              id="pref-date-order"
              value={dateOrder}
              onChange={(e) =>
                setDateOrder(e.target.value as "auto" | "dmy" | "mdy" | "ymd")
              }
              className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2 text-sm text-white"
            >
              <option value="auto">Auto-detect</option>
              <option value="dmy">DD/MM/YYYY</option>
              <option value="mdy">MM/DD/YYYY</option>
              <option value="ymd">YYYY-MM-DD</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="pref-stopwords" className="text-xs font-medium text-slate-300">
              Default Custom Stopwords (comma-separated)
            </label>
            <input
              id="pref-stopwords"
              type="text"
              value={stopwordsText}
              onChange={(e) => setStopwordsText(e.target.value)}
              placeholder="e.g., machan, bro, eka"
              className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2 text-sm text-white"
            />
          </div>

          <label className="flex items-start gap-3 rounded-xl border border-slate-800 bg-[#080D1B]/70 p-3.5 text-xs text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={allowExternalAi}
              onChange={(e) => setAllowExternalAi(e.target.checked)}
              className="mt-0.5 accent-[#7C5CFC]"
            />
            <span>
              <strong className="text-white block">Allow Optional External AI Summaries</strong>
              When enabled (and permitted by server policy), aggregated metrics & topic keywords may be sent to OpenAI or Gemini on explicit request.
            </span>
          </label>

          <div className="flex items-center gap-3">
            <Button
              disabled={saveMutation.isPending}
              onClick={() => saveMutation.mutate()}
            >
              {saveMutation.isPending ? "Saving..." : "Save Settings"}
            </Button>
            {savedNotice && (
              <span className="text-xs text-[#22C55E] flex items-center gap-1">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Settings saved
              </span>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
