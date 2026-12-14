export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export interface Persona {
  id: number;
  name: string;
  description?: string | null;
  avatar_color: string;
  created_at: string;
  updated_at: string;
}

export interface DashboardStats {
  persona_count: number;
  dataset_count: number;
  message_count: number;
  memory_count: number;
  database_status: string;
  ai_configured: boolean;
}

export interface Dataset {
  id: number;
  persona_id: number;
  name: string;
  source_platform: string;
  file_format: string;
  message_count: number;
  conversation_count: number;
  status: string;
  created_at: string;
}

export interface ImportPreview {
  filename: string;
  detected_platform: string;
  file_format: string;
  total_messages: number;
  total_conversations: number;
  participants: string[];
  sample_messages: {
    sender_name: string;
    content: string;
    timestamp?: string | null;
    conversation_key: string;
  }[];
}

export interface PersonalityProfile {
  id: number;
  persona_id: number;
  profile: Record<string, unknown>;
  evidence: { sample_messages?: { id: number; content: string; timestamp?: string | null }[] };
  custom_instructions?: string | null;
  system_prompt_preview: string;
  updated_at: string;
}

export interface MemoryItem {
  id: number;
  persona_id: number;
  memory_type: "short_term" | "long_term" | "episodic";
  content: string;
  source_message_id?: number | null;
  source_excerpt?: string | null;
  confidence: number;
  created_at: string;
}

export interface ChatSession {
  id: number;
  persona_id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface SessionMessage {
  id: number;
  session_id: number;
  role: "user" | "assistant" | "system";
  content: string;
  memory_ids_json: string;
  created_at: string;
}

export interface AISettings {
  base_url: string;
  model: string;
  has_api_key: boolean;
  api_key_masked: string;
  temperature: number;
  top_p: number;
  max_tokens: number;
  context_length: number;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}
