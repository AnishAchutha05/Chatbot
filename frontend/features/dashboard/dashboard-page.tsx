"use client";

import Link from "next/link";
import {
  ArrowRightIcon,
  ArrowUpRightIcon,
  BookOpenIcon,
  CalendarCheckIcon,
  CheckCircle2Icon,
  ClipboardListIcon,
  ClockIcon,
  MegaphoneIcon,
  SparklesIcon,
} from "lucide-react";

import { PixelCloudHero, PixelStar } from "@/components/brand/pixel-logo";
import { AttendanceDonut } from "@/components/charts/attendance-donut";
import { ErrorPanel } from "@/components/common/error-panel";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsyncResource } from "@/hooks/use-async-resource";
import {
  attendanceTone,
  describeDeadline,
  firstName,
  formatDate,
  formatPercent,
} from "@/lib/format";
import { getAssignments, getOverallAttendance } from "@/services/api/academics";
import { getStudentAcademic, getStudentProfile } from "@/services/api/student";
import type {
  Assignment,
  OverallAttendance,
  StudentAcademic,
  StudentProfile,
} from "@/types/api";

type DashboardData = {
  profile: StudentProfile;
  academic: StudentAcademic;
  attendance: OverallAttendance;
  assignments: Assignment[];
};

function DashboardSkeleton() {
  return (
    <div className="space-y-5" aria-label="Loading dashboard">
      <Skeleton className="h-52 w-full rounded-2xl border-[1.5px] border-black/60 bg-white/80" />
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {[0, 1, 2, 3].map((item) => (
          <Skeleton key={item} className="h-32 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
        ))}
      </div>
      <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
        <Skeleton className="h-80 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
        <Skeleton className="h-80 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
      </div>
    </div>
  );
}

function StatCard({
  href,
  label,
  value,
  hint,
  icon: Icon,
  iconClassName,
}: {
  href: string;
  label: string;
  value: string;
  hint: string;
  icon: typeof CalendarCheckIcon;
  iconClassName: string;
}) {
  return (
    <Link
      href={href}
      className="tactile-card group flex flex-col p-4 transition-all hover:-translate-y-0.5 hover:shadow-[4px_4px_0_0_rgba(64,62,61,0.16)] focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/60"
    >
      <div className="flex items-start justify-between gap-2">
        <p className="eyebrow">{label}</p>
        <span
          className={`flex size-8 shrink-0 items-center justify-center rounded-lg border border-black ${iconClassName}`}
        >
          <Icon className="size-4" aria-hidden="true" />
        </span>
      </div>
      <p className="mt-3 font-display text-4xl leading-none text-foreground">{value}</p>
      <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{hint}</p>
      <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-foreground/80 group-hover:text-foreground">
        View details
        <ArrowUpRightIcon className="size-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" aria-hidden="true" />
      </span>
    </Link>
  );
}

function attendanceBarClass(percentage: number): string {
  const tone = attendanceTone(percentage).tone;
  if (tone === "strong") return "bg-sage";
  if (tone === "watch") return "bg-accent";
  return "bg-terracotta";
}

export function DashboardPage() {
  const { data, loading, error, reload } = useAsyncResource<DashboardData>(async () => {
    const [profile, academic, attendance, assignments] = await Promise.all([
      getStudentProfile(),
      getStudentAcademic(),
      getOverallAttendance(),
      getAssignments(),
    ]);
    return { profile, academic, attendance, assignments };
  }, "dashboard");

  if (loading) return <DashboardSkeleton />;
  if (error || !data) {
    return (
      <ErrorPanel
        title="We couldn’t load your dashboard"
        error={error}
        onRetry={reload}
        className="mt-2"
      />
    );
  }

  const { profile, academic, attendance, assignments } = data;

  const upcoming = assignments
    .filter((assignment) => assignment.status === "upcoming")
    .sort((a, b) => new Date(a.deadline).getTime() - new Date(b.deadline).getTime());
  const completed = assignments.filter((assignment) => assignment.status === "completed");
  const missed = assignments.filter((assignment) => assignment.status === "missed");
  const recent = [...assignments]
    .sort((a, b) => new Date(b.announced_at).getTime() - new Date(a.announced_at).getTime())
    .slice(0, 4);
  const nearestUpcoming = upcoming[0];
  const subjects = attendance.subjects;
  const previewSubjects = subjects.slice(0, 4);

  return (
    <div className="space-y-5">
      {/* Editorial welcome hero */}
      <section className="tactile-card-strong relative overflow-hidden p-5 sm:p-7">
        <div className="pointer-events-none absolute -top-6 -right-6 size-32 rounded-full bg-accent/45" aria-hidden="true" />
        <div className="pointer-events-none absolute top-4 right-4 hidden w-48 opacity-80 lg:block">
          <PixelCloudHero className="w-full" />
        </div>
        <div className="relative grid gap-5 lg:grid-cols-[1.35fr_0.65fr] lg:items-center">
          <div>
            <p className="eyebrow flex items-center gap-2">
              <PixelStar className="size-3.5" aria-hidden="true" />
              Student dashboard
            </p>
            <h2 className="mt-2 max-w-xl font-display text-4xl leading-[1.08] text-foreground sm:text-[2.85rem]">
              Welcome back,{" "}
              <span className="highlight-word">{firstName(profile.name)}.</span>
            </h2>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-muted-foreground">
              {academic.branch_name} · Semester {academic.semester_number} · Academic year{" "}
              {academic.academic_year_start}–{academic.academic_year_end}
            </p>
            <div className="mt-5 flex flex-wrap gap-2.5">
              <Link
                href="/assistant"
                className="inline-flex h-10 items-center gap-2 rounded-xl border-[1.5px] border-black bg-accent px-4 text-sm font-semibold text-foreground shadow-[2px_2px_0_0_#000] transition-all hover:bg-[#ffe14d] active:translate-x-[1px] active:translate-y-[1px] active:shadow-[1px_1px_0_0_#000]"
              >
                <SparklesIcon className="size-4" aria-hidden="true" />
                Ask the AI Assistant
              </Link>
              <Link
                href="/assignments"
                className="inline-flex h-10 items-center gap-2 rounded-xl border-[1.5px] border-black bg-white px-4 text-sm font-semibold text-foreground shadow-[2px_2px_0_0_rgba(64,62,61,0.16)] transition-all hover:bg-ivory"
              >
                <ClipboardListIcon className="size-4" aria-hidden="true" />
                View assignments
              </Link>
            </div>
          </div>

          <div className="relative rounded-2xl border-[1.5px] border-black bg-ivory/90 p-4 shadow-[2px_2px_0_0_rgba(64,62,61,0.12)] backdrop-blur-[2px]">
            <p className="eyebrow">Student record</p>
            <p className="mt-1.5 font-display text-2xl leading-tight text-foreground">
              {profile.name}
            </p>
            <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2.5 text-sm">
              <div>
                <dt className="text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">USN</dt>
                <dd className="mt-0.5 font-semibold">{profile.usn}</dd>
              </div>
              <div>
                <dt className="text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">Semester</dt>
                <dd className="mt-0.5 font-semibold">{academic.semester_number}</dd>
              </div>
              <div className="col-span-2">
                <dt className="text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">Branch</dt>
                <dd className="mt-0.5 font-semibold">
                  {academic.branch_name}{" "}
                  <span className="font-normal text-muted-foreground">({academic.branch_code})</span>
                </dd>
              </div>
            </dl>
            <p className="mt-3 border-t border-black/10 pt-2.5 text-xs text-muted-foreground">
              Serial no. {profile.serial_number ?? "—"}
            </p>
          </div>
        </div>
      </section>

      {/* Summary stats */}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          href="/attendance"
          label="Overall attendance"
          value={formatPercent(attendance.overall_attendance_percentage)}
          hint={`${attendance.total_attended_classes} of ${attendance.total_classes} classes attended`}
          icon={CalendarCheckIcon}
          iconClassName="bg-accent/70"
        />
        <StatCard
          href="/assignments"
          label="Upcoming work"
          value={String(upcoming.length)}
          hint={
            nearestUpcoming
              ? `Next: ${nearestUpcoming.subject_code} · ${describeDeadline(nearestUpcoming.deadline).label.toLowerCase()}`
              : "No upcoming deadlines right now"
          }
          icon={ClockIcon}
          iconClassName="bg-sage-soft"
        />
        <StatCard
          href="/assignments"
          label="Completed"
          value={String(completed.length)}
          hint={
            missed.length > 0
              ? `${missed.length} missed assignment${missed.length === 1 ? "" : "s"} to review`
              : "Nothing marked as missed"
          }
          icon={CheckCircle2Icon}
          iconClassName="bg-blue-grey-soft"
        />
        <StatCard
          href="/syllabus"
          label="Enrolled subjects"
          value={String(subjects.length)}
          hint="Across your current semester"
          icon={BookOpenIcon}
          iconClassName="bg-cream-deep"
        />
      </div>

      {/* Attendance snapshot + upcoming deadlines */}
      <div className="grid gap-4 lg:grid-cols-[1.08fr_0.92fr]">
        <Card>
          <CardHeader className="flex-row items-start justify-between gap-3">
            <div>
              <CardTitle>Attendance snapshot</CardTitle>
              <CardDescription>Overall and subject-wise progress.</CardDescription>
            </div>
            <Link
              href="/attendance"
              className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-foreground underline-offset-4 hover:underline"
            >
              Details
              <ArrowRightIcon className="size-3.5" aria-hidden="true" />
            </Link>
          </CardHeader>
          <CardContent>
            {subjects.length === 0 ? (
              <div className="rounded-xl border border-dashed border-black/20 bg-ivory/60 p-5 text-center text-sm text-muted-foreground">
                No attendance records have been published yet.
              </div>
            ) : (
              <div className="flex flex-col items-center gap-5 sm:flex-row sm:items-center">
                <AttendanceDonut percentage={attendance.overall_attendance_percentage} />
                <div className="w-full min-w-0 flex-1 space-y-3">
                  <div className="flex items-baseline justify-between gap-2">
                    <p className="text-sm font-semibold">
                      {attendance.total_attended_classes} / {attendance.total_classes} classes
                    </p>
                    <Badge
                      variant="outline"
                      className={
                        attendanceTone(attendance.overall_attendance_percentage).tone === "strong"
                          ? "border-sage/40 bg-sage-soft text-foreground"
                          : attendanceTone(attendance.overall_attendance_percentage).tone === "watch"
                            ? "border-black/30 bg-accent/60 text-foreground"
                            : "border-terracotta/30 bg-terracotta-soft text-terracotta"
                      }
                    >
                      {attendanceTone(attendance.overall_attendance_percentage).label}
                    </Badge>
                  </div>
                  <div className="space-y-3">
                    {previewSubjects.map((subject) => (
                      <div key={subject.subject_id}>
                        <div className="mb-1 flex items-center justify-between gap-2 text-xs">
                          <span className="truncate font-medium">
                            <span className="font-semibold">{subject.subject_code}</span>{" "}
                            <span className="text-muted-foreground">{subject.subject_name}</span>
                          </span>
                          <span className="shrink-0 font-semibold tabular-nums">
                            {formatPercent(subject.attendance_percentage)}
                          </span>
                        </div>
                        <Progress
                          value={Math.max(0, Math.min(100, subject.attendance_percentage))}
                          indicatorClassName={attendanceBarClass(subject.attendance_percentage)}
                        />
                      </div>
                    ))}
                  </div>
                  {subjects.length > previewSubjects.length && (
                    <p className="text-xs text-muted-foreground">
                      +{subjects.length - previewSubjects.length} more subject
                      {subjects.length - previewSubjects.length === 1 ? "" : "s"} on the Attendance page.
                    </p>
                  )}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex-row items-start justify-between gap-3">
            <div>
              <CardTitle>Upcoming assignments</CardTitle>
              <CardDescription>Closest deadlines first.</CardDescription>
            </div>
            <Link
              href="/assignments"
              className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-foreground underline-offset-4 hover:underline"
            >
              All work
              <ArrowRightIcon className="size-3.5" aria-hidden="true" />
            </Link>
          </CardHeader>
          <CardContent>
            {upcoming.length === 0 ? (
              <div className="rounded-xl border border-dashed border-black/20 bg-ivory/60 p-5 text-center">
                <p className="font-display text-xl">All clear for now</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  There are no upcoming assignments with deadlines ahead.
                </p>
              </div>
            ) : (
              <ul className="divide-y divide-black/10">
                {upcoming.slice(0, 4).map((assignment) => {
                  const deadline = describeDeadline(assignment.deadline);
                  return (
                    <li key={assignment.id} className="flex items-start justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-foreground">
                          {assignment.title}
                        </p>
                        <p className="mt-0.5 text-xs text-muted-foreground">
                          {assignment.subject_code} · {assignment.subject_name}
                        </p>
                      </div>
                      <div className="shrink-0 text-right">
                        <p className="text-xs font-semibold">{formatDate(assignment.deadline)}</p>
                        <p
                          className={
                            deadline.tone === "soon" || deadline.tone === "today"
                              ? "mt-0.5 text-[0.68rem] font-semibold text-terracotta"
                              : "mt-0.5 text-[0.68rem] font-medium text-muted-foreground"
                          }
                        >
                          {deadline.label}
                        </p>
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent announcements + assistant shortcut */}
      <div className="grid gap-4 lg:grid-cols-[1.3fr_0.7fr]">
        <Card>
          <CardHeader className="flex-row items-start justify-between gap-3">
            <div>
              <CardTitle>Recently announced</CardTitle>
              <CardDescription>Latest updates from your courses.</CardDescription>
            </div>
            <span className="flex size-8 shrink-0 items-center justify-center rounded-lg border border-black bg-cream">
              <MegaphoneIcon className="size-4" aria-hidden="true" />
            </span>
          </CardHeader>
          <CardContent>
            {recent.length === 0 ? (
              <div className="rounded-xl border border-dashed border-black/20 bg-ivory/60 p-5 text-center text-sm text-muted-foreground">
                No assignments have been announced yet.
              </div>
            ) : (
              <ul className="divide-y divide-black/10">
                {recent.map((assignment) => (
                  <li key={assignment.id} className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 py-2.5 first:pt-0 last:pb-0">
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold text-foreground">
                        {assignment.title}
                      </p>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {assignment.subject_code} · Announced {formatDate(assignment.announced_at)}
                      </p>
                    </div>
                    <Badge
                      variant="outline"
                      className={
                        assignment.status === "completed"
                          ? "border-sage/40 bg-sage-soft text-foreground"
                          : assignment.status === "missed"
                            ? "border-terracotta/30 bg-terracotta-soft text-terracotta"
                            : "border-black/25 bg-accent/50 text-foreground"
                      }
                    >
                      {assignment.status}
                    </Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <section className="relative flex flex-col justify-between overflow-hidden rounded-2xl border-[1.5px] border-black bg-charcoal p-5 text-white shadow-[3px_3px_0_0_rgba(64,62,61,0.18)]">
          <div className="pointer-events-none absolute -right-8 -bottom-8 size-32 rounded-full bg-accent/20" aria-hidden="true" />
          <div className="relative">
            <p className="flex items-center gap-2 text-[0.68rem] font-semibold tracking-[0.18em] text-accent uppercase">
              <SparklesIcon className="size-3.5" aria-hidden="true" />
              AI Assistant
            </p>
            <h2 className="mt-2 font-display text-2xl leading-tight text-white">
              Have a question about your <span className="text-accent">semester?</span>
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-white/70">
              Get quick answers from your attendance, assignments and syllabus records.
            </p>
          </div>
          <div className="relative mt-5 space-y-2">
            <Link
              href="/assistant?q=How%20is%20my%20attendance%20across%20all%20subjects%3F"
              className="flex items-center justify-between gap-2 rounded-xl border border-white/20 bg-white/10 px-3 py-2.5 text-xs font-medium text-white transition-colors hover:bg-white/15"
            >
              “How is my attendance across all subjects?”
              <ArrowUpRightIcon className="size-3.5 shrink-0 text-accent" aria-hidden="true" />
            </Link>
            <Link
              href="/assistant?q=Which%20assignments%20are%20due%20soon%3F"
              className="flex items-center justify-between gap-2 rounded-xl border border-white/20 bg-white/10 px-3 py-2.5 text-xs font-medium text-white transition-colors hover:bg-white/15"
            >
              “Which assignments are due soon?”
              <ArrowUpRightIcon className="size-3.5 shrink-0 text-accent" aria-hidden="true" />
            </Link>
            <Link
              href="/assistant"
              className="mt-1 inline-flex h-10 w-full items-center justify-center gap-2 rounded-xl border-[1.5px] border-black bg-accent px-4 text-sm font-semibold text-foreground shadow-[2px_2px_0_0_rgba(0,0,0,0.5)] transition-all hover:bg-[#ffe14d] active:translate-x-[1px] active:translate-y-[1px]"
            >
              Open AI Assistant
              <ArrowRightIcon className="size-4" aria-hidden="true" />
            </Link>
          </div>
        </section>
      </div>
    </div>
  );
}
