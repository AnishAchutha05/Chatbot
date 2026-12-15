import type { ProviderId } from "./types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

export function getWorkspaceId(): string {
  if (typeof window !== "undefined") {
    const stored = window.localStorage.getItem("aurora_workspace_id");
    if (stored) return stored;
  }
  return process.env.NEXT_PUBLIC_WORKSPACE_ID || "local-workspace";
}

export class ApiError extends Error {
  status: number;
  code?: string;
  details?: unknown;

  constructor(message: string, status: number, code?: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function parseError(res: Response): Promise<never> {
  let message = `Request failed (${res.status})`;
  let code: string | undefined;
  let details: unknown;
  try {
    const data = await res.json();
    if (data?.error?.message) message = data.error.message;
    if (data?.error?.code) code = data.error.code;
    if (data?.error?.details) details = data.error.details;
  } catch {
    // ignore
  }
  throw new ApiError(message, res.status, code, details);
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  headers.set("X-Workspace-Id", getWorkspaceId());
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  if (!res.ok) await parseError(res);
  return (await res.json()) as T;
}

// Provider types (match backend)
export interface ProviderInfo {
  id: ProviderId;
  name: string;
  configured: boolean;
  validated: boolean;
}
export interface ProvidersListResponse { providers: ProviderInfo[] }
export interface ProviderValidationResponse { provider: ProviderId; valid: boolean; message: string }
export interface ProviderConfigureResponse { provider: ProviderId; configured: boolean; validated: boolean; message: string }
export interface ModelInfo { id: string; name: string }
export interface ModelsResponse { provider: ProviderId; models: ModelInfo[] }

// Tavily
export interface TavilyStatusResponse { configured: boolean; validated: boolean; message?: string | null }
export interface TavilyValidationResponse { valid: boolean; message: string }

// Conversations (match backend)
export interface BackendSource {
  title: string;
  url: string;
  snippet?: string | null;
  source_type?: string | null;
  category?: string | null;
  question?: string | null;
  source?: string | null;
}
export interface BackendMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
  sources?: BackendSource[];
}
export interface BackendConversationSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  provider: ProviderId | null;
  model: string | null;
}
export interface BackendConversationDetail extends BackendConversationSummary {
  messages: BackendMessage[];
}
export interface ConversationListResponse { conversations: BackendConversationSummary[] }

export const api = {
  getProviders: () => apiFetch<ProvidersListResponse>("/api/v1/providers"),
  validateProvider: (provider: ProviderId, apiKey: string) =>
    apiFetch<ProviderValidationResponse>(`/api/v1/providers/${provider}/validate`, {
      method: "POST",
      body: JSON.stringify({ api_key: apiKey }),
    }),
  configureProvider: (provider: ProviderId, apiKey: string) =>
    apiFetch<ProviderConfigureResponse>(`/api/v1/providers/${provider}/configure`, {
      method: "POST",
      body: JSON.stringify({ api_key: apiKey }),
    }),
  getModels: (provider: ProviderId) => apiFetch<ModelsResponse>(`/api/v1/providers/${provider}/models`),

  getTavilyStatus: () => apiFetch<TavilyStatusResponse>("/api/v1/settings/tavily"),
  validateTavily: (apiKey: string) =>
    apiFetch<TavilyValidationResponse>("/api/v1/settings/tavily/validate", {
      method: "POST",
      body: JSON.stringify({ api_key: apiKey }),
    }),
  configureTavily: (apiKey: string) =>
    apiFetch<TavilyStatusResponse>("/api/v1/settings/tavily/configure", {
      method: "POST",
      body: JSON.stringify({ api_key: apiKey }),
    }),

  listConversations: () => apiFetch<ConversationListResponse>("/api/v1/conversations"),
  getConversation: (id: string) => apiFetch<BackendConversationDetail>(`/api/v1/conversations/${id}`),
  deleteConversation: (id: string) =>
    apiFetch<{ deleted: boolean }>(`/api/v1/conversations/${id}`, { method: "DELETE" }),
};

// SSE chat streaming
export type ChatSSEEvent =
  | { type: "start"; conversation_id: string; message_id: string }
  | { type: "status"; message: string }
  | { type: "tool_start"; tool: string }
  | { type: "tool_end"; tool: string }
  | { type: "token"; content: string }
  | { type: "final"; conversation_id: string; message_id: string; content: string; sources?: BackendSource[]; tool_usage?: string[] }
  | { type: "error"; code?: string; message: string };

export interface StreamChatArgs {
  message: string;
  conversation_id: string | null;
  provider: ProviderId;
  model: string;
  options: { web_search: boolean };
  signal?: AbortSignal;
  onEvent: (event: ChatSSEEvent) => void;
}

export async function streamChat(args: StreamChatArgs): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/api/v1/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Workspace-Id": getWorkspaceId(),
    },
    body: JSON.stringify({
      message: args.message,
      conversation_id: args.conversation_id,
      provider: args.provider,
      model: args.model,
      options: args.options,
    }),
    signal: args.signal,
  });

  if (!res.ok) await parseError(res);
  if (!res.body) throw new ApiError("Streaming response body is missing.", res.status);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  const flushEventBlock = (block: string) => {
    const lines = block.split(/\r?\n/);
    let eventName = "message";
    const dataLines: string[] = [];
    for (const line of lines) {
      if (line.startsWith("event:")) eventName = line.slice(6).trim();
      else if (line.startsWith("data:")) dataLines.push(line.slice(5).trimStart());
    }
    if (dataLines.length === 0) return;
    const dataStr = dataLines.join("\n");
    try {
      const parsed = JSON.parse(dataStr);
      // Prefer explicit type in payload; fallback to SSE event name.
      const type = (parsed?.type || eventName) as ChatSSEEvent["type"];
      args.onEvent({ ...parsed, type } as ChatSSEEvent);
    } catch {
      // Ignore malformed event
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) !== -1) {
      const block = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      if (block.trim()) flushEventBlock(block);
    }
  }
  // flush remaining
  const tail = buffer.trim();
  if (tail) flushEventBlock(tail);
}
