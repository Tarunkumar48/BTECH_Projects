"use client";

import { useState, useRef, useEffect } from "react";
import {
  Send,
  Sparkles,
  BookOpen,
  User,
  Bot,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { queryRAG } from "@/lib/api";
import type { RAGSource } from "@/types";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: RAGSource[];
}

const STARTER_PROMPTS = [
  "How do I resolve database connection pool exhaustion?",
  "Steps to diagnose a CPU saturation spike above 90%",
  "What causes API P99 latency spikes and how to mitigate?",
  "How do we inspect and fix a production memory leak?",
];

export default function RagChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hello! I am the SentinelAI RAG Assistant. Ask any DevOps, SRE, or incident-response question and I will retrieve relevant excerpts from your indexed runbooks with citations.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({});
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendQuestion = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await queryRAG(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          content: res.answer,
          sources: res.sources,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          content: `Could not reach backend RAG service (${err instanceof Error ? err.message : "unknown error"}). Ensure FastAPI is running on port 8000.`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-[960px] mx-auto h-[calc(100vh-8rem)] flex flex-col gap-4">
      {/* Starter Prompt Chips */}
      <div className="flex flex-wrap gap-2">
        {STARTER_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            onClick={() => sendQuestion(prompt)}
            className="text-xs px-3 py-1.5 rounded-full bg-sentinel-surface hover:bg-sentinel-hover border border-sentinel-border text-sentinel-text-secondary hover:text-sentinel-text transition-colors cursor-pointer"
          >
            {prompt}
          </button>
        ))}
      </div>

      {/* Chat History Window */}
      <div className="flex-1 bg-sentinel-surface border border-sentinel-border rounded-xl p-5 overflow-y-auto space-y-5">
        {messages.map((msg) => {
          const isUser = msg.role === "user";
          const showSources = expandedSources[msg.id] ?? true;

          return (
            <div
              key={msg.id}
              className={cn(
                "flex gap-3 animate-slide-up",
                isUser ? "justify-end" : "justify-start",
              )}
            >
              {!isUser && (
                <div className="w-8 h-8 rounded-lg bg-sentinel-primary/15 border border-sentinel-primary/30 flex items-center justify-center shrink-0 mt-1">
                  <Bot className="w-4 h-4 text-sentinel-primary" />
                </div>
              )}

              <div
                className={cn(
                  "max-w-[82%] rounded-xl px-4 py-3 space-y-3",
                  isUser
                    ? "bg-sentinel-primary text-white"
                    : "bg-sentinel-elevated border border-sentinel-border text-sentinel-text",
                )}
              >
                <p className="text-sm whitespace-pre-wrap leading-relaxed">
                  {msg.content}
                </p>

                {msg.sources && msg.sources.length > 0 && (
                  <div className="pt-2 border-t border-sentinel-border/80">
                    <button
                      onClick={() =>
                        setExpandedSources((prev) => ({
                          ...prev,
                          [msg.id]: !showSources,
                        }))
                      }
                      className="flex items-center gap-1.5 text-xs font-medium text-sentinel-cyan hover:underline cursor-pointer"
                    >
                      <BookOpen className="w-3.5 h-3.5" />
                      {msg.sources.length} Runbook Citations
                      {showSources ? (
                        <ChevronUp className="w-3.5 h-3.5" />
                      ) : (
                        <ChevronDown className="w-3.5 h-3.5" />
                      )}
                    </button>

                    {showSources && (
                      <div className="mt-2.5 space-y-2">
                        {msg.sources.map((src, idx) => (
                          <div
                            key={idx}
                            className="p-2.5 rounded-lg bg-sentinel-base/70 border border-sentinel-border"
                          >
                            <div className="flex items-center justify-between gap-2 mb-1">
                              <span className="text-[11px] font-semibold text-sentinel-primary">
                                {src.title}
                              </span>
                              <span className="text-[10px] font-mono text-sentinel-mint">
                                {Math.min(100, Math.round(src.score * 100))}% match
                              </span>
                            </div>
                            <p className="text-xs text-sentinel-text-secondary line-clamp-3">
                              {src.text}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              {isUser && (
                <div className="w-8 h-8 rounded-lg bg-sentinel-elevated border border-sentinel-border flex items-center justify-center shrink-0 mt-1">
                  <User className="w-4 h-4 text-sentinel-text-secondary" />
                </div>
              )}
            </div>
          );
        })}

        {loading && (
          <div className="flex items-center gap-3 text-xs text-sentinel-text-muted">
            <Sparkles className="w-4 h-4 text-sentinel-primary animate-spin" />
            Searching vector store and reranking runbooks…
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendQuestion(input);
        }}
        className="flex items-center gap-3 bg-sentinel-surface border border-sentinel-border focus-within:border-sentinel-primary rounded-xl px-4 py-3 transition-colors"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about CPU spikes, database locks, memory leaks, or latency…"
          className="flex-1 bg-transparent outline-none text-sm text-sentinel-text placeholder:text-sentinel-text-muted"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover disabled:opacity-50 text-white text-sm font-medium transition-colors cursor-pointer"
        >
          <Send className="w-4 h-4" /> Ask AI
        </button>
      </form>
    </div>
  );
}
