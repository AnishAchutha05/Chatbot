import { apiRequest } from "@/lib/api/client";
import { ensureCsrfToken } from "@/lib/api/csrf";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import type { AuthMe } from "@/types/api";

export type LoginPayload = {
  usn: string;
  password: string;
};

export type PasswordResetRequestPayload = {
  usn: string;
  new_password: string;
};

export async function getMe(): Promise<AuthMe> {
  return apiRequest<AuthMe>(API_ENDPOINTS.auth.me, { method: "GET" });
}

export async function loginRequest(payload: LoginPayload): Promise<{ message: string }> {
  await ensureCsrfToken();
  return apiRequest<{ message: string }>(API_ENDPOINTS.auth.login, {
    method: "POST",
    csrf: true,
    body: payload,
  });
}

export async function submitPasswordResetRequest(
  payload: PasswordResetRequestPayload,
): Promise<{ message: string }> {
  await ensureCsrfToken();
  return apiRequest<{ message: string }>(API_ENDPOINTS.auth.passwordResetRequest, {
    method: "POST",
    csrf: true,
    body: payload,
  });
}

export async function refreshSession(): Promise<{ message: string }> {
  await ensureCsrfToken();
  return apiRequest<{ message: string }>(API_ENDPOINTS.auth.refresh, {
    method: "POST",
    csrf: true,
  });
}

export async function logoutRequest(): Promise<{ message: string }> {
  await ensureCsrfToken();
  return apiRequest<{ message: string }>(API_ENDPOINTS.auth.logout, {
    method: "POST",
    csrf: true,
  });
}
