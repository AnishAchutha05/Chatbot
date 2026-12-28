import type { Metadata } from "next";

import { AuditLogsPage } from "@/features/audit-logs-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Audit Logs",
  description: "Read-only record of admin actions.",
};

export default function AuditLogsPageRoute() {
  return <AuditLogsPage />;
}
