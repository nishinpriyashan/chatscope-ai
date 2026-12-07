import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  BarChart3,
  FileSpreadsheet,
  Lock,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const HIGHLIGHTS = [
  {
    icon: MessageSquareText,
    title: "Flexible WhatsApp Parser",
    description:
      "Detects UTF-8/UTF-16 encodings, Android & iOS exports, 12h/24h formats, multiline text, media placeholders, and system events.",
  },
  {
    icon: BarChart3,
    title: "Deep Communication Metrics",
    description:
      "Activity timelines, participant shares, configurable response-time latency, and transparent rule-based message categories.",
  },
  {
    icon: Sparkles,
    title: "Local-First NLP & Optional AI",
    description:
      "VADER sentiment, emotion signals, NLTK/WordCloud, and TF-IDF topics run locally with optional consented OpenAI or Gemini summaries.",
  },
  {
    icon: FileSpreadsheet,
    title: "Publication-Ready Reports",
    description:
      "Generate customizable multi-section PDF reports with ReportLab alongside clean CSV and Excel exports.",
  },
];

export function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-800/70 bg-[#080D1B]/80 backdrop-blur-xl sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-[#7C5CFC] to-[#21B8FF] flex items-center justify-center shadow-glow">
              <Activity className="h-5 w-5 text-white" />
            </div>
            <span className="text-lg font-bold tracking-tight text-white">
              ChatScope <span className="text-[#21B8FF]">AI</span>
            </span>
          </div>

          <div className="flex items-center gap-3">
            <Link to="/auth">
              <Button variant="ghost" size="sm">
                Sign In
              </Button>
            </Link>
            <Link to="/dashboard">
              <Button size="sm">
                Open Workspace
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl mx-auto px-4 sm:px-6 py-14 sm:py-20 space-y-16">
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="text-center max-w-3xl mx-auto space-y-6"
        >
          <Badge variant="secondary" className="px-3 py-1">
            <ShieldCheck className="h-3.5 w-3.5" />
            Privacy-First WhatsApp Chat Intelligence
          </Badge>

          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-white leading-tight">
            Turn Raw WhatsApp Exports into{" "}
            <span className="bg-gradient-to-r from-[#7C5CFC] to-[#21B8FF] bg-clip-text text-transparent">
              Actionable Insights
            </span>
          </h1>

          <p className="text-base sm:text-lg text-slate-300 leading-relaxed">
            ChatScope AI parses exported WhatsApp conversations locally, uncovers
            activity and response-time patterns, runs transparent NLP sentiment
            and word analysis, and exports clean PDF, CSV, and Excel reports.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
            <Link to="/dashboard">
              <Button size="lg">
                Launch Dashboard
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/privacy">
              <Button variant="secondary" size="lg">
                <Lock className="h-4 w-4" />
                Privacy Architecture
              </Button>
            </Link>
          </div>
        </motion.section>

        <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {HIGHLIGHTS.map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.title} className="hover:border-[#7C5CFC]/40">
                <CardHeader className="flex flex-row items-center gap-3">
                  <div className="h-10 w-10 rounded-xl bg-[#7C5CFC]/15 border border-[#7C5CFC]/30 flex items-center justify-center text-[#B4A2FF]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <CardTitle>{item.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-slate-400 leading-relaxed">
                    {item.description}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </section>
      </main>
    </div>
  );
}
