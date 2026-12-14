"use client";

import { useEffect, useState } from "react";
import { apiFetch, MemoryItem, Persona } from "@/lib/api";

export default function MemoriesPage() {
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [personaId, setPersonaId] = useState<number | "">("");
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [filterType, setFilterType] = useState("");
  const [query, setQuery] = useState("");
  const [newContent, setNewContent] = useState("");
  const [newType, setNewType] = useState<"long_term" | "episodic" | "short_term">("long_term");
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Persona[]>("/api/personas").then((list) => {
      setPersonas(list);
      if (list.length > 0) setPersonaId(list[0].id);
    });
  }, []);

  async function loadMemories() {
    if (personaId === "") return;
    const params = new URLSearchParams();
    if (filterType) params.set("memory_type", filterType);
    if (query.trim()) params.set("q", query.trim());
    const res = await apiFetch<MemoryItem[]>(`/api/memories/${personaId}?${params.toString()}`);
    setMemories(res);
  }

  useEffect(() => {
    loadMemories();
  }, [personaId, filterType]);

  async function handleExtract() {
    if (personaId === "") return;
    const res = await apiFetch<{ extracted_count: number }>(`/api/memories/${personaId}/extract`, {
      method: "POST",
    });
    setStatus(`Extracted ${res.extracted_count} new memories from imported datasets.`);
    loadMemories();
  }

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (personaId === "" || !newContent.trim()) return;
    await apiFetch(`/api/memories/${personaId}`, {
      method: "POST",
      body: JSON.stringify({ memory_type: newType, content: newContent.trim() }),
    });
    setNewContent("");
    loadMemories();
  }

  async function handleDelete(id: number) {
    await apiFetch(`/api/memories/item/${id}`, { method: "DELETE" });
    loadMemories();
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Memory System</h2>
          <p className="text-sm text-zinc-400">
            3-tier memories (Short-term, Long-term, Episodic) with semantic search & source tracking.
          </p>
        </div>
        <div className="flex gap-3">
          <select
            value={personaId}
            onChange={(e) => setPersonaId(Number(e.target.value))}
            className="bg-zinc-950 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
          >
            {personas.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <button
            onClick={handleExtract}
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium"
          >
            Extract from Dataset
          </button>
        </div>
      </div>

      {status && (
        <div className="p-3 rounded-lg bg-emerald-950/60 border border-emerald-800 text-emerald-200 text-sm">
          {status}
        </div>
      )}

      <div className="flex flex-col md:flex-row gap-3">
        <input
          type="text"
          placeholder="Semantic search memories..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && loadMemories()}
          className="flex-1 bg-zinc-950 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
        />
        <select
          value={filterType}
          onChange={(e) => setFilterType(e.target.value)}
          className="bg-zinc-950 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
        >
          <option value="">All Types</option>
          <option value="long_term">Long-term</option>
          <option value="episodic">Episodic</option>
          <option value="short_term">Short-term</option>
        </select>
        <button
          onClick={loadMemories}
          className="bg-zinc-800 hover:bg-zinc-700 px-4 py-2 rounded-lg text-sm"
        >
          Search
        </button>
      </div>

      <form onSubmit={handleAdd} className="bg-zinc-950 border border-zinc-800 rounded-xl p-4 flex gap-3">
        <select
          value={newType}
          onChange={(e) => setNewType(e.target.value as "long_term" | "episodic" | "short_term")}
          className="bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
        >
          <option value="long_term">Long-term</option>
          <option value="episodic">Episodic</option>
          <option value="short_term">Short-term</option>
        </select>
        <input
          type="text"
          placeholder="Add a grounded memory manually..."
          value={newContent}
          onChange={(e) => setNewContent(e.target.value)}
          className="flex-1 bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
        />
        <button
          type="submit"
          className="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm"
        >
          Add
        </button>
      </form>

      <div className="space-y-2">
        {memories.length === 0 ? (
          <p className="text-sm text-zinc-400">No memories found.</p>
        ) : (
          memories.map((m) => (
            <div
              key={m.id}
              className="bg-zinc-950 border border-zinc-800 rounded-xl p-4 flex items-start justify-between gap-4"
            >
              <div>
                <span className="inline-block text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-zinc-800 text-indigo-300 mr-2">
                  {m.memory_type}
                </span>
                <span className="text-sm text-zinc-100">{m.content}</span>
                {m.source_excerpt && (
                  <div className="text-xs text-zinc-500 mt-1">Source: {m.source_excerpt}</div>
                )}
              </div>
              <button
                onClick={() => handleDelete(m.id)}
                className="text-xs text-red-400 hover:text-red-300 shrink-0"
              >
                Delete
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
