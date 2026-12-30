import type { Metadata } from "next";

import { DashboardPage } from "@/features/dashboard/dashboard-page";

// Auth is resolved client-side (cookie session), so route segments opt out of
// server-render instant-navigation validation.
export const instant = false;

export const metadata: Metadata = {
  title: "Dashboard",
  description: "Your academic overview at a glance.",
};

export default function DashboardRoute() {
  return <DashboardPage />;
}