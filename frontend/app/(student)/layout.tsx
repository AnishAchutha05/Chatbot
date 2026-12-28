import type { ReactNode } from "react";

import { StudentGuard } from "@/components/layout/student-guard";

// Auth is resolved client-side (cookie session), so route segments opt out of
// server-render instant-navigation validation.
export const instant = false;

export default function StudentLayout({ children }: { children: ReactNode }) {
  return <StudentGuard>{children}</StudentGuard>;
}