import type { Metadata } from "next";

import { StudentsPage } from "@/features/students-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Students",
  description: "Student records, status and credentials.",
};

export default function StudentsPageRoute() {
  return <StudentsPage />;
}
