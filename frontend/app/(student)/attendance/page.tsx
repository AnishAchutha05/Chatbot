import type { Metadata } from "next";

import { AttendancePage } from "@/features/attendance/attendance-page";

// Auth is resolved client-side (cookie session), so route segments opt out of
// server-render instant-navigation validation.
export const instant = false;

export const metadata: Metadata = {
  title: "Attendance",
  description: "Overall and subject-wise attendance.",
};

export default function AttendanceRoute() {
  return <AttendancePage />;
}