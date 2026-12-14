"use client";

import { useEffect, useState } from "react";
import { apiFetch, Persona, PersonalityProfile } from "@/lib/api";

export default function PersonalityPage() {
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [personaId, setPersonaId] = useState<number | "">("");
  const [profile, setProfile] = useState<PersonalityProfile | null>(null);
  const [customInstructions, setCustomInstructions] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Persona[]>("/api/personas").then((list) => {
      setPersonas(list);
      if (list.length > 0) setPersonaId(list[0].id);
    });
  }, []);

  useEffect(() => {
    if (personaId === "") return;
    setError(null);
    apiFetch<PersonalityProfile>(`/api/personality/${personaId}`)
      .then((p) => {
        setProfile(p);
        setCustomInstructions(p.custom_instructions || "");
      })
      .catch(() => {
        setProfile(null);
        setCustomInstructions("");
      });
  }, [personaId]);

  async function handleBuild() {
    if (personaId === "") return;
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<PersonalityProfile>(`/api/personality/${personaId}/build`, {
        method: "POST",
      });
      setProfile(res);
      setCustomInstructions(res.custom_instructions || "");
      setMsg("Personality profile built from real dataset.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to build profile");
    }
  }

  async function handleSaveInstructions() {
    if (personaId === "") return;
    try {
      const res = await apiFetch<PersonalityProfile>(`/api/personality/${personaId}`, {
        method: "PATCH",
        body: JSON.stringify({ custom_instructions: customInstructions }),
      });
      setProfile(res);
      setMsg("Custom instructions saved.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save");
    }
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Personality Profile</h2>
          <p className="text-sm text-zinc-400">
            Evidence-backed communication style extracted from your Persona&apos;s real messages.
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
            onClick={handleBuild}
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium"
          >
            {profile ? "Rebuild Profile" : "Build Profile"}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-sm">
          {error}
        </div>
      )}
      {msg && (
        <div className="p-3 rounded-lg bg-emerald-950/60 border border-emerald-800 text-emerald-200 text-sm">
          {msg}
        </div>
      )}

      {!profile ? (
        <div className="bg-zinc-950 border border-zinc-800 rounded-xl p-6 text-sm text-zinc-400">
          No personality profile built yet. Import a dataset first, then click &quot;Build Profile&quot;.
        </div>
      ) : (
        <div className="space-y-6">
          <div className="bg-zinc-950 border border-zinc-800 rounded-xl p-6 space-y-3">
            <h3 className="font-semibold">KobAI System Prompt Preview</h3>
            <pre className="bg-zinc-900 p-4 rounded-lg text-xs text-zinc-200 whitespace-pre-wrap">
              {profile.system_prompt_preview}
            </pre>
          </div>

          <div className="bg-zinc-950 border border-zinc-800 rounded-xl p-6 space-y-3">
            <h3 className="font-semibold">Custom Instructions</h3>
            <textarea
              rows={3}
              value={customInstructions}
              onChange={(e) => setCustomInstructions(e.target.value)}
              placeholder="Add extra style notes or boundaries..."
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg p-3 text-sm"
            />
            <button
              onClick={handleSaveInstructions}
              className="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium"
            >
              Save Instructions
            </button>
          </div>

          <div className="bg-zinc-950 border border-zinc-800 rounded-xl p-6 space-y-3">
            <h3 className="font-semibold">Extracted Linguistic Profile (JSON)</h3>
            <pre className="bg-zinc-900 p-4 rounded-lg text-xs text-zinc-300 overflow-x-auto">
              {JSON.stringify(profile.profile, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
