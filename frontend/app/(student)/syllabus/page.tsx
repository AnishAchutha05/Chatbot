import type { Metadata } from "next";

import { SyllabusPage } from "@/features/syllabus/syllabus-page";

// Auth is resolved client-side (cookie session), so route segments opt out of
// server-render instant-navigation validation.
export const instant = false;

export const metadata: Metadata = {
  title: "Syllabus",
  description: "Course syllabus documents and topic search.",
};

export default function SyllabusRoute() {
  return <SyllabusPage />;
}