"use client";

import { useEffect, useState } from "react";
import { apiFetch, DashboardStats, Persona } from "@/lib/api";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function loadData() {
    try {
      const [s, p] = await Promise.all([
        apiFetch<DashboardStats>("/api/settings/dashboard"),
        apiFetch<Persona[]>("/api/personas"),
      ]);
      setStats(s);
      setPersonas(p);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to connect to backend");
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  async function handleCreatePersona(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    try {
      await apiFetch<Persona>("/api/personas", {
        method: "POST",
        body: JSON.stringify({ name: name.trim(), description: description.trim() || null }),
      });
      setName("");
      setDescription("");
      loadData();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create persona");
    }
  }

  async function handleDeletePersona(id: number) {
    if (!confirm("Delete this Persona and all its datasets, profile, and memories?")) return;
    await apiFetch(`/api/personas/${id}`, { method: "DELETE" });
    loadData();
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      <div>
        <h2 className="text-2xl font-bold">Dashboard</h2>
        <p className="text-sm text-zinc-400 mt-1">
          Overview of your local Personal Replicas, imported messages, and memories.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Personas" value={stats?.persona_count ?? "—"} />
        <StatCard label="Imported Messages" value={stats?.message_count ?? "—"} />
        <StatCard label="Memories" value={stats?.memory_count ?? "—"} />
        <StatCard
          label="AI Backend"
          value={stats ? (stats.ai_configured ? "Configured" : "Not Set") : "—"}
          sub={`DB: ${stats?.database_status ?? "..."}`}
        />
      </div>

      <section className="bg-zinc-950 border border-zinc-800 rounded-xl p-6 space-y-4">
        <h3 className="text-lg font-semibold">Create New Persona</h3>
        <form onSubmit={handleCreatePersona} className="flex flex-col md:flex-row gap-3">
          <input
            type="text"
            placeholder="Persona name (e.g. เพื่อนสนิท, Mint)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="flex-1 bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            required
          />
          <input
            type="text"
            placeholder="Short description (optional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="flex-1 bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium"
          >
            Create Persona
          </button>
        </form>
      </section>

      <section className="space-y-3">
        <h3 className="text-lg font-semibold">Your Personas</h3>
        {personas.length === 0 ? (
          <p className="text-sm text-zinc-400">No personas yet. Create one above to get started.</p>
        ) : (
          <div className="grid md:grid-cols-2 gap-4">
            {personas.map((p) => (
              <div
                key={p.id}
                className="bg-zinc-950 border border-zinc-800 rounded-xl p-4 flex items-center justify-between"
              >
                <div>
                  <div className="font-semibold">{p.name}</div>
                  {p.description && <div className="text-xs text-zinc-400 mt-1">{p.description}</div>}
                </div>
                <button
                  onClick={() => handleDeletePersona(p.id)}
                  className="text-xs text-red-400 hover:text-red-300 px-2 py-1"
                >
                  Delete
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function StatCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="bg-zinc-950 border border-zinc-800 rounded-xl p-4">
      <div className="text-xs text-zinc-400">{label}</div>
      <div className="text-2xl font-bold mt-1">{value}</div>
      {sub && <div className="text-xs text-zinc-500 mt-1">{sub}</div>}
    </div>
  );
}
