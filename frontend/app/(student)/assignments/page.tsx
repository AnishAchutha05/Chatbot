import type { Metadata } from "next";

import { AssignmentsPage } from "@/features/assignments/assignments-page";

// Auth is resolved client-side (cookie session), so route segments opt out of
// server-render instant-navigation validation.
export const instant = false;

export const metadata: Metadata = {
  title: "Assignments",
  description: "Upcoming, completed and missed assignments.",
};

export default function AssignmentsRoute() {
  return <AssignmentsPage />;
}