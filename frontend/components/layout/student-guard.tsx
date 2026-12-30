"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { AuthSplash } from "@/components/layout/auth-splash";
import { StudentShell } from "@/components/layout/student-shell";
import { useAuth } from "@/features/auth/auth-provider";

export function StudentGuard({ children }: { children: React.ReactNode }) {
  const { status } = useAuth();
  const router = useRouter();

  React.useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/login");
    }
  }, [status, router]);

  if (status !== "authenticated") {
    return (
      <AuthSplash
        label={status === "unauthenticated" ? "Redirecting to sign in…" : "Checking your session…"}
      />
    );
  }

  return <StudentShell>{children}</StudentShell>;
}
