import {
  BookOpen,
  CalendarCheck,
  ClipboardList,
  FileClock,
  LayoutDashboard,
  KeyRound,
  ScrollText,
  UsersRound,
  type LucideIcon,
} from "lucide-react";

export type AdminNavItem = {
  title: string;
  href: string;
  icon: LucideIcon;
  description: string;
};

export const ADMIN_NAV_ITEMS: AdminNavItem[] = [
  {
    title: "Dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
    description: "Live academic overview and admin activity.",
  },
  {
    title: "Students",
    href: "/students",
    icon: UsersRound,
    description: "Student records, status and credentials.",
  },
  {
    title: "Subjects",
    href: "/subjects",
    icon: BookOpen,
    description: "Subjects, semesters and enrollments.",
  },
  {
    title: "Attendance",
    href: "/attendance",
    icon: CalendarCheck,
    description: "Attendance records for enrolled students.",
  },
  {
    title: "Assignments",
    href: "/assignments",
    icon: ClipboardList,
    description: "Assignments and per-student status.",
  },
  {
    title: "Syllabus",
    href: "/syllabus",
    icon: FileClock,
    description: "Syllabus PDF ingestion and active versions.",
  },
  {
    title: "Password Resets",
    href: "/password-reset-requests",
    icon: KeyRound,
    description: "Student password reset requests.",
  },
  {
    title: "Audit Logs",
    href: "/audit-logs",
    icon: ScrollText,
    description: "Read-only record of admin actions.",
  },
];

export function getAdminPageMeta(pathname: string): { title: string; description: string } {
  const item = ADMIN_NAV_ITEMS.find(
    (entry) => pathname === entry.href || pathname.startsWith(`${entry.href}/`),
  );
  if (item) return { title: item.title, description: item.description };
  return { title: "Admin Portal", description: "Private academic administration." };
}
