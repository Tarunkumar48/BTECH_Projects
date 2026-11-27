"use client";

import { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard,
  AlertTriangle,
  BookOpen,
  BarChart3,
  MessageSquare,
  Settings,
  ChevronLeft,
  ChevronRight,
  Shield,
  Bell,
  Search,
  Wifi,
  WifiOff,
  Volume2,
  VolumeX,
  Menu,
  X,
} from "lucide-react";
import { cn, timeAgo } from "@/lib/utils";
import {
  WebSocketProvider,
  useWS,
} from "@/components/providers/WebSocketProvider";

/* ---------- Nav config ---------- */
const NAV = [
  { label: "Dashboard", href: "/", icon: LayoutDashboard },
  { label: "Incidents", href: "/incidents", icon: AlertTriangle },
  { label: "Runbooks", href: "/runbooks", icon: BookOpen },
  { label: "Analytics", href: "/analytics", icon: BarChart3 },
  { label: "RAG Chat", href: "/chat", icon: MessageSquare },
  { label: "Settings", href: "/settings", icon: Settings },
] as const;

/* ---------- Page title lookup ---------- */
function pageTitle(path: string): string {
  if (path === "/") return "Dashboard";
  if (path.startsWith("/chat")) return "RAG Assistant";
  const seg = path.split("/").filter(Boolean)[0];
  return (seg?.charAt(0).toUpperCase() ?? "") + (seg?.slice(1) ?? "");
}

function ShellInner({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const [quickSearch, setQuickSearch] = useState("");
  const searchInputRef = useRef<HTMLInputElement>(null);
  const pathname = usePathname();
  const router = useRouter();
  const {
    connected,
    notifications,
    unreadCount,
    soundEnabled,
    toggleSound,
    markAllRead,
    clearNotifications,
  } = useWS();

  /* Keyboard shortcut ⌘K / Ctrl+K for quick search */
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = quickSearch.trim().toLowerCase();
    if (!q) return;
    if (q.includes("runbook")) router.push("/runbooks");
    else if (q.includes("analytic") || q.includes("metric")) router.push("/analytics");
    else if (q.includes("chat") || q.includes("rag") || q.includes("ask")) router.push("/chat");
    else if (q.includes("setting")) router.push("/settings");
    else router.push(`/incidents?q=${encodeURIComponent(quickSearch.trim())}`);
    setQuickSearch("");
    searchInputRef.current?.blur();
  };

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* -------- Sidebar -------- */}
      <aside
        className={cn(
          "fixed md:static inset-y-0 left-0 z-50 flex flex-col border-r border-sentinel-border bg-sentinel-base",
          "transition-all duration-200 ease-in-out shrink-0",
          collapsed ? "w-[68px]" : "w-[240px]",
          mobileOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0",
        )}
      >
        {/* Logo */}
        <div className="flex items-center justify-between px-4 h-16 border-b border-sentinel-border">
          <Link href="/" className="flex items-center gap-3 min-w-0">
            <Shield className="w-7 h-7 text-sentinel-primary shrink-0" />
            {!collapsed && (
              <span className="text-lg font-bold tracking-tight gradient-text whitespace-nowrap">
                SentinelAI
              </span>
            )}
          </Link>
          <button
            onClick={() => setMobileOpen(false)}
            className="md:hidden text-sentinel-text-muted hover:text-sentinel-text"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-4 px-2 space-y-1 overflow-y-auto" aria-label="Main navigation">
          {NAV.map((item) => {
            const isActive =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);
            const Icon = item.icon;

            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                title={collapsed ? item.label : undefined}
                className={cn(
                  "flex items-center gap-3 rounded-lg text-sm transition-all duration-150",
                  collapsed ? "justify-center px-2 py-2.5" : "px-3 py-2.5",
                  isActive
                    ? "bg-sentinel-primary/15 text-sentinel-primary font-medium shadow-[inset_3px_0_0_0] shadow-sentinel-primary"
                    : "text-sentinel-text-secondary hover:bg-sentinel-hover hover:text-sentinel-text",
                )}
              >
                <Icon className="w-5 h-5 shrink-0" />
                {!collapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {/* Collapse toggle (desktop) */}
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="hidden md:flex items-center justify-center h-12 border-t border-sentinel-border text-sentinel-text-muted hover:text-sentinel-text transition-colors"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? (
            <ChevronRight className="w-5 h-5" />
          ) : (
            <ChevronLeft className="w-5 h-5" />
          )}
        </button>
      </aside>

      {/* -------- Main Area -------- */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="h-16 flex items-center justify-between px-4 md:px-6 border-b border-sentinel-border bg-sentinel-surface/80 backdrop-blur-sm shrink-0 relative z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="md:hidden text-sentinel-text-secondary hover:text-sentinel-text"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <h1 className="text-lg font-semibold text-sentinel-text">
              {pageTitle(pathname)}
            </h1>
          </div>

          <div className="flex items-center gap-4">
            {/* Interactive Quick Search (⌘K) */}
            <form
              onSubmit={handleSearchSubmit}
              className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-sentinel-elevated border border-sentinel-border focus-within:border-sentinel-primary text-sentinel-text-muted text-sm w-60 transition-colors"
            >
              <Search className="w-4 h-4 shrink-0" />
              <input
                ref={searchInputRef}
                type="text"
                value={quickSearch}
                onChange={(e) => setQuickSearch(e.target.value)}
                placeholder="Jump or search…"
                aria-label="Quick search"
                className="bg-transparent outline-none text-sentinel-text placeholder:text-sentinel-text-muted flex-1 min-w-0 text-xs"
              />
              <kbd className="text-[10px] bg-sentinel-hover px-1.5 py-0.5 rounded font-mono shrink-0">
                ⌘K
              </kbd>
            </form>

            {/* WebSocket live badge */}
            <div
              className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-sentinel-elevated border border-sentinel-border text-xs"
              title={connected ? "Live WebSocket connected" : "WebSocket reconnecting"}
            >
              {connected ? (
                <Wifi className="w-3.5 h-3.5 text-sentinel-mint" />
              ) : (
                <WifiOff className="w-3.5 h-3.5 text-sentinel-coral" />
              )}
              <span className="hidden sm:inline text-[11px] text-sentinel-text-secondary">
                {connected ? "Live" : "Offline"}
              </span>
              <span
                className={cn(
                  "w-2 h-2 rounded-full",
                  connected
                    ? "bg-sentinel-mint animate-pulse-dot"
                    : "bg-sentinel-coral",
                )}
              />
            </div>

            {/* Sound alert toggle */}
            <button
              onClick={toggleSound}
              title={soundEnabled ? "Mute critical alerts" : "Enable critical alert chime"}
              aria-label={soundEnabled ? "Mute critical alerts" : "Enable critical alert chime"}
              className="text-sentinel-text-secondary hover:text-sentinel-text transition-colors"
            >
              {soundEnabled ? (
                <Volume2 className="w-4 h-4" />
              ) : (
                <VolumeX className="w-4 h-4 text-sentinel-text-muted" />
              )}
            </button>

            {/* Notifications Bell + Dropdown */}
            <div className="relative">
              <button
                onClick={() => {
                  setBellOpen((o) => !o);
                  markAllRead();
                }}
                aria-label="Open notifications"
                className="relative text-sentinel-text-secondary hover:text-sentinel-text transition-colors p-1"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 rounded-full bg-sentinel-coral text-[10px] font-bold text-white flex items-center justify-center">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>

              {bellOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl bg-sentinel-elevated border border-sentinel-border shadow-2xl overflow-hidden z-50">
                  <div className="flex items-center justify-between px-4 py-3 border-b border-sentinel-border">
                    <span className="text-xs font-semibold text-sentinel-text">
                      Live Event Stream
                    </span>
                    {notifications.length > 0 && (
                      <button
                        onClick={clearNotifications}
                        className="text-[11px] text-sentinel-text-muted hover:text-sentinel-text"
                      >
                        Clear all
                      </button>
                    )}
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-sentinel-border">
                    {notifications.length === 0 ? (
                      <p className="text-xs text-sentinel-text-muted text-center py-6">
                        No live events captured yet.
                      </p>
                    ) : (
                      notifications.map((n) => (
                        <div key={n.id} className="px-4 py-3 hover:bg-sentinel-hover/50">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-medium text-sentinel-text">
                              {n.title}
                            </span>
                            <span className="text-[10px] text-sentinel-text-muted">
                              {timeAgo(n.createdAt)}
                            </span>
                          </div>
                          <p className="text-xs text-sentinel-text-secondary mt-0.5 line-clamp-2">
                            {n.message}
                          </p>
                          {n.incidentId && (
                            <Link
                              href={`/incidents/${n.incidentId}`}
                              onClick={() => setBellOpen(false)}
                              className="inline-block text-[11px] text-sentinel-primary hover:underline mt-1"
                            >
                              View incident →
                            </Link>
                          )}
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Avatar */}
            <div className="w-8 h-8 rounded-full bg-sentinel-primary/20 border border-sentinel-primary/40 flex items-center justify-center text-sentinel-primary text-xs font-bold">
              SA
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 overflow-auto p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}

/* ================================================================
   ClientLayout — Wraps shell in singleton WebSocketProvider
   ================================================================ */
export default function ClientLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <WebSocketProvider>
      <ShellInner>{children}</ShellInner>
    </WebSocketProvider>
  );
}
