import type { Metadata } from "next";

import { SubjectsPage } from "@/features/subjects-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Subjects",
  description: "Subjects, semesters and enrollments.",
};

export default function SubjectsPageRoute() {
  return <SubjectsPage />;
}
