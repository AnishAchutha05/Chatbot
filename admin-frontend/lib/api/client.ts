/**
 * Private admin API client.
 *
 * Talks only to the separate admin backend (NEXT_PUBLIC_ADMIN_API_URL).
 * Sessions use HttpOnly admin cookies; mutating requests require the admin
 * CSRF cookie value echoed in the X-CSRF-Token header.
 */

export const ADMIN_API_BASE_URL = (
  process.env.NEXT_PUBLIC_ADMIN_API_URL ?? "http://localhost:8001"
).replace(/\/+$/, "");

const CSRF_COOKIE_NAME = "saa_admin_csrf_token";
const CSRF_HEADER_NAME = "X-CSRF-Token";
const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

export class ApiError extends Error {
  status: number;
  fieldErrors: Record<string, string>;
  detail: string;

  constructor(status: number, detail: string, fieldErrors: Record<string, string> = {}) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.fieldErrors = fieldErrors;
  }
}

export function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const prefix = `${name}=`;
  for (const part of document.cookie.split(";")) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return null;
}

async function parseError(response: Response): Promise<ApiError> {
  let detail = `Request failed (${response.status}).`;
  const fieldErrors: Record<string, string> = {};
  try {
    const data = (await response.json()) as {
      detail?: unknown;
      errors?: Array<{ field?: string; message?: string }>;
    };
    if (typeof data.detail === "string" && data.detail.trim()) {
      detail = data.detail;
    } else if (Array.isArray(data.detail)) {
      detail = "Validation error.";
    }
    if (Array.isArray(data.errors)) {
      for (const item of data.errors) {
        if (item?.field && item?.message) {
          fieldErrors[item.field] = item.message;
        }
      }
      if (Object.keys(fieldErrors).length > 0) {
        detail = Object.values(fieldErrors)[0];
      }
    }
  } catch {
    // Keep generic status message.
  }
  return new ApiError(response.status, detail, fieldErrors);
}

export async function ensureAdminCsrfToken(force = false): Promise<string> {
  if (!force) {
    const existing = readCookie(CSRF_COOKIE_NAME);
    if (existing) return existing;
  }
  const response = await fetch(`${ADMIN_API_BASE_URL}/internal/auth/csrf`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  const data = (await response.json()) as { csrf_token?: string };
  const token = readCookie(CSRF_COOKIE_NAME) ?? data.csrf_token ?? "";
  if (!token) {
    throw new ApiError(500, "Could not initialize the admin CSRF token.");
  }
  return token;
}

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  formData?: FormData;
  skipAuthEvent?: boolean;
};

export async function adminApiFetch<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = { Accept: "application/json" };

  if (!SAFE_METHODS.has(method)) {
    let token = readCookie(CSRF_COOKIE_NAME);
    if (!token) {
      token = await ensureAdminCsrfToken(true);
    }
    headers[CSRF_HEADER_NAME] = token;
  }

  let body: BodyInit | undefined;
  if (options.formData) {
    body = options.formData;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }

  const response = await fetch(`${ADMIN_API_BASE_URL}${path}`, {
    method,
    credentials: "include",
    headers,
    body,
    cache: "no-store",
  });

  if (!response.ok) {
    const error = await parseError(response);
    if (response.status === 401 && !options.skipAuthEvent && typeof window !== "undefined") {
      window.dispatchEvent(new Event("saa-admin:unauthorized"));
    }
    throw error;
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
