"use client";

import * as React from "react";

import { ApiError, ensureAdminCsrfToken } from "@/lib/api/client";
import {
  adminLoginRequest,
  adminLogoutRequest,
  getAdminMe,
} from "@/services/admin-api";
import type { AdminMe } from "@/types/admin";

type AdminAuthStatus = "loading" | "authenticated" | "unauthenticated";

type AdminAuthContextValue = {
  admin: AdminMe | null;
  status: AdminAuthStatus;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

const AdminAuthContext = React.createContext<AdminAuthContextValue | null>(null);

export function AdminAuthProvider({ children }: { children: React.ReactNode }) {
  const [admin, setAdmin] = React.useState<AdminMe | null>(null);
  const [status, setStatus] = React.useState<AdminAuthStatus>("loading");

  React.useEffect(() => {
    let active = true;

    const onUnauthorized = () => {
      if (!active) return;
      setAdmin(null);
      setStatus("unauthenticated");
    };

    window.addEventListener("saa-admin:unauthorized", onUnauthorized);

    async function bootstrap() {
      try {
        await ensureAdminCsrfToken().catch(() => null);
        const me = await getAdminMe();
        if (active) {
          setAdmin(me);
          setStatus("authenticated");
        }
      } catch (error) {
        if (active) {
          if (!(error instanceof ApiError) || error.status !== 401) {
            // Network/backend issues still surface as unauthenticated; login
            // page shows the concrete error if the operator tries again.
          }
          setAdmin(null);
          setStatus("unauthenticated");
        }
      }
    }

    void bootstrap();

    return () => {
      active = false;
      window.removeEventListener("saa-admin:unauthorized", onUnauthorized);
    };
  }, []);

  const login = React.useCallback(async (username: string, password: string) => {
    await adminLoginRequest({ username: username.trim(), password });
    const me = await getAdminMe();
    setAdmin(me);
    setStatus("authenticated");
  }, []);

  const logout = React.useCallback(async () => {
    try {
      await adminLogoutRequest();
    } catch {
      // Local session state is cleared even if the request fails.
    } finally {
      setAdmin(null);
      setStatus("unauthenticated");
    }
  }, []);

  const value = React.useMemo<AdminAuthContextValue>(
    () => ({ admin, status, login, logout }),
    [admin, status, login, logout],
  );

  return <AdminAuthContext.Provider value={value}>{children}</AdminAuthContext.Provider>;
}

export function useAdminAuth(): AdminAuthContextValue {
  const context = React.useContext(AdminAuthContext);
  if (!context) {
    throw new Error("useAdminAuth must be used within an AdminAuthProvider.");
  }
  return context;
}
