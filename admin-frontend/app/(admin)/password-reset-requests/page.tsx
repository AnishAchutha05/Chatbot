import type { Metadata } from "next";

import { PasswordResetPage } from "@/features/password-reset-page";

export const instant = false;

export const metadata: Metadata = {
  title: "Password Reset Requests",
  description: "Student password reset requests.",
};

export default function PasswordResetPageRoute() {
  return <PasswordResetPage />;
}
