import { env } from "@/config/env";
import { API_ENDPOINTS } from "@/lib/api/endpoints";

export const CSRF_COOKIE_NAME = "saa_csrf_token";
export const CSRF_HEADER_NAME = "X-CSRF-Token";

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const prefix = `${name}=`;
  const parts = document.cookie.split(";").map((part) => part.trim());
  for (const part of parts) {
    if (part.startsWith(prefix)) {
      return decodeURIComponent(part.slice(prefix.length));
    }
  }
  return null;
}

export function getCsrfToken(): string | null {
  return getCookie(CSRF_COOKIE_NAME);
}

let inflightCsrf: Promise<string> | null = null;

/**
 * Ensures a double-submit CSRF cookie/token is available before a
 * state-changing request. Uses the backend `/auth/csrf` bootstrap endpoint.
 */
export async function ensureCsrfToken(): Promise<string> {
  const existing = getCsrfToken();
  if (existing) return existing;

  if (!inflightCsrf) {
    inflightCsrf = (async () => {
      let response: Response;
      try {
        response = await fetch(`${env.apiBaseUrl}${API_ENDPOINTS.auth.csrf}`, {
          method: "GET",
          credentials: "include",
          headers: { Accept: "application/json" },
        });
      } catch {
        throw new Error("Unable to reach the server. Please try again.");
      }

      if (!response.ok) {
        throw new Error("Could not initialize a secure session. Please try again.");
      }

      let payload: { csrf_token?: string } | null = null;
      try {
        payload = (await response.json()) as { csrf_token?: string };
      } catch {
        payload = null;
      }

      const token = getCsrfToken() ?? payload?.csrf_token ?? null;
      if (!token) {
        throw new Error("Could not initialize a secure session. Please try again.");
      }
      return token;
    })().finally(() => {
      inflightCsrf = null;
    });
  }

  return inflightCsrf;
}
