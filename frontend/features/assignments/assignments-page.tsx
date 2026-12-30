"use client";

import * as React from "react";
import Link from "next/link";
import {
  AlertCircleIcon,
  ArrowUpRightIcon,
  CalendarClockIcon,
  CalendarDaysIcon,
  CheckCircle2Icon,
  ClipboardListIcon,
  ClockIcon,
  FileTextIcon,
  MegaphoneIcon,
  SparklesIcon,
} from "lucide-react";

import { EmptyPanel } from "@/components/common/empty-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { PageIntro } from "@/components/common/page-heading";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { describeDeadline, formatDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";
import { getAssignments } from "@/services/api/academics";
import type { Assignment } from "@/types/api";

type TabKey = "upcoming" | "completed" | "missed";

const STATUS_STYLES: Record<TabKey, string> = {
  upcoming: "border-black/25 bg-accent/60 text-foreground",
  completed: "border-sage/40 bg-sage-soft text-foreground",
  missed: "border-terracotta/30 bg-terracotta-soft text-terracotta",
};

const STATUS_LABEL: Record<TabKey, string> = {
  upcoming: "Upcoming",
  completed: "Completed",
  missed: "Missed",
};

function normalizeStatus(status: string): TabKey {
  if (status === "completed" || status === "missed") return status;
  return "upcoming";
}

function AssignmentsSkeleton() {
  return (
    <div className="space-y-5" aria-label="Loading assignments">
      <div>
        <Skeleton className="h-4 w-24 bg-cream-deep/70" />
        <Skeleton className="mt-2 h-10 w-80 max-w-full bg-cream-deep/70" />
        <Skeleton className="mt-2 h-4 w-96 max-w-full bg-cream/80" />
      </div>
      <Skeleton className="h-14 w-full rounded-2xl border-[1.5px] border-black/30 bg-white/80 sm:w-96" />
      <div className="space-y-3">
        {[0, 1, 2].map((item) => (
          <Skeleton key={item} className="h-36 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
        ))}
      </div>
    </div>
  );
}

function AssignmentCard({
  assignment,
  onOpen,
}: {
  assignment: Assignment;
  onOpen: (assignment: Assignment) => void;
}) {
  const status = normalizeStatus(assignment.status);
  const deadline = describeDeadline(assignment.deadline);

  return (
    <button
      type="button"
      onClick={() => onOpen(assignment)}
      className="group w-full rounded-2xl border-[1.5px] border-black bg-white p-4 text-left shadow-[2px_2px_0_0_rgba(64,62,61,0.1)] transition-all hover:-translate-y-0.5 hover:shadow-[3px_3px_0_0_rgba(64,62,61,0.2)] focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/60 sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <Badge variant="outline" className="border-black/25 bg-cream font-bold">
            {assignment.subject_code}
          </Badge>
          <span className="truncate text-xs font-medium text-muted-foreground">
            {assignment.subject_name}
          </span>
        </div>
        <Badge variant="outline" className={STATUS_STYLES[status]}>
          {STATUS_LABEL[status]}
        </Badge>
      </div>

      <div className="mt-3 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="font-display text-2xl leading-snug text-foreground">
            {assignment.title}
          </h3>
          {assignment.description ? (
            <p className="mt-1.5 line-clamp-2 text-sm leading-relaxed text-muted-foreground">
              {assignment.description}
            </p>
          ) : (
            <p className="mt-1.5 text-sm text-muted-foreground italic">
              No description was provided for this assignment.
            </p>
          )}
        </div>
        <span className="mt-1 flex size-8 shrink-0 items-center justify-center rounded-lg border border-black/15 bg-ivory text-muted-foreground transition-colors group-hover:border-black group-hover:bg-accent group-hover:text-foreground">
          <ArrowUpRightIcon className="size-4" aria-hidden="true" />
        </span>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-black/10 pt-3 text-xs text-muted-foreground">
        <span className="inline-flex items-center gap-1.5">
          <CalendarClockIcon className="size-3.5" aria-hidden="true" />
          Deadline: <span className="font-semibold text-foreground">{formatDateTime(assignment.deadline)}</span>
        </span>
        {status === "completed" ? (
          <span className="inline-flex items-center gap-1.5 text-foreground">
            <CheckCircle2Icon className="size-3.5 text-sage" aria-hidden="true" />
            Submitted {formatDateTime(assignment.submitted_at)}
          </span>
        ) : status === "upcoming" ? (
          <span
            className={cn(
              "inline-flex items-center gap-1.5 font-semibold",
              deadline.tone === "soon" || deadline.tone === "today"
                ? "text-terracotta"
                : "text-foreground",
            )}
          >
            <ClockIcon className="size-3.5" aria-hidden="true" />
            {deadline.label}
          </span>
        ) : (
          <span className="inline-flex items-center gap-1.5 font-semibold text-terracotta">
            <AlertCircleIcon className="size-3.5" aria-hidden="true" />
            {deadline.label}
          </span>
        )}
      </div>
    </button>
  );
}

export function AssignmentsPage() {
  const { data, loading, error, reload } = useAsyncResource<Assignment[]>(
    () => getAssignments(),
    "assignments",
  );
  const [tab, setTab] = React.useState<TabKey>("upcoming");
  const [selected, setSelected] = React.useState<Assignment | null>(null);

  if (loading) return <AssignmentsSkeleton />;
  if (error || !data) {
    return (
      <ErrorPanel
        title="We couldn’t load your assignments"
        error={error}
        onRetry={reload}
        className="mt-2"
      />
    );
  }

  const grouped: Record<TabKey, Assignment[]> = {
    upcoming: data
      .filter((item) => normalizeStatus(item.status) === "upcoming")
      .sort((a, b) => new Date(a.deadline).getTime() - new Date(b.deadline).getTime()),
    completed: data
      .filter((item) => normalizeStatus(item.status) === "completed")
      .sort(
        (a, b) =>
          new Date(b.submitted_at ?? b.deadline).getTime() -
          new Date(a.submitted_at ?? a.deadline).getTime(),
      ),
    missed: data
      .filter((item) => normalizeStatus(item.status) === "missed")
      .sort((a, b) => new Date(b.deadline).getTime() - new Date(a.deadline).getTime()),
  };

  const selectedStatus = selected ? normalizeStatus(selected.status) : "upcoming";

  return (
    <div>
      <PageIntro
        eyebrow="Assignments"
        title={
          <>
            Stay ahead of every <span className="highlight-word">deadline.</span>
          </>
        }
        description="Upcoming, completed and missed assignments from your courses."
        action={
          <Link
            href="/assistant?q=Which%20assignments%20are%20due%20soon%3F"
            className={buttonVariants({ variant: "outline", size: "sm" })}
          >
            <SparklesIcon className="size-4" aria-hidden="true" />
            Ask about deadlines
          </Link>
        }
      />

      <Tabs value={tab} onValueChange={(value) => setTab(value as TabKey)} className="gap-5">
        <TabsList className="h-auto! w-full justify-start gap-1.5 rounded-2xl border-[1.5px] border-black bg-white p-1.5 shadow-[2px_2px_0_0_rgba(64,62,61,0.12)] sm:w-fit">
          {(Object.keys(grouped) as TabKey[]).map((key) => (
            <TabsTrigger
              key={key}
              value={key}
              className="h-9! flex-none gap-2 rounded-xl border border-transparent px-3.5 text-sm font-semibold text-muted-foreground data-active:border-black data-active:bg-cream data-active:text-foreground data-active:shadow-[2px_2px_0_0_rgba(64,62,61,0.18)]"
            >
              {STATUS_LABEL[key]}
              <span className="rounded-full border border-black/15 bg-white px-1.5 text-[0.68rem] tabular-nums text-foreground">
                {grouped[key].length}
              </span>
            </TabsTrigger>
          ))}
        </TabsList>

        {(Object.keys(grouped) as TabKey[]).map((key) => (
          <TabsContent key={key} value={key} className="mt-1">
            {grouped[key].length === 0 ? (
              <EmptyPanel
                icon={
                  key === "upcoming"
                    ? ClipboardListIcon
                    : key === "completed"
                      ? CheckCircle2Icon
                      : AlertCircleIcon
                }
                title={
                  key === "upcoming"
                    ? "No upcoming assignments"
                    : key === "completed"
                      ? "Nothing completed yet"
                      : "Nothing missed"
                }
                description={
                  key === "upcoming"
                    ? "New assignments with deadlines ahead will appear here as soon as they’re announced."
                    : key === "completed"
                      ? "Assignments you submit or complete will be collected here."
                      : "You have no assignments marked as missed. Keep it up!"
                }
              />
            ) : (
              <div className="space-y-3">
                {grouped[key].map((assignment) => (
                  <AssignmentCard
                    key={assignment.id}
                    assignment={assignment}
                    onOpen={setSelected}
                  />
                ))}
              </div>
            )}
          </TabsContent>
        ))}
      </Tabs>

      <Dialog
        open={selected !== null}
        onOpenChange={(open) => {
          if (!open) setSelected(null);
        }}
      >
        <DialogContent className="sm:max-w-lg">
          {selected && (
            <>
              <DialogHeader>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="outline" className="border-black/25 bg-cream font-bold">
                    {selected.subject_code}
                  </Badge>
                  <Badge variant="outline" className={STATUS_STYLES[selectedStatus]}>
                    {STATUS_LABEL[selectedStatus]}
                  </Badge>
                </div>
                <DialogTitle className="mt-1 text-3xl leading-tight">
                  {selected.title}
                </DialogTitle>
                <DialogDescription>
                  {selected.subject_name} · Assignment details from your course.
                </DialogDescription>
              </DialogHeader>

              <div className="rounded-xl border border-black/12 bg-ivory/70 p-3.5">
                <p className="flex items-center gap-1.5 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
                  <FileTextIcon className="size-3.5" aria-hidden="true" />
                  Description
                </p>
                {selected.description ? (
                  <p className="mt-2 text-sm leading-relaxed whitespace-pre-line text-foreground">
                    {selected.description}
                  </p>
                ) : (
                  <p className="mt-2 text-sm text-muted-foreground italic">
                    No description was provided for this assignment.
                  </p>
                )}
              </div>

              <dl className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-black/12 p-3">
                  <dt className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                    <CalendarDaysIcon className="size-3.5" aria-hidden="true" />
                    Deadline
                  </dt>
                  <dd className="mt-1 text-sm font-semibold">{formatDateTime(selected.deadline)}</dd>
                  {selectedStatus === "upcoming" && (
                    <dd className="mt-0.5 text-xs text-muted-foreground">
                      {describeDeadline(selected.deadline).label}
                    </dd>
                  )}
                </div>
                <div className="rounded-xl border border-black/12 p-3">
                  <dt className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                    <MegaphoneIcon className="size-3.5" aria-hidden="true" />
                    Announced
                  </dt>
                  <dd className="mt-1 text-sm font-semibold">{formatDateTime(selected.announced_at)}</dd>
                </div>
                <div className="rounded-xl border border-black/12 p-3">
                  <dt className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                    <CheckCircle2Icon className="size-3.5" aria-hidden="true" />
                    Submitted
                  </dt>
                  <dd className="mt-1 text-sm font-semibold">
                    {selected.submitted_at ? formatDateTime(selected.submitted_at) : "Not submitted"}
                  </dd>
                </div>
                <div className="rounded-xl border border-black/12 p-3">
                  <dt className="flex items-center gap-1.5 text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                    <ClipboardListIcon className="size-3.5" aria-hidden="true" />
                    Subject
                  </dt>
                  <dd className="mt-1 text-sm font-semibold">{selected.subject_code}</dd>
                  <dd className="mt-0.5 text-xs text-muted-foreground">{selected.subject_name}</dd>
                </div>
              </dl>

              <div className="flex flex-wrap items-center justify-end gap-2 border-t border-black/10 pt-4">
                <Link
                  href={`/assistant?q=${encodeURIComponent(
                    `Tell me about the assignment "${selected.title}" for ${selected.subject_code}.`,
                  )}`}
                  className={buttonVariants({ variant: "default", size: "sm" })}
                >
                  <SparklesIcon className="size-4" aria-hidden="true" />
                  Ask the Assistant
                </Link>
                <button
                  type="button"
                  onClick={() => setSelected(null)}
                  className={buttonVariants({ variant: "outline", size: "sm" })}
                >
                  Close
                </button>
              </div>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
