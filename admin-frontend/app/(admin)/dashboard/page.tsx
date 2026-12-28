import type { Metadata } from "next";

import { DashboardPage } from "@/features/dashboard-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Dashboard",
  description: "Live academic overview at a glance.",
};

export default function DashboardPageRoute() {
  return <DashboardPage />;
}
