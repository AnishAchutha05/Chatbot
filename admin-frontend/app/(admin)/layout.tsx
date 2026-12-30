import type { ReactNode } from "react";

import { AdminGuard } from "@/components/layout/admin-guard";

export const instant = false;

export default function AdminLayout({ children }: { children: ReactNode }) {
  return <AdminGuard>{children}</AdminGuard>;
}
