"use client";

import { useEffect, useState } from "react";
import { AISettings, apiFetch } from "@/lib/api";

export default function SettingsPage() {
  const [settings, setSettings] = useState<AISettings | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [model, setModel] = useState("");
  const [temperature, setTemperature] = useState(0.7);
  const [topP, setTopP] = useState(0.9);
  const [maxTokens, setMaxTokens] = useState(1024);
  const [contextLength, setContextLength] = useState(8192);
  const [status, setStatus] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{
    connected: boolean;
    models: string[];
    error?: string | null;
  } | null>(null);

  useEffect(() => {
    apiFetch<AISettings>("/api/settings").then((s) => {
      setSettings(s);
      setBaseUrl(s.base_url);
      setModel(s.model);
      setTemperature(s.temperature);
      setTopP(s.top_p);
      setMaxTokens(s.max_tokens);
      setContextLength(s.context_length);
    });
  }, []);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setStatus(null);
    const updated = await apiFetch<AISettings>("/api/settings", {
      method: "PUT",
      body: JSON.stringify({
        base_url: baseUrl,
        model,
        api_key: apiKey || undefined,
        temperature,
        top_p: topP,
        max_tokens: maxTokens,
        context_length: contextLength,
      }),
    });
    setSettings(updated);
    setApiKey("");
    setStatus("Settings saved locally.");
  }

  async function handleTestAI() {
    setTestResult(null);
    const res = await apiFetch<{ connected: boolean; models: string[]; error?: string | null }>(
      "/api/settings/test-ai",
      { method: "POST" }
    );
    setTestResult(res);
  }

  async function handleBackup() {
    const res = await apiFetch<{ backup_path: string }>("/api/settings/backup", {
      method: "POST",
    });
    setStatus(`Local backup created: ${res.backup_path}`);
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Settings</h2>
        <p className="text-sm text-zinc-400">
          Configure KobAI / OpenAI-compatible API, generation parameters, and local backups.
        </p>
      </div>

      <div className="p-4 rounded-xl bg-amber-950/40 border border-amber-800/60 text-amber-200 text-xs">
        Privacy Notice: All datasets, profiles, and memories are stored locally on your computer.
        When you send a chat message to an external AI Provider (such as KobAI), only the active prompt context is transmitted to that provider.
      </div>

      {status && (
        <div className="p-3 rounded-lg bg-emerald-950/60 border border-emerald-800 text-emerald-200 text-sm">
          {status}
        </div>
      )}

      <form onSubmit={handleSave} className="bg-zinc-950 border border-zinc-800 rounded-xl p-6 space-y-4">
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-zinc-400 mb-1">KobAI / OpenAI Base URL</label>
            <input
              type="text"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Model</label>
            <input
              type="text"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs text-zinc-400 mb-1">
            API Key {settings?.has_api_key ? `(Current: ${settings.api_key_masked})` : "(Not set)"}
          </label>
          <input
            type="password"
            placeholder="Enter new API key to update..."
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
          />
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Temperature</label>
            <input
              type="number"
              step="0.05"
              min="0"
              max="2"
              value={temperature}
              onChange={(e) => setTemperature(Number(e.target.value))}
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Top P</label>
            <input
              type="number"
              step="0.05"
              min="0"
              max="1"
              value={topP}
              onChange={(e) => setTopP(Number(e.target.value))}
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Max Tokens</label>
            <input
              type="number"
              step="64"
              min="64"
              value={maxTokens}
              onChange={(e) => setMaxTokens(Number(e.target.value))}
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Context Length</label>
            <input
              type="number"
              step="512"
              min="512"
              value={contextLength}
              onChange={(e) => setContextLength(Number(e.target.value))}
              className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="flex gap-3 pt-2">
          <button
            type="submit"
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium"
          >
            Save Settings
          </button>
          <button
            type="button"
            onClick={handleTestAI}
            className="bg-zinc-800 hover:bg-zinc-700 text-zinc-100 px-4 py-2 rounded-lg text-sm font-medium"
          >
            Test KobAI Connection
          </button>
          <button
            type="button"
            onClick={handleBackup}
            className="bg-zinc-800 hover:bg-zinc-700 text-zinc-100 px-4 py-2 rounded-lg text-sm font-medium ml-auto"
          >
            Create Local Backup
          </button>
        </div>
      </form>

      {testResult && (
        <div
          className={`p-4 rounded-xl border text-sm ${
            testResult.connected
              ? "bg-emerald-950/60 border-emerald-800 text-emerald-200"
              : "bg-red-950/60 border-red-800 text-red-200"
          }`}
        >
          {testResult.connected ? (
            <div>
              Connected! Available models: {testResult.models.slice(0, 8).join(", ") || "OK"}
            </div>
          ) : (
            <div>Connection failed: {testResult.error}</div>
          )}
        </div>
      )}
    </div>
  );
}
