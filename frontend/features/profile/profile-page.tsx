"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowUpRightIcon,
  BadgeCheckIcon,
  BookOpenIcon,
  CalendarCheckIcon,
  ClipboardListIcon,
  GraduationCapIcon,
  InfoIcon,
  KeyRoundIcon,
  Loader2Icon,
  LogOutIcon,
  MailIcon,
  ShieldCheckIcon,
  SparklesIcon,
  UserRoundIcon,
} from "lucide-react";

import { PixelCloudHero, PixelStar } from "@/components/brand/pixel-logo";
import { ErrorPanel } from "@/components/common/error-panel";
import { PageIntro } from "@/components/common/page-heading";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/features/auth/auth-provider";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { formatPercent, initials } from "@/lib/format";
import { getAssignments, getOverallAttendance } from "@/services/api/academics";
import { getStudentAcademic, getStudentProfile } from "@/services/api/student";
import type {
  Assignment,
  OverallAttendance,
  StudentAcademic,
  StudentProfile,
} from "@/types/api";

type ProfileData = {
  profile: StudentProfile;
  academic: StudentAcademic;
  attendance: OverallAttendance;
  assignments: Assignment[];
};

function ProfileSkeleton() {
  return (
    <div className="space-y-5" aria-label="Loading profile">
      <div>
        <Skeleton className="h-4 w-24 bg-cream-deep/70" />
        <Skeleton className="mt-2 h-10 w-72 max-w-full bg-cream-deep/70" />
        <Skeleton className="mt-2 h-4 w-96 max-w-full bg-cream/80" />
      </div>
      <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <Skeleton className="h-96 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
        <div className="space-y-4">
          <Skeleton className="h-56 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
          <Skeleton className="h-32 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
        </div>
      </div>
    </div>
  );
}

function DetailRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5 py-2.5 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
      <dt className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
        {label}
      </dt>
      <dd className="text-sm font-semibold text-foreground sm:text-right">{value}</dd>
    </div>
  );
}

export function ProfilePage() {
  const { student, logout } = useAuth();
  const router = useRouter();
  const [loggingOut, setLoggingOut] = React.useState(false);

  const { data, loading, error, reload } = useAsyncResource<ProfileData>(async () => {
    const [profile, academic, attendance, assignments] = await Promise.all([
      getStudentProfile(),
      getStudentAcademic(),
      getOverallAttendance(),
      getAssignments(),
    ]);
    return { profile, academic, attendance, assignments };
  }, "profile");

  async function handleLogout() {
    if (loggingOut) return;
    setLoggingOut(true);
    try {
      await logout();
      router.replace("/login");
    } finally {
      setLoggingOut(false);
    }
  }

  if (loading) return <ProfileSkeleton />;
  if (error || !data) {
    return (
      <ErrorPanel
        title="We couldn’t load your profile"
        error={error}
        onRetry={reload}
        className="mt-2"
      />
    );
  }

  const { profile, academic, attendance, assignments } = data;
  const upcomingCount = assignments.filter((assignment) => assignment.status === "upcoming").length;
  const completedCount = assignments.filter((assignment) => assignment.status === "completed").length;

  return (
    <div>
      <PageIntro
        eyebrow="My Profile"
        title={
          <>
            Your academic <span className="highlight-word">identity.</span>
          </>
        }
        description="Your student record as published by your academic office, with account controls."
        action={
          <Link href="/assistant" className={buttonVariants({ variant: "outline", size: "sm" })}>
            <SparklesIcon className="size-4" aria-hidden="true" />
            Ask the Assistant
          </Link>
        }
      />

      <div className="space-y-5">
        <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
          {/* Identity card */}
          <section className="tactile-card-strong relative overflow-hidden p-5 sm:p-6">
            <div
              className="pointer-events-none absolute -top-8 -right-8 size-36 rounded-full bg-accent/40"
              aria-hidden="true"
            />
            <div className="pointer-events-none absolute right-4 bottom-4 hidden w-32 opacity-80 sm:block">
              <PixelCloudHero className="w-full" />
            </div>

            <div className="relative">
              <p className="eyebrow flex items-center gap-2">
                <PixelStar className="size-3.5" aria-hidden="true" />
                Student record
              </p>
              <div className="mt-4 flex items-center gap-4">
                <Avatar className="size-20 border-[1.5px] border-black shadow-[3px_3px_0_0_#000] after:hidden">
                  <AvatarFallback className="bg-accent font-display text-3xl text-foreground">
                    {initials(profile.name)}
                  </AvatarFallback>
                </Avatar>
                <div className="min-w-0">
                  <h2 className="font-display text-3xl leading-tight text-foreground">
                    {profile.name}
                  </h2>
                  <p className="mt-1 font-mono text-sm font-semibold tracking-wide text-muted-foreground">
                    {profile.usn}
                  </p>
                  <Badge variant="outline" className="mt-2 border-black/25 bg-white">
                    <BadgeCheckIcon className="size-3" aria-hidden="true" />
                    Verified student
                  </Badge>
                </div>
              </div>

              <dl className="mt-5 divide-y divide-black/10 rounded-2xl border border-black/15 bg-ivory/85 px-4 backdrop-blur-[2px]">
                <DetailRow
                  label="Programme / Branch"
                  value={`${academic.branch_name} (${academic.branch_code})`}
                />
                <DetailRow
                  label="Semester"
                  value={`Semester ${academic.semester_number} · ${academic.academic_year_start}–${academic.academic_year_end}`}
                />
                <DetailRow label="USN" value={profile.usn} />
                <DetailRow label="Serial number" value={profile.serial_number ?? "Not assigned"} />
              </dl>

              <div className="relative mt-5">
                <p className="flex items-center gap-1.5 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
                  <GraduationCapIcon className="size-3.5" aria-hidden="true" />
                  Enrolled subjects
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {attendance.subjects.length === 0 ? (
                    <span className="text-sm text-muted-foreground">
                      No subjects published yet.
                    </span>
                  ) : (
                    attendance.subjects.map((subject) => (
                      <Badge
                        key={subject.subject_id}
                        variant="outline"
                        className="border-black/20 bg-white"
                      >
                        {subject.subject_code}
                      </Badge>
                    ))
                  )}
                </div>
              </div>
            </div>
          </section>

          {/* Details and stats */}
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="tactile-card p-4">
                <p className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                  <CalendarCheckIcon className="size-3.5" aria-hidden="true" />
                  Attendance
                </p>
                <p className="mt-2 font-display text-3xl leading-none">
                  {formatPercent(attendance.overall_attendance_percentage)}
                </p>
                <p className="mt-1.5 text-xs text-muted-foreground">
                  {attendance.total_attended_classes} of {attendance.total_classes} classes
                </p>
              </div>
              <div className="tactile-card p-4">
                <p className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                  <ClipboardListIcon className="size-3.5" aria-hidden="true" />
                  Assignments
                </p>
                <p className="mt-2 font-display text-3xl leading-none">
                  {completedCount}
                  <span className="text-lg text-muted-foreground">/{assignments.length}</span>
                </p>
                <p className="mt-1.5 text-xs text-muted-foreground">
                  {upcomingCount} upcoming · {completedCount} completed
                </p>
              </div>
              <div className="tactile-card p-4">
                <p className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                  <BookOpenIcon className="size-3.5" aria-hidden="true" />
                  Subjects
                </p>
                <p className="mt-2 font-display text-3xl leading-none">{attendance.subjects.length}</p>
                <p className="mt-1.5 text-xs text-muted-foreground">
                  Semester {academic.semester_number}
                </p>
              </div>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Academic details</CardTitle>
                <CardDescription>
                  Official record information synced with your academic office.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <dl className="divide-y divide-black/10">
                  <DetailRow label="Full name" value={profile.name} />
                  <DetailRow label="USN" value={profile.usn} />
                  <DetailRow label="Branch" value={`${academic.branch_name} (${academic.branch_code})`} />
                  <DetailRow label="Semester" value={`Semester ${academic.semester_number}`} />
                  <DetailRow
                    label="Academic year"
                    value={`${academic.academic_year_start}–${academic.academic_year_end}`}
                  />
                  <DetailRow label="Serial number" value={profile.serial_number ?? "—"} />
                  <DetailRow label="Student ID" value={`#${academic.student_id}`} />
                </dl>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Account & session</CardTitle>
                <CardDescription>
                  Signed in as {student?.name ?? profile.name} ({student?.usn ?? profile.usn}).
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-start gap-2.5">
                    <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg border border-black/15 bg-ivory">
                      <ShieldCheckIcon className="size-4" aria-hidden="true" />
                    </span>
                    <div>
                      <p className="text-sm font-semibold">Secure cookie session</p>
                      <p className="text-xs leading-relaxed text-muted-foreground">
                        Your session is protected with HTTP-only cookies and CSRF verification.
                      </p>
                    </div>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void handleLogout()}
                    disabled={loggingOut}
                    className="shrink-0"
                  >
                    {loggingOut ? (
                      <Loader2Icon className="size-3.5 animate-spin" aria-hidden="true" />
                    ) : (
                      <LogOutIcon className="size-3.5" aria-hidden="true" />
                    )}
                    Sign out
                  </Button>
                </div>

                <Separator />

                <div className="flex items-start gap-2.5 rounded-xl border border-black/12 bg-ivory/70 p-3.5">
                  <InfoIcon className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-foreground">
                      Profile changes & password help
                    </p>
                    <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                      Profile details are read-only in the student portal and password reset isn’t
                      available self-service. Contact your academic office to correct your record
                      or reset your password.
                    </p>
                    <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1.5 text-xs font-medium">
                      <span className="inline-flex items-center gap-1 text-muted-foreground">
                        <KeyRoundIcon className="size-3.5" aria-hidden="true" />
                        Managed credentials
                      </span>
                      <span className="inline-flex items-center gap-1 text-muted-foreground">
                        <MailIcon className="size-3.5" aria-hidden="true" />
                        Academic office support
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Link href="/dashboard" className={buttonVariants({ variant: "outline", size: "sm" })}>
                    <ArrowUpRightIcon className="size-3.5" aria-hidden="true" />
                    Open dashboard
                  </Link>
                  <Link href="/attendance" className={buttonVariants({ variant: "outline", size: "sm" })}>
                    <CalendarCheckIcon className="size-3.5" aria-hidden="true" />
                    View attendance
                  </Link>
                  <Link href="/assignments" className={buttonVariants({ variant: "outline", size: "sm" })}>
                    <ClipboardListIcon className="size-3.5" aria-hidden="true" />
                    View assignments
                  </Link>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        <p className="flex items-center justify-center gap-1.5 text-xs text-muted-foreground">
          <UserRoundIcon className="size-3.5" aria-hidden="true" />
          Student ID #{profile.id} · Record synced from your academic office
        </p>
      </div>
    </div>
  );
}
