import {
  BookOpen,
  CalendarCheck,
  ClipboardList,
  LayoutDashboard,
  Sparkles,
  UserRound,
  type LucideIcon,
} from "lucide-react";

export type NavItem = {
  title: string;
  href: string;
  icon: LucideIcon;
  description: string;
};

export const STUDENT_NAV_ITEMS: NavItem[] = [
  {
    title: "AI Assistant",
    href: "/assistant",
    icon: Sparkles,
    description: "Ask about attendance, assignments and syllabus.",
  },
  {
    title: "Dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
    description: "Your academic overview at a glance.",
  },
  {
    title: "Attendance",
    href: "/attendance",
    icon: CalendarCheck,
    description: "Overall and subject-wise attendance.",
  },
  {
    title: "Assignments",
    href: "/assignments",
    icon: ClipboardList,
    description: "Upcoming, completed and missed work.",
  },
  {
    title: "Syllabus",
    href: "/syllabus",
    icon: BookOpen,
    description: "Course documents and topic search.",
  },
  {
    title: "My Profile",
    href: "/profile",
    icon: UserRound,
    description: "Student record and account details.",
  },
];

export function getPageMeta(pathname: string): { title: string; description: string } {
  const item = STUDENT_NAV_ITEMS.find(
    (entry) => pathname === entry.href || pathname.startsWith(`${entry.href}/`),
  );
  return {
    title: item?.title ?? "Student Portal",
    description: item?.description ?? "Student Academic Assistant",
  };
}
