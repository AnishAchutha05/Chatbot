import type { Metadata } from "next";

import { AssignmentsPage } from "@/features/assignments-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Assignments",
  description: "Assignments and per-student status.",
};

export default function AssignmentsPageRoute() {
  return <AssignmentsPage />;
}
