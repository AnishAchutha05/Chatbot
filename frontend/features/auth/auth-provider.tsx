"use client";

import * as React from "react";

import { ApiError } from "@/lib/api/client";
import { ensureCsrfToken } from "@/lib/api/csrf";
import {
  getMe,
  loginRequest,
  logoutRequest,
  refreshSession,
} from "@/services/api/auth";
import type { AuthMe } from "@/types/api";

type AuthStatus = "loading" | "authenticated" | "unauthenticated";

type AuthContextValue = {
  student: AuthMe | null;
  status: AuthStatus;
  login: (usn: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshIdentity: () => Promise<void>;
};

const AuthContext = React.createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [student, setStudent] = React.useState<AuthMe | null>(null);
  const [status, setStatus] = React.useState<AuthStatus>("loading");

  React.useEffect(() => {
    let active = true;

    const onUnauthorized = () => {
      if (!active) return;
      setStudent(null);
      setStatus("unauthenticated");
    };

    window.addEventListener("saa:unauthorized", onUnauthorized);

    async function bootstrap() {
      try {
        await ensureCsrfToken().catch(() => null);

        let me: AuthMe;
        try {
          me = await getMe();
        } catch (error) {
          if (error instanceof ApiError && error.status === 401) {
            await refreshSession();
            me = await getMe();
          } else {
            throw error;
          }
        }

        if (active) {
          setStudent(me);
          setStatus("authenticated");
        }
      } catch {
        if (active) {
          setStudent(null);
          setStatus("unauthenticated");
        }
      }
    }

    void bootstrap();

    return () => {
      active = false;
      window.removeEventListener("saa:unauthorized", onUnauthorized);
    };
  }, []);

  const login = React.useCallback(async (usn: string, password: string) => {
    await loginRequest({ usn: usn.trim(), password });
    const me = await getMe();
    setStudent(me);
    setStatus("authenticated");
  }, []);

  const logout = React.useCallback(async () => {
    try {
      await logoutRequest();
    } catch {
      // Local session is still cleared even if the network request fails.
    } finally {
      setStudent(null);
      setStatus("unauthenticated");
    }
  }, []);

  const refreshIdentity = React.useCallback(async () => {
    try {
      const me = await getMe();
      setStudent(me);
      setStatus("authenticated");
    } catch {
      setStudent(null);
      setStatus("unauthenticated");
    }
  }, []);

  const value = React.useMemo<AuthContextValue>(
    () => ({ student, status, login, logout, refreshIdentity }),
    [student, status, login, logout, refreshIdentity],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = React.useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
