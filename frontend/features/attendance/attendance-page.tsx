"use client";

import Link from "next/link";
import {
  CalendarCheckIcon,
  CalendarDaysIcon,
  CheckCircle2Icon,
  SparklesIcon,
  TrendingUpIcon,
  UsersRoundIcon,
} from "lucide-react";

import { AttendanceBarChart } from "@/components/charts/attendance-bar-chart";
import { AttendanceDonut } from "@/components/charts/attendance-donut";
import { EmptyPanel } from "@/components/common/empty-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { PageIntro } from "@/components/common/page-heading";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { attendanceTone, formatDate, formatPercent } from "@/lib/format";
import { cn } from "@/lib/utils";
import { getOverallAttendance } from "@/services/api/academics";
import type { AttendanceItem, OverallAttendance } from "@/types/api";

const TONE_BADGE: Record<string, string> = {
  strong: "border-sage/40 bg-sage-soft text-foreground",
  watch: "border-black/30 bg-accent/60 text-foreground",
  low: "border-terracotta/30 bg-terracotta-soft text-terracotta",
};

const TONE_BAR: Record<string, string> = {
  strong: "bg-sage",
  watch: "bg-accent",
  low: "bg-terracotta",
};

function AttendanceSkeleton() {
  return (
    <div className="space-y-5" aria-label="Loading attendance">
      <div>
        <Skeleton className="h-4 w-28 bg-cream-deep/70" />
        <Skeleton className="mt-2 h-10 w-80 max-w-full bg-cream-deep/70" />
        <Skeleton className="mt-2 h-4 w-96 max-w-full bg-cream/80" />
      </div>
      <div className="grid gap-4 lg:grid-cols-[0.85fr_1.15fr]">
        <Skeleton className="h-80 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
        <Skeleton className="h-80 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
      </div>
      <Skeleton className="h-72 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
    </div>
  );
}

function SubjectRow({ subject }: { subject: AttendanceItem }) {
  const tone = attendanceTone(subject.attendance_percentage);
  const clamped = Math.max(0, Math.min(100, subject.attendance_percentage));
  return (
    <li className="grid gap-3 py-4 first:pt-0 last:pb-0 md:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)_auto] md:items-center md:gap-5">
      <div className="flex min-w-0 items-center gap-3">
        <span className="flex h-10 w-[4.6rem] shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-cream px-2 text-xs font-bold tracking-wide">
          {subject.subject_code}
        </span>
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold text-foreground">{subject.subject_name}</p>
          <p className="mt-0.5 text-xs text-muted-foreground">
            {subject.attended_classes} attended · {subject.total_classes} total
          </p>
        </div>
      </div>

      <div className="min-w-0">
        <Progress value={clamped} indicatorClassName={TONE_BAR[tone.tone]} />
        <div className="mt-1.5 flex items-center justify-between text-[0.68rem] text-muted-foreground">
          <span>
            {subject.total_classes > 0
              ? `${subject.total_classes - subject.attended_classes} missed`
              : "No classes recorded"}
          </span>
          {subject.updated_at && <span>Updated {formatDate(subject.updated_at)}</span>}
        </div>
      </div>

      <div className="flex items-center justify-between gap-3 md:justify-end">
        <span className="font-display text-2xl leading-none tabular-nums">
          {formatPercent(subject.attendance_percentage)}
        </span>
        <Badge variant="outline" className={cn("min-w-[6.5rem] justify-center", TONE_BADGE[tone.tone])}>
          {tone.label}
        </Badge>
      </div>
    </li>
  );
}

export function AttendancePage() {
  const { data, loading, error, reload } = useAsyncResource<OverallAttendance>(
    () => getOverallAttendance(),
    "attendance",
  );

  if (loading) return <AttendanceSkeleton />;
  if (error || !data) {
    return (
      <ErrorPanel
        title="We couldn’t load your attendance"
        error={error}
        onRetry={reload}
        className="mt-2"
      />
    );
  }

  const overallTone = attendanceTone(data.overall_attendance_percentage);
  const missedClasses = Math.max(0, data.total_classes - data.total_attended_classes);
  const hasSubjectData = data.subjects.length > 0;

  return (
    <div>
      <PageIntro
        eyebrow="Attendance overview"
        title={
          <>
            Every class, <span className="highlight-word">clearly counted.</span>
          </>
        }
        description="Overall and subject-wise attendance from your academic records."
        action={
          <Link
            href="/assistant?q=How%20is%20my%20attendance%20across%20all%20subjects%3F"
            className={buttonVariants({ variant: "outline", size: "sm" })}
          >
            <SparklesIcon className="size-4" aria-hidden="true" />
            Ask about attendance
          </Link>
        }
      />

      <div className="space-y-4">
        <div className="grid gap-4 lg:grid-cols-[0.85fr_1.15fr]">
          {/* Overall summary */}
          <Card>
            <CardHeader>
              <CardTitle>Overall attendance</CardTitle>
              <CardDescription>Combined across all enrolled subjects.</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex flex-col items-center gap-5 sm:flex-row">
                <AttendanceDonut percentage={data.overall_attendance_percentage} size={176} />
                <div className="w-full min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" className={cn(TONE_BADGE[overallTone.tone])}>
                      <TrendingUpIcon className="size-3" aria-hidden="true" />
                      {overallTone.label}
                    </Badge>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                    You’ve attended{" "}
                    <span className="font-semibold text-foreground">
                      {data.total_attended_classes}
                    </span>{" "}
                    of{" "}
                    <span className="font-semibold text-foreground">{data.total_classes}</span>{" "}
                    recorded classes.
                  </p>
                  <div className="mt-4 grid grid-cols-2 gap-2.5">
                    <div className="rounded-xl border border-black/12 bg-ivory p-3">
                      <p className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                        <CheckCircle2Icon className="size-3.5" aria-hidden="true" />
                        Attended
                      </p>
                      <p className="mt-1 font-display text-2xl leading-none">
                        {data.total_attended_classes}
                      </p>
                    </div>
                    <div className="rounded-xl border border-black/12 bg-ivory p-3">
                      <p className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                        <CalendarDaysIcon className="size-3.5" aria-hidden="true" />
                        Missed
                      </p>
                      <p className="mt-1 font-display text-2xl leading-none">{missedClasses}</p>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Subject-wise chart */}
          <Card>
            <CardHeader className="flex-row items-start justify-between gap-3">
              <div>
                <CardTitle>Subject-wise overview</CardTitle>
                <CardDescription>Attendance percentage for each subject.</CardDescription>
              </div>
              <span className="flex size-9 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-accent">
                <CalendarCheckIcon className="size-4" aria-hidden="true" />
              </span>
            </CardHeader>
            <CardContent>
              {hasSubjectData ? (
                <>
                  <AttendanceBarChart subjects={data.subjects} />
                  <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-black/10 pt-3 text-[0.68rem] text-muted-foreground">
                    <span className="inline-flex items-center gap-1.5">
                      <span className="size-2 rounded-full bg-sage" aria-hidden="true" />
                      85% and above · Strong
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="size-2 rounded-full bg-accent" aria-hidden="true" />
                      75–84% · Watch
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="size-2 rounded-full bg-terracotta" aria-hidden="true" />
                      Below 75% · Needs attention
                    </span>
                  </div>
                </>
              ) : (
                <EmptyPanel
                  icon={CalendarCheckIcon}
                  title="No attendance records yet"
                  description="Subject-wise attendance will appear here once your academic office publishes it."
                />
              )}
            </CardContent>
          </Card>
        </div>

        {/* Subject-wise details */}
        <Card>
          <CardHeader className="flex-row items-start justify-between gap-3">
            <div>
              <CardTitle>Subject-wise attendance</CardTitle>
              <CardDescription>Attended classes compared with total classes.</CardDescription>
            </div>
            <Badge variant="outline" className="gap-1.5 border-black/25 bg-ivory">
              <UsersRoundIcon className="size-3" aria-hidden="true" />
              {data.subjects.length} subject{data.subjects.length === 1 ? "" : "s"}
            </Badge>
          </CardHeader>
          <CardContent>
            {hasSubjectData ? (
              <ul className="divide-y divide-black/10">
                {data.subjects.map((subject) => (
                  <SubjectRow key={subject.subject_id} subject={subject} />
                ))}
              </ul>
            ) : (
              <EmptyPanel
                icon={CalendarCheckIcon}
                title="No subjects found"
                description="No enrolled subjects or attendance records are available for your account yet."
              />
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
