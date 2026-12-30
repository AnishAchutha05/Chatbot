import { env } from "@/config/env";
import {
  CSRF_COOKIE_NAME,
  CSRF_HEADER_NAME,
  ensureCsrfToken,
  getCsrfToken,
} from "@/lib/api/csrf";

export { CSRF_COOKIE_NAME, CSRF_HEADER_NAME, getCsrfToken };

export class ApiError extends Error {
  status: number;
  detail?: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export type ApiRequestOptions = Omit<RequestInit, "body"> & {
  body?: unknown;
  csrf?: boolean;
  json?: boolean;
};

function buildUrl(path: string): string {
  if (/^https?:\/\//.test(path)) return path;
  return `${env.apiBaseUrl}${path.startsWith("/") ? "" : "/"}${path}`;
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { body, csrf = false, json = true, headers, ...rest } = options;

  const requestHeaders = new Headers(headers);
  if (json && body !== undefined && !requestHeaders.has("Content-Type")) {
    requestHeaders.set("Content-Type", "application/json");
  }
  if (json && !requestHeaders.has("Accept")) {
    requestHeaders.set("Accept", "application/json");
  }
  if (csrf) {
    const token = getCsrfToken() ?? (await ensureCsrfToken());
    requestHeaders.set(CSRF_HEADER_NAME, token);
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path), {
      ...rest,
      method: rest.method ?? (body === undefined ? "GET" : "POST"),
      credentials: "include", // required for HttpOnly cookie auth
      headers: requestHeaders,
      body: body === undefined ? undefined : json ? JSON.stringify(body) : (body as BodyInit),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiError("Unable to reach the server. Please check your connection and try again.", 0);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  const isJson = contentType.includes("application/json");
  const payload = isJson
    ? await response.json().catch(() => null)
    : await response.text().catch(() => null);

  if (!response.ok) {
    const detail =
      payload && typeof payload === "object" && "detail" in (payload as Record<string, unknown>)
        ? (payload as Record<string, unknown>).detail
        : payload;
    const message =
      typeof detail === "string" && detail.trim()
        ? detail
        : `Request failed with status ${response.status}`;
    throw new ApiError(message, response.status, detail);
  }

  return payload as T;
}
