"use client";

import { useEffect, useRef, useState } from "react";
import { API_BASE, apiFetch, ChatSession, Persona, SessionMessage } from "@/lib/api";

export default function ChatPage() {
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [personaId, setPersonaId] = useState<number | "">("");
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<SessionMessage[]>([]);
  const [input, setInput] = useState("");
  const [streamingText, setStreamingText] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    apiFetch<Persona[]>("/api/personas").then((list) => {
      setPersonas(list);
      if (list.length > 0) setPersonaId(list[0].id);
    });
  }, []);

  useEffect(() => {
    if (personaId === "") return;
    apiFetch<ChatSession[]>(`/api/chat/sessions?persona_id=${personaId}`).then((list) => {
      setSessions(list);
      setSessionId(list.length > 0 ? list[0].id : null);
    });
  }, [personaId]);

  useEffect(() => {
    if (!sessionId) {
      setMessages([]);
      return;
    }
    apiFetch<SessionMessage[]>(`/api/chat/sessions/${sessionId}/messages`).then(setMessages);
  }, [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingText]);

  async function handleNewSession() {
    if (personaId === "") return;
    const s = await apiFetch<ChatSession>("/api/chat/sessions", {
      method: "POST",
      body: JSON.stringify({ persona_id: personaId, title: "New Conversation" }),
    });
    setSessions((prev) => [s, ...prev]);
    setSessionId(s.id);
  }

  async function handleDeleteSession(id: number) {
    await apiFetch(`/api/chat/sessions/${id}`, { method: "DELETE" });
    setSessions((prev) => prev.filter((s) => s.id !== id));
    if (sessionId === id) setSessionId(null);
  }

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || isSending) return;

    let activeSessionId = sessionId;
    if (!activeSessionId && personaId !== "") {
      const s = await apiFetch<ChatSession>("/api/chat/sessions", {
        method: "POST",
        body: JSON.stringify({ persona_id: personaId, title: input.trim().slice(0, 40) }),
      });
      setSessions((prev) => [s, ...prev]);
      setSessionId(s.id);
      activeSessionId = s.id;
    }
    if (!activeSessionId) return;

    const userText = input.trim();
    setInput("");
    setError(null);
    setIsSending(true);
    setStreamingText("");

    const tempUser: SessionMessage = {
      id: Date.now(),
      session_id: activeSessionId,
      role: "user",
      content: userText,
      memory_ids_json: "[]",
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUser]);

    try {
      const res = await fetch(`${API_BASE}/api/chat/sessions/${activeSessionId}/send`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: userText, stream: true }),
      });
      if (!res.ok || !res.body) {
        throw new Error(`HTTP ${res.status}`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let acc = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        for (const line of chunk.split("\n")) {
          if (!line.startsWith("data: ")) continue;
          const payload = JSON.parse(line.slice(6));
          if (payload.error) throw new Error(payload.error);
          if (payload.token) {
            acc += payload.token;
            setStreamingText(acc);
          }
        }
      }
      setStreamingText("");
      const refreshed = await apiFetch<SessionMessage[]>(
        `/api/chat/sessions/${activeSessionId}/messages`
      );
      setMessages(refreshed);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setIsSending(false);
    }
  }

  return (
    <div className="h-[calc(100vh-4rem)] flex gap-4 max-w-6xl mx-auto">
      <div className="w-64 shrink-0 bg-zinc-950 border border-zinc-800 rounded-xl p-3 flex flex-col gap-3">
        <select
          value={personaId}
          onChange={(e) => setPersonaId(Number(e.target.value))}
          className="bg-zinc-900 border border-zinc-700 rounded-lg px-2.5 py-2 text-sm"
        >
          {personas.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <button
          onClick={handleNewSession}
          className="bg-indigo-600 hover:bg-indigo-500 text-white py-2 rounded-lg text-sm font-medium"
        >
          + New Conversation
        </button>
        <div className="flex-1 overflow-y-auto space-y-1">
          {sessions.map((s) => (
            <div
              key={s.id}
              onClick={() => setSessionId(s.id)}
              className={`px-3 py-2 rounded-lg text-xs cursor-pointer flex items-center justify-between ${
                s.id === sessionId ? "bg-zinc-800 text-white" : "text-zinc-400 hover:bg-zinc-900"
              }`}
            >
              <span className="truncate">{s.title}</span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDeleteSession(s.id);
                }}
                className="text-zinc-500 hover:text-red-400 ml-2"
              >
                ×
              </button>
            </div>
          ))}
        </div>
      </div>

      <div className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl flex flex-col">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[75%] rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap ${
                  m.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "bg-zinc-800 text-zinc-100"
                }`}
              >
                {m.content}
              </div>
            </div>
          ))}
          {streamingText && (
            <div className="flex justify-start">
              <div className="max-w-[75%] rounded-2xl px-4 py-2.5 text-sm bg-zinc-800 text-zinc-100 whitespace-pre-wrap">
                {streamingText}
              </div>
            </div>
          )}
          {isSending && !streamingText && (
            <div className="text-xs text-zinc-400 italic">Typing...</div>
          )}
          {error && (
            <div className="p-3 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-xs">
              {error}
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={handleSend} className="p-4 border-t border-zinc-800 flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="พิมพ์ข้อความ..."
            className="flex-1 bg-zinc-900 border border-zinc-700 rounded-xl px-4 py-2.5 text-sm"
          />
          <button
            type="submit"
            disabled={isSending || !input.trim()}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-5 py-2.5 rounded-xl text-sm font-medium"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
