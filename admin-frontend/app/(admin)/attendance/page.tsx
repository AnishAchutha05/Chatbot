import type { Metadata } from "next";

import { AttendancePage } from "@/features/attendance-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Attendance",
  description: "Attendance records for enrolled students.",
};

export default function AttendancePageRoute() {
  return <AttendancePage />;
}
