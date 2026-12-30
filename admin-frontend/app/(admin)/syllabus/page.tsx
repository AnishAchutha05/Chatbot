import type { Metadata } from "next";

import { SyllabusPage } from "@/features/syllabus-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Syllabus",
  description: "Syllabus PDF ingestion and active versions.",
};

export default function SyllabusPageRoute() {
  return <SyllabusPage />;
}
