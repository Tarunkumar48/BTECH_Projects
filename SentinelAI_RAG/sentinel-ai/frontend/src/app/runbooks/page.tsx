"use client";

export const dynamic = "force-dynamic";

import { useEffect, useState, useCallback } from "react";
import {
  BookOpen,
  Plus,
  Search,
  Upload,
  Trash2,
  FileText,
  Tag,
} from "lucide-react";
import { cn, formatTime } from "@/lib/utils";
import { getRunbooks, createRunbook, deleteRunbook } from "@/lib/api";
import type { Runbook, RunbookCreate } from "@/types";

export default function RunbooksPage() {
  const [runbooks, setRunbooks] = useState<Runbook[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [selected, setSelected] = useState<Runbook | null>(null);

  /* Form state */
  const [form, setForm] = useState<RunbookCreate>({
    title: "",
    content: "",
    category: "general",
    tags: [],
  });

  const fetchData = useCallback(async () => {
    try {
      const data = await getRunbooks();
      setRunbooks(data);
    } catch {
      /* */
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const filtered = runbooks.filter(
    (r) =>
      r.title.toLowerCase().includes(search.toLowerCase()) ||
      r.category.toLowerCase().includes(search.toLowerCase()),
  );

  const handleCreate = async () => {
    if (!form.title || !form.content) return;
    try {
      await createRunbook(form);
      setForm({ title: "", content: "", category: "general", tags: [] });
      setShowCreate(false);
      await fetchData();
    } catch {
      /* */
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await deleteRunbook(id);
      if (selected?.id === id) setSelected(null);
      await fetchData();
    } catch {
      /* */
    }
  };

  return (
    <div className="max-w-[1200px] mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-sentinel-text">Runbooks</h1>
          <p className="text-sm text-sentinel-text-secondary mt-1">
            Knowledge base for incident diagnosis &amp; resolution
          </p>
        </div>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover text-white text-sm font-medium transition-colors"
        >
          <Plus className="w-4 h-4" /> Add Runbook
        </button>
      </div>

      {/* Create Form */}
      {showCreate && (
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 space-y-4 animate-slide-up">
          <h3 className="text-base font-semibold">Create Runbook</h3>
          <input
            placeholder="Title"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text outline-none focus:border-sentinel-primary transition-colors"
          />
          <div className="flex gap-3">
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text-secondary outline-none"
            >
              <option value="general">General</option>
              <option value="infrastructure">Infrastructure</option>
              <option value="database">Database</option>
              <option value="networking">Networking</option>
              <option value="security">Security</option>
            </select>
          </div>
          <textarea
            placeholder="Runbook content (Markdown supported)"
            value={form.content}
            onChange={(e) => setForm({ ...form, content: e.target.value })}
            rows={8}
            className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text font-mono outline-none focus:border-sentinel-primary transition-colors resize-y"
          />
          <div className="flex justify-end gap-2">
            <button
              onClick={() => setShowCreate(false)}
              className="px-4 py-2 rounded-lg text-sm text-sentinel-text-secondary hover:text-sentinel-text transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleCreate}
              className="px-4 py-2 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover text-white text-sm font-medium transition-colors"
            >
              Create &amp; Ingest
            </button>
          </div>
        </div>
      )}

      {/* Search */}
      <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-sentinel-surface border border-sentinel-border text-sm max-w-sm">
        <Search className="w-4 h-4 text-sentinel-text-muted" />
        <input
          type="text"
          placeholder="Search runbooks…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-transparent outline-none text-sentinel-text placeholder:text-sentinel-text-muted flex-1"
        />
      </div>

      {/* Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {loading ? (
          Array.from({ length: 3 }).map((_, i) => (
            <div
              key={i}
              className="h-36 rounded-xl bg-sentinel-surface border border-sentinel-border animate-shimmer"
            />
          ))
        ) : filtered.length === 0 ? (
          <p className="text-sm text-sentinel-text-muted col-span-full text-center py-12">
            No runbooks yet — click &ldquo;Add Runbook&rdquo; to get started.
          </p>
        ) : (
          filtered.map((rb) => (
            <div
              key={rb.id}
              onClick={() => setSelected(selected?.id === rb.id ? null : rb)}
              className={cn(
                "bg-sentinel-surface border rounded-xl p-5 cursor-pointer transition-all hover:border-sentinel-border-active/50 group",
                selected?.id === rb.id
                  ? "border-sentinel-primary shadow-lg shadow-sentinel-primary/10"
                  : "border-sentinel-border",
              )}
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-sentinel-primary shrink-0" />
                  <h3 className="text-sm font-semibold text-sentinel-text truncate">
                    {rb.title}
                  </h3>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDelete(rb.id);
                  }}
                  className="opacity-0 group-hover:opacity-100 text-sentinel-text-muted hover:text-sentinel-coral transition-all"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
              <p className="text-xs text-sentinel-text-muted line-clamp-2 mb-3">
                {rb.content.slice(0, 150)}…
              </p>
              <div className="flex items-center gap-2">
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-sentinel-elevated text-sentinel-text-secondary border border-sentinel-border">
                  {rb.category}
                </span>
                <span className="text-[10px] text-sentinel-text-muted ml-auto">
                  {formatTime(rb.created_at)}
                </span>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Selected preview */}
      {selected && (
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-6 animate-slide-up">
          <h3 className="text-lg font-semibold mb-4">{selected.title}</h3>
          <div className="prose prose-invert prose-sm max-w-none text-sentinel-text-secondary whitespace-pre-wrap font-mono text-xs leading-relaxed">
            {selected.content}
          </div>
        </div>
      )}
    </div>
  );
}
