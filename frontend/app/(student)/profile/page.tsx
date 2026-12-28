import type { Metadata } from "next";

import { ProfilePage } from "@/features/profile/profile-page";

// Auth is resolved client-side (cookie session), so route segments opt out of
// server-render instant-navigation validation.
export const instant = false;

export const metadata: Metadata = {
  title: "My Profile",
  description: "Your student record and account details.",
};

export default function ProfileRoute() {
  return <ProfilePage />;
}