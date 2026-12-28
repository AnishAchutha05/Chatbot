import { apiRequest, ApiError, type ApiRequestOptions } from "@/lib/api/client";
import { refreshSession } from "@/services/api/auth";

let inflightRefresh: Promise<boolean> | null = null;

/** Single-flight refresh so parallel 401s share one rotation request. */
export async function tryRefreshSession(): Promise<boolean> {
  if (!inflightRefresh) {
    inflightRefresh = refreshSession()
      .then(() => true)
      .catch(() => false)
      .finally(() => {
        inflightRefresh = null;
      });
  }
  return inflightRefresh;
}

function notifyUnauthorized() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("saa:unauthorized"));
  }
}

/**
 * Authenticated API request with a single transparent refresh-and-retry on 401.
 * Dispatches `saa:unauthorized` when the session cannot be recovered.
 */
export async function authRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  try {
    return await apiRequest<T>(path, options);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401 && !options.signal?.aborted) {
      const refreshed = await tryRefreshSession();
      if (refreshed) {
        try {
          return await apiRequest<T>(path, options);
        } catch (retryError) {
          if (retryError instanceof ApiError && retryError.status === 401) {
            notifyUnauthorized();
          }
          throw retryError;
        }
      }
      notifyUnauthorized();
    }
    throw error;
  }
}
