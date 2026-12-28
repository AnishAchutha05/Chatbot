import { env } from "@/config/env";
import { CSRF_HEADER_NAME, getCsrfToken } from "@/lib/api/client";
import { ensureCsrfToken } from "@/lib/api/csrf";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { authRequest } from "@/services/api/http";
import type { ConversationDetail, ConversationSummary } from "@/types/api";

export type ChatRequestPayload = {
  message: string;
  conversation_id?: number | null;
};

/**
 * Starts a chat request against the backend SSE endpoint.
 * Caller is responsible for reading/parsing the SSE stream.
 */
export async function postChatMessage(
  payload: ChatRequestPayload,
  signal?: AbortSignal,
): Promise<Response> {
  const csrf = getCsrfToken() ?? (await ensureCsrfToken());
  const headers = new Headers({
    "Content-Type": "application/json",
    Accept: "text/event-stream",
  });
  headers.set(CSRF_HEADER_NAME, csrf);

  return fetch(`${env.apiBaseUrl}${API_ENDPOINTS.chat.send}`, {
    method: "POST",
    credentials: "include",
    headers,
    body: JSON.stringify(payload),
    signal,
  });
}

export async function getConversations(): Promise<ConversationSummary[]> {
  return authRequest<ConversationSummary[]>(API_ENDPOINTS.chat.conversations, { method: "GET" });
}

export async function getConversation(conversationId: number): Promise<ConversationDetail> {
  return authRequest<ConversationDetail>(
    API_ENDPOINTS.chat.conversationById(conversationId),
    { method: "GET" },
  );
}

export async function deleteConversation(conversationId: number): Promise<{ message: string }> {
  return authRequest<{ message: string }>(
    API_ENDPOINTS.chat.conversationById(conversationId),
    { method: "DELETE", csrf: true },
  );
}
