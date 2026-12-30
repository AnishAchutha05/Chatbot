/**
 * Centralized frontend environment configuration.
 * Do not hardcode backend URLs in components/services.
 */
export const env = {
  apiBaseUrl:
    process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ??
    "http://localhost:8000",
} as const;
