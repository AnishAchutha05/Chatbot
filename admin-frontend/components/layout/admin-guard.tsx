"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { AdminSplash } from "@/components/layout/admin-splash";
import { AdminShell } from "@/components/layout/admin-shell";
import { useAdminAuth } from "@/features/auth/admin-auth-provider";

export function AdminGuard({ children }: { children: React.ReactNode }) {
  const { status } = useAdminAuth();
  const router = useRouter();

  React.useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/login");
    }
  }, [status, router]);

  if (status !== "authenticated") {
    return (
      <AdminSplash
        label={status === "unauthenticated" ? "Redirecting to sign in…" : "Checking admin session…"}
      />
    );
  }

  return <AdminShell>{children}</AdminShell>;
}
