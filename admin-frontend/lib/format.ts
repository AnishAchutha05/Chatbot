const dateFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  year: "numeric",
});

const dateTimeFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return dateFormatter.format(date);
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return dateTimeFormatter.format(date);
}

export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const rounded = Math.round(value * 10) / 10;
  return `${Number.isInteger(rounded) ? rounded.toFixed(0) : rounded.toFixed(1)}%`;
}

export type DeadlineTone = "upcoming" | "soon" | "today" | "overdue";

export function describeDeadline(deadline: string): { label: string; tone: DeadlineTone } {
  const due = new Date(deadline);
  if (Number.isNaN(due.getTime())) return { label: "No deadline", tone: "upcoming" };

  const now = new Date();
  const diffMs = due.getTime() - now.getTime();
  const diffDays = Math.ceil(diffMs / (1000 * 60 * 60 * 24));

  if (diffMs < 0) {
    const overdueDays = Math.abs(Math.floor(diffMs / (1000 * 60 * 60 * 24)));
    return {
      label: overdueDays === 0 ? "Due earlier today" : `Overdue by ${overdueDays} day${overdueDays === 1 ? "" : "s"}`,
      tone: "overdue",
    };
  }
  if (diffDays <= 0) return { label: "Due today", tone: "today" };
  if (diffDays === 1) return { label: "Due tomorrow", tone: "soon" };
  if (diffDays <= 3) return { label: `Due in ${diffDays} days`, tone: "soon" };
  return { label: `Due in ${diffDays} days`, tone: "upcoming" };
}

export function initials(name: string | null | undefined): string {
  if (!name) return "S";
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "S";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function firstName(name: string | null | undefined): string {
  if (!name) return "Student";
  const first = name.trim().split(/\s+/)[0];
  return first || "Student";
}

export function attendanceTone(percentage: number): {
  label: string;
  tone: "strong" | "watch" | "low";
} {
  if (percentage >= 85) return { label: "Strong", tone: "strong" };
  if (percentage >= 75) return { label: "Watch", tone: "watch" };
  return { label: "Needs attention", tone: "low" };
}

export function errorMessage(error: unknown): string {
  if (error instanceof Error && error.message.trim()) return error.message;
  return "Something went wrong. Please try again.";
}
