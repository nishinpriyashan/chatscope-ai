import { useState } from "react";
import { NavLink, Outlet, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BarChart3,
  Clock,
  FileText,
  History,
  Home,
  LayoutDashboard,
  Lock,
  Menu,
  MessageSquare,
  Settings,
  ShieldCheck,
  Smile,
  Sparkles,
  Type,
  UploadCloud,
  Users,
  X,
} from "lucide-react";
import { fetchHealth } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/utils/cn";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  group: "core" | "analytics" | "system";
}

const NAV_ITEMS: NavItem[] = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, group: "core" },
  { to: "/upload", label: "Upload Chat", icon: UploadCloud, group: "core" },
  { to: "/history", label: "Analysis History", icon: History, group: "core" },
  { to: "/analysis/overview", label: "Analysis Overview", icon: BarChart3, group: "analytics" },
  { to: "/analysis/participants", label: "Participants", icon: Users, group: "analytics" },
  { to: "/analysis/messages", label: "Message Analytics", icon: MessageSquare, group: "analytics" },
  { to: "/analysis/sentiment", label: "Sentiment Analysis", icon: Smile, group: "analytics" },
  { to: "/analysis/timeline", label: "Activity Timeline", icon: Clock, group: "analytics" },
  { to: "/analysis/words", label: "Word Analysis", icon: Type, group: "analytics" },
  { to: "/analysis/insights", label: "AI Insights", icon: Sparkles, group: "analytics" },
  { to: "/reports", label: "Reports", icon: FileText, group: "system" },
  { to: "/settings", label: "Settings", icon: Settings, group: "system" },
  { to: "/privacy", label: "Privacy & Data", icon: ShieldCheck, group: "system" },
  { to: "/auth", label: "Account / Auth", icon: Lock, group: "system" },
];

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();

  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: fetchHealth,
    retry: 1,
    refetchInterval: 30000,
  });

  const isHealthy = healthQuery.data?.status === "ok";

  const renderNavSection = (title: string, group: NavItem["group"]) => (
    <div className="space-y-1">
      <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
        {title}
      </p>
      {NAV_ITEMS.filter((item) => item.group === group).map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-all",
                isActive
                  ? "bg-gradient-to-r from-[#7C5CFC]/25 to-[#21B8FF]/15 text-white border border-[#7C5CFC]/35 shadow-sm"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-100 border border-transparent"
              )
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{item.label}</span>
          </NavLink>
        );
      })}
    </div>
  );

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-slate-800/70 bg-[#0A1020]/90 backdrop-blur-xl z-30">
        <div className="flex h-16 items-center gap-3 px-5 border-b border-slate-800/70">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-xl bg-gradient-to-br from-[#7C5CFC] to-[#21B8FF] flex items-center justify-center shadow-glow">
              <Activity className="h-4 w-4 text-white" />
            </div>
            <div>
              <span className="font-semibold tracking-tight text-white">ChatScope</span>
              <span className="ml-1 text-xs font-semibold text-[#21B8FF]">AI</span>
            </div>
          </Link>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
          {renderNavSection("Workspace", "core")}
          {renderNavSection("Analytics Suite", "analytics")}
          {renderNavSection("Reports & Control", "system")}
        </nav>

        <div className="p-4 border-t border-slate-800/70">
          <Link
            to="/"
            className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-slate-400 hover:bg-white/5 hover:text-white transition-colors"
          >
            <Home className="h-3.5 w-3.5" />
            <span>Back to Landing Page</span>
          </Link>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] bg-[#0A1020] border-r border-slate-800 flex flex-col h-full z-10">
            <div className="flex h-16 items-center justify-between px-5 border-b border-slate-800">
              <span className="font-semibold text-white">ChatScope AI</span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/5"
                aria-label="Close navigation"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
              {renderNavSection("Workspace", "core")}
              {renderNavSection("Analytics Suite", "analytics")}
              {renderNavSection("Reports & Control", "system")}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-h-screen">
        <header className="sticky top-0 z-20 h-16 border-b border-slate-800/70 bg-[#080D1B]/80 backdrop-blur-xl px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl text-slate-300 hover:bg-white/5"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-400">
              <span>Intelligent WhatsApp Chat Analyzer</span>
              <span className="text-slate-600">•</span>
              <span className="text-slate-300">Phase 1 Foundation</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {user ? (
              <div className="flex items-center gap-2">
                <Badge variant="default">@{user.username}</Badge>
                <Button variant="ghost" size="sm" onClick={logout}>
                  Sign Out
                </Button>
              </div>
            ) : (
              <Link to="/auth">
                <Button variant="secondary" size="sm">
                  Sign In
                </Button>
              </Link>
            )}
            {healthQuery.isLoading ? (
              <Badge variant="neutral">Checking API...</Badge>
            ) : isHealthy ? (
              <Badge variant="success">
                <span className="h-1.5 w-1.5 rounded-full bg-[#22C55E]" />
                API & DB Online
              </Badge>
            ) : (
              <Badge variant="warning">
                <span className="h-1.5 w-1.5 rounded-full bg-[#F59E0B]" />
                API Offline
              </Badge>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
