"use client";

import * as React from "react";
import Link from "next/link";
import {
  ActivityIcon,
  BookOpenIcon,
  CalendarCheckIcon,
  ClipboardListIcon,
  KeyRoundIcon,
  RefreshCwIcon,
  UsersRoundIcon,
} from "lucide-react";

import { EmptyPanel } from "@/components/common/empty-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { PageIntro } from "@/components/common/page-heading";
import { TableLoading } from "@/components/common/loading-panel";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { formatDateTime, formatPercent } from "@/lib/format";
import { getDashboard } from "@/services/admin-api";
import { cn } from "@/lib/utils";

function StatCard({
  label,
  value,
  hint,
  icon: Icon,
}: {
  label: string;
  value: string | number;
  hint: string;
  icon: typeof UsersRoundIcon;
}) {
  return (
    <div className="tactile-card p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="eyebrow">{label}</p>
          <p className="mt-1.5 font-display text-4xl leading-none text-foreground">{value}</p>
        </div>
        <span className="flex size-10 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-cream">
          <Icon className="size-5" aria-hidden="true" />
        </span>
      </div>
      <p className="mt-3 text-xs leading-relaxed text-muted-foreground">{hint}</p>
    </div>
  );
}

export function DashboardPage() {
  const { data, loading, error, reload } = useAsyncResource(
    () => getDashboard(),
    "admin-dashboard",
  );

  return (
    <div>
      <PageIntro
        eyebrow="Overview"
        title={
          <>
            Academic <span className="highlight-word">pulse</span>
          </>
        }
        description="Live totals, attendance health, upcoming assignments and recent activity from the private database."
        action={
          <Button type="button" variant="outline" size="sm" onClick={reload} disabled={loading}>
            <RefreshCwIcon className={cn("size-4", loading && "animate-spin")} aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      {loading && !data ? (
        <TableLoading rows={4} label="Loading dashboard overview…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <div className="space-y-5">
          {error ? <ErrorPanel compact error={error} onRetry={reload} /> : null}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Total students"
              value={data.total_students}
              hint="Every student record in the database."
              icon={UsersRoundIcon}
            />
            <StatCard
              label="Total subjects"
              value={data.total_subjects}
              hint={`${data.total_enrollments} subject enrollment${data.total_enrollments === 1 ? "" : "s"} across all students.`}
              icon={BookOpenIcon}
            />
            <StatCard
              label="Total assignments"
              value={data.total_assignments}
              hint={`${data.upcoming_assignments.length} upcoming assignment${data.upcoming_assignments.length === 1 ? "" : "s"} listed below.`}
              icon={ClipboardListIcon}
            />
            <StatCard
              label="Pending resets"
              value={data.pending_reset_count}
              hint="Student password reset requests awaiting resolution."
              icon={KeyRoundIcon}
            />
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            <section className="tactile-card p-5">
              <div className="mb-4 flex items-start justify-between gap-3">
                <div>
                  <p className="eyebrow">Attendance overview</p>
                  <h2 className="mt-1 font-display text-2xl leading-tight">Overall attendance</h2>
                </div>
                <span className="flex size-10 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-accent">
                  <CalendarCheckIcon className="size-5" aria-hidden="true" />
                </span>
              </div>

              {data.attendance_overview.attendance_records === 0 ? (
                <EmptyPanel
                  icon={CalendarCheckIcon}
                  title="No attendance records yet"
                  description="Attendance percentages will appear here once records are entered for enrolled students."
                />
              ) : (
                <>
                  <div className="flex items-end justify-between gap-3">
                    <p className="font-display text-4xl leading-none">
                      {formatPercent(data.attendance_overview.attendance_percentage)}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {data.attendance_overview.total_attended_classes} attended of{" "}
                      {data.attendance_overview.total_classes} classes
                    </p>
                  </div>
                  <div
                    className="mt-3 h-3 w-full overflow-hidden rounded-full border-[1.5px] border-black bg-cream"
                    role="progressbar"
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={Math.round(data.attendance_overview.attendance_percentage)}
                    aria-label="Overall attendance percentage"
                  >
                    <div
                      className="h-full bg-accent"
                      style={{
                        width: `${Math.min(100, Math.max(0, data.attendance_overview.attendance_percentage))}%`,
                      }}
                    />
                  </div>
                  <p className="mt-3 text-xs text-muted-foreground">
                    Across {data.attendance_overview.attendance_records} attendance record
                    {data.attendance_overview.attendance_records === 1 ? "" : "s"}.
                  </p>
                </>
              )}
            </section>

            <section className="tactile-card p-5">
              <div className="mb-4">
                <p className="eyebrow">Branch distribution</p>
                <h2 className="mt-1 font-display text-2xl leading-tight">Students by branch</h2>
              </div>
              {data.branch_distribution.length === 0 ? (
                <EmptyPanel
                  icon={UsersRoundIcon}
                  title="No branches found"
                  description="Branch-wise student totals will appear once branches and students exist."
                />
              ) : (
                <ul className="space-y-3">
                  {data.branch_distribution.map((branch) => {
                    const share =
                      data.total_students > 0
                        ? Math.round((branch.student_count / data.total_students) * 100)
                        : 0;
                    return (
                      <li key={branch.branch_id}>
                        <div className="flex items-center justify-between gap-3 text-sm">
                          <span className="min-w-0">
                            <span className="font-semibold text-foreground">{branch.branch_code}</span>
                            <span className="ml-2 text-xs text-muted-foreground">
                              {branch.branch_name}
                            </span>
                          </span>
                          <span className="shrink-0 font-semibold tabular-nums">
                            {branch.student_count}
                          </span>
                        </div>
                        <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full border border-black/20 bg-cream">
                          <div
                            className="h-full bg-sage"
                            style={{ width: `${share}%` }}
                            aria-hidden="true"
                          />
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            <section className="tactile-card p-5">
              <div className="mb-4 flex items-start justify-between gap-3">
                <div>
                  <p className="eyebrow">Assignments</p>
                  <h2 className="mt-1 font-display text-2xl leading-tight">Upcoming deadlines</h2>
                </div>
                <Link
                  href="/assignments"
                  className={buttonVariants({ variant: "outline", size: "xs" })}
                >
                  Manage
                </Link>
              </div>
              {data.upcoming_assignments.length === 0 ? (
                <EmptyPanel
                  icon={ClipboardListIcon}
                  title="Nothing upcoming"
                  description="No assignments currently have a future deadline."
                />
              ) : (
                <ul className="divide-y divide-black/10">
                  {data.upcoming_assignments.map((assignment) => (
                    <li key={assignment.id} className="flex items-start justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-foreground">
                          {assignment.title}
                        </p>
                        <p className="mt-0.5 truncate text-xs text-muted-foreground">
                          {assignment.subject_code} · {assignment.subject_name}
                        </p>
                      </div>
                      <div className="shrink-0 text-right">
                        <p className="text-xs font-semibold text-foreground">
                          {formatDateTime(assignment.deadline)}
                        </p>
                        <p className="mt-0.5 text-[0.68rem] text-muted-foreground">
                          {assignment.total_students} student
                          {assignment.total_students === 1 ? "" : "s"}
                        </p>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="tactile-card p-5">
              <div className="mb-4 flex items-start justify-between gap-3">
                <div>
                  <p className="eyebrow">Password resets</p>
                  <h2 className="mt-1 font-display text-2xl leading-tight">Pending requests</h2>
                </div>
                <Link
                  href="/password-reset-requests"
                  className={buttonVariants({ variant: "outline", size: "xs" })}
                >
                  Review
                </Link>
              </div>
              {data.pending_reset_requests.length === 0 ? (
                <EmptyPanel
                  icon={KeyRoundIcon}
                  title="No pending requests"
                  description="Password reset requests from students will appear here."
                />
              ) : (
                <ul className="divide-y divide-black/10">
                  {data.pending_reset_requests.map((request) => (
                    <li key={request.id} className="flex items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-foreground">
                          {request.student_name}
                        </p>
                        <p className="mt-0.5 truncate text-xs text-muted-foreground">
                          {request.usn} · requested {formatDateTime(request.requested_at)}
                        </p>
                      </div>
                      <Badge variant="default" className="shrink-0">
                        Pending
                      </Badge>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <section className="tactile-card p-5">
            <div className="mb-4 flex items-start justify-between gap-3">
              <div>
                <p className="eyebrow">Audit trail</p>
                <h2 className="mt-1 font-display text-2xl leading-tight">Recent activity</h2>
              </div>
              <Link href="/audit-logs" className={buttonVariants({ variant: "outline", size: "xs" })}>
                View all
              </Link>
            </div>
            {data.recent_activity.length === 0 ? (
              <EmptyPanel
                icon={ActivityIcon}
                title="No activity yet"
                description="Auditable administrative and student-request operations will be listed here as they happen."
              />
            ) : (
              <ul className="divide-y divide-black/10">
                {data.recent_activity.map((item) => (
                  <li key={item.id} className="flex flex-col gap-1 py-2.5 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex min-w-0 items-center gap-2.5">
                      <span className="size-2 shrink-0 rounded-full bg-accent ring-1 ring-black" aria-hidden="true" />
                      <p className="truncate text-sm text-foreground">
                        <span className="font-semibold">{item.admin_username ?? "Student"}</span>{" "}
                        <span className="text-muted-foreground">·</span>{" "}
                        <code className="rounded bg-cream px-1.5 py-0.5 text-xs font-medium">
                          {item.action}
                        </code>{" "}
                        <span className="text-muted-foreground">
                          on {item.entity_type}
                          {item.entity_id !== null ? ` #${item.entity_id}` : ""}
                        </span>
                      </p>
                    </div>
                    <p className="shrink-0 pl-4 text-xs text-muted-foreground sm:pl-0">
                      {formatDateTime(item.timestamp)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      ) : null}
    </div>
  );
}
