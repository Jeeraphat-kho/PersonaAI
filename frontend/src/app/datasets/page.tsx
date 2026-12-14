"use client";

import { useEffect, useState } from "react";
import { apiFetch, Dataset, ImportPreview, Persona } from "@/lib/api";

export default function DatasetsPage() {
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [personaId, setPersonaId] = useState<number | "">("");
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [platform, setPlatform] = useState("auto");
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [targetSenders, setTargetSenders] = useState<string[]>([]);
  const [datasetName, setDatasetName] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Persona[]>("/api/personas").then((list) => {
      setPersonas(list);
      if (list.length > 0) setPersonaId(list[0].id);
    });
  }, []);

  useEffect(() => {
    if (personaId !== "") {
      apiFetch<Dataset[]>(`/api/datasets?persona_id=${personaId}`).then(setDatasets);
    }
  }, [personaId]);

  async function handlePreview(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setError(null);
    setStatusMsg("Analyzing file...");
    const form = new FormData();
    form.append("file", file);
    form.append("preferred_platform", platform);
    try {
      const res = await apiFetch<ImportPreview>("/api/datasets/preview", {
        method: "POST",
        body: form,
      });
      setPreview(res);
      setDatasetName(file.name.replace(/\.[^.]+$/, ""));
      setTargetSenders([]);
      setStatusMsg(null);
    } catch (err) {
      setStatusMsg(null);
      setError(err instanceof Error ? err.message : "Preview failed");
    }
  }

  async function handleConfirmImport() {
    if (!file || !preview) return;
    if (personaId === "") {
      setError("Please create or select a Persona on the Dashboard first.");
      return;
    }
    setError(null);
    setStatusMsg("Importing messages...");
    const form = new FormData();
    form.append("file", file);
    form.append("persona_id", String(personaId));
    form.append("dataset_name", datasetName || file.name);
    form.append("target_senders_json", JSON.stringify(targetSenders));
    form.append("preferred_platform", platform);

    try {
      const res = await apiFetch<{ imported_count: number; duplicate_count: number }>(
        "/api/datasets/import",
        { method: "POST", body: form }
      );
      setStatusMsg(
        `Imported ${res.imported_count} messages (${res.duplicate_count} duplicates skipped).`
      );
      setPreview(null);
      setFile(null);
      const updated = await apiFetch<Dataset[]>(`/api/datasets?persona_id=${personaId}`);
      setDatasets(updated);
    } catch (err) {
      setStatusMsg(null);
      setError(err instanceof Error ? err.message : "Import failed");
    }
  }

  async function handleDelete(id: number) {
    if (!confirm("Delete this dataset?")) return;
    await apiFetch(`/api/datasets/${id}`, { method: "DELETE" });
    if (personaId !== "") {
      setDatasets(await apiFetch<Dataset[]>(`/api/datasets?persona_id=${personaId}`));
    }
  }

  function toggleSender(sender: string) {
    setTargetSenders((prev) =>
      prev.includes(sender) ? prev.filter((s) => s !== sender) : [...prev, sender]
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Dataset Management</h2>
          <p className="text-sm text-zinc-400">
            Import chat exports (JSON, JSONL, CSV, TXT, HTML, ZIP) from LINE, ChatGPT, Discord, Telegram, WhatsApp, or Messenger.
          </p>
        </div>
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
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-sm">
          {error}
        </div>
      )}
      {statusMsg && (
        <div className="p-3 rounded-lg bg-indigo-950/60 border border-indigo-800 text-indigo-200 text-sm">
          {statusMsg}
        </div>
      )}

      <form
        onSubmit={handlePreview}
        className="bg-zinc-950 border border-zinc-800 rounded-xl p-6 space-y-4"
      >
        <h3 className="font-semibold">1. Upload & Preview Chat File</h3>
        <div className="flex flex-col md:flex-row gap-3 items-center">
          <input
            type="file"
            accept=".json,.jsonl,.csv,.txt,.html,.htm,.zip"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="text-sm text-zinc-300 flex-1"
            required
          />
          <select
            value={platform}
            onChange={(e) => setPlatform(e.target.value)}
            className="bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
          >
            <option value="auto">Auto-detect Platform</option>
            <option value="line">LINE</option>
            <option value="chatgpt">ChatGPT</option>
            <option value="discord">Discord</option>
            <option value="telegram">Telegram</option>
            <option value="whatsapp">WhatsApp</option>
            <option value="messenger">Messenger</option>
            <option value="generic">Generic</option>
          </select>
          <button
            type="submit"
            disabled={!file}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-4 py-2 rounded-lg text-sm font-medium"
          >
            Preview File
          </button>
        </div>
      </form>

      {preview && (
        <div className="bg-zinc-950 border border-indigo-800 rounded-xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">
              2. Map Target Persona ({preview.detected_platform.toUpperCase()} · {preview.total_messages} messages)
            </h3>
            <button
              onClick={() => setPreview(null)}
              className="text-xs text-zinc-400 hover:text-zinc-200"
            >
              Cancel
            </button>
          </div>

          <div>
            <label className="block text-xs text-zinc-400 mb-1">Dataset Name</label>
            <input
              type="text"
              value={datasetName}
              onChange={(e) => setDatasetName(e.target.value)}
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            />
          </div>

          <div>
            <div className="text-xs text-zinc-400 mb-2">
              Select which sender(s) belong to the Target Persona:
            </div>
            <div className="flex flex-wrap gap-2">
              {preview.participants.map((sender) => {
                const selected = targetSenders.includes(sender);
                return (
                  <button
                    key={sender}
                    type="button"
                    onClick={() => toggleSender(sender)}
                    className={`px-3 py-1.5 rounded-full text-xs font-medium border ${
                      selected
                        ? "bg-indigo-600 border-indigo-500 text-white"
                        : "bg-zinc-900 border-zinc-700 text-zinc-300"
                    }`}
                  >
                    {sender}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="max-h-48 overflow-y-auto bg-zinc-900 rounded-lg p-3 space-y-1.5 text-xs">
            {preview.sample_messages.map((m, i) => (
              <div key={i} className="text-zinc-300">
                <span className="font-semibold text-indigo-400">{m.sender_name}:</span> {m.content}
              </div>
            ))}
          </div>

          <button
            onClick={handleConfirmImport}
            className="bg-emerald-600 hover:bg-emerald-500 text-white px-4 py-2 rounded-lg text-sm font-medium"
          >
            Confirm & Import Dataset
          </button>
        </div>
      )}

      <section className="space-y-3">
        <h3 className="font-semibold">Imported Datasets</h3>
        {datasets.length === 0 ? (
          <p className="text-sm text-zinc-400">No datasets imported for this Persona yet.</p>
        ) : (
          <div className="space-y-2">
            {datasets.map((d) => (
              <div
                key={d.id}
                className="bg-zinc-950 border border-zinc-800 rounded-xl p-4 flex items-center justify-between"
              >
                <div>
                  <div className="font-medium">{d.name}</div>
                  <div className="text-xs text-zinc-400">
                    {d.source_platform} ({d.file_format}) · {d.message_count} messages · {d.conversation_count} conversations
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(d.id)}
                  className="text-xs text-red-400 hover:text-red-300"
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
