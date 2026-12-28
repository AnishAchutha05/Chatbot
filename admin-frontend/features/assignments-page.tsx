"use client";

import * as React from "react";
import {
  ClipboardListIcon,
  EyeIcon,
  Loader2Icon,
  PencilIcon,
  PlusIcon,
  SearchIcon,
  Trash2Icon,
} from "lucide-react";
import { toast } from "sonner";

import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { EmptyPanel } from "@/components/common/empty-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { TableLoading } from "@/components/common/loading-panel";
import { Pagination } from "@/components/common/pagination";
import { PageIntro } from "@/components/common/page-heading";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { errorMessage, formatDate, formatDateTime } from "@/lib/format";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import {
  createAssignment,
  deleteAssignment,
  getAssignment,
  getMeta,
  listAssignments,
  updateAssignment,
} from "@/services/admin-api";
import type { AssignmentDetail, AssignmentSummary, MetaResponse } from "@/types/admin";

const PAGE_SIZE = 10;

function toLocalInput(iso: string | null | undefined): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function StatusCounts({ item }: { item: AssignmentSummary }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      <Badge variant="secondary">Upcoming {item.upcoming_count}</Badge>
      <Badge variant="default">Completed {item.completed_count}</Badge>
      <Badge variant="destructive">Missed {item.missed_count}</Badge>
    </div>
  );
}

function statusBadgeVariant(status: string): "default" | "secondary" | "destructive" | "outline" {
  if (status === "completed") return "default";
  if (status === "missed") return "destructive";
  if (status === "upcoming") return "secondary";
  return "outline";
}

function AssignmentFormDialog({
  open,
  onOpenChange,
  meta,
  editing,
  onSaved,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  meta: MetaResponse | null;
  editing: AssignmentSummary | null;
  onSaved: () => void;
}) {
  const [subjectId, setSubjectId] = React.useState(editing ? String(editing.subject_id) : "");
  const [title, setTitle] = React.useState(editing?.title ?? "");
  const [description, setDescription] = React.useState(editing?.description ?? "");
  const [deadline, setDeadline] = React.useState(toLocalInput(editing?.deadline));
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const subjects = meta?.subjects ?? [];
  const subjectItems = Object.fromEntries(
    subjects.map((s) => [String(s.id), `${s.subject_code} — ${s.subject_name}`]),
  );

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    if (!subjectId) {
      setError("Choose the subject for this assignment.");
      return;
    }
    const deadlineDate = deadline ? new Date(deadline) : null;
    if (!deadlineDate || Number.isNaN(deadlineDate.getTime())) {
      setError("Enter a valid deadline date and time.");
      return;
    }
    setBusy(true);
    try {
      if (editing) {
        await updateAssignment(editing.id, {
          subject_id: Number(subjectId),
          title: title.trim(),
          description: description.trim() || null,
          deadline: deadlineDate.toISOString(),
        });
        toast.success("Assignment updated.");
      } else {
        await createAssignment({
          subject_id: Number(subjectId),
          title: title.trim(),
          description: description.trim() || null,
          deadline: deadlineDate.toISOString(),
        });
        toast.success("Assignment created and added to enrolled students.");
      }
      onOpenChange(false);
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">
            {editing ? "Edit assignment" : "Create assignment"}
          </DialogTitle>
          <DialogDescription>
            {editing
              ? "Update assignment details. Changing the deadline recalculates derived student statuses."
              : "The assignment is distributed to every student currently enrolled in the subject."}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && (
            <p role="alert" className="rounded-xl border border-terracotta/30 bg-terracotta-soft px-3 py-2 text-sm text-terracotta">
              {error}
            </p>
          )}
          <div className="space-y-1.5">
            <Label>Subject</Label>
            <Select
              items={subjectItems}
              value={subjectId}
              onValueChange={(value) => {
                if (typeof value === "string") setSubjectId(value);
              }}
              disabled={busy}
            >
              <SelectTrigger className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm">
                <SelectValue placeholder="Select subject" />
              </SelectTrigger>
              <SelectContent>
                {subjects.map((subject) => (
                  <SelectItem key={subject.id} value={String(subject.id)}>
                    {subject.subject_code} — {subject.subject_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="assignment-title">Title</Label>
            <Input
              id="assignment-title"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="e.g. Lab 3 — Linked Lists"
              maxLength={255}
              disabled={busy}
              required
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="assignment-description">Description (optional)</Label>
            <Textarea
              id="assignment-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Instructions or notes for students"
              maxLength={5000}
              disabled={busy}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="assignment-deadline">Deadline</Label>
            <Input
              id="assignment-deadline"
              type="datetime-local"
              value={deadline}
              onChange={(event) => setDeadline(event.target.value)}
              disabled={busy}
              required
            />
            <p className="text-xs text-muted-foreground">
              Displayed in your local timezone; stored in UTC.
            </p>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />}
              {editing ? "Save changes" : "Create assignment"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function AssignmentDetailDialog({
  assignmentId,
  onClose,
}: {
  assignmentId: number;
  onClose: () => void;
}) {
  const [detail, setDetail] = React.useState<AssignmentDetail | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<unknown>(null);

  React.useEffect(() => {
    let cancelled = false;
    getAssignment(assignmentId)
      .then((data) => {
        if (!cancelled) {
          setDetail(data);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err);
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [assignmentId]);

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">
            {detail ? detail.title : "Assignment details"}
          </DialogTitle>
          <DialogDescription>
            {detail
              ? `${detail.subject_code} · ${detail.subject_name} · Due ${formatDateTime(detail.deadline)}`
              : "Loading assignment details and student statuses…"}
          </DialogDescription>
        </DialogHeader>

        {loading ? (
          <TableLoading rows={3} label="Loading assignment…" />
        ) : error ? (
          <ErrorPanel compact error={error} />
        ) : detail ? (
          <div className="space-y-4">
            {detail.description && (
              <p className="rounded-xl border border-black/15 bg-ivory px-3.5 py-3 text-sm leading-relaxed">
                {detail.description}
              </p>
            )}
            <div className="flex flex-wrap items-center gap-2">
              <StatusCounts item={detail} />
              <span className="text-xs text-muted-foreground">
                Announced {formatDateTime(detail.announced_at)}
              </span>
            </div>
            {detail.students.length === 0 ? (
              <EmptyPanel
                icon={ClipboardListIcon}
                title="No students attached"
                description="No students were enrolled in this subject when the assignment was created."
              />
            ) : (
              <div className="max-h-[45svh] overflow-y-auto rounded-xl border border-black/15">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Student</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Submitted</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {detail.students.map((student) => (
                      <TableRow key={student.student_id}>
                        <TableCell>
                          <p className="font-semibold">{student.name}</p>
                          <p className="text-xs text-muted-foreground">{student.usn}</p>
                        </TableCell>
                        <TableCell>
                          <Badge variant={statusBadgeVariant(student.status)} className="capitalize">
                            {student.status}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {student.submitted_at ? formatDateTime(student.submitted_at) : "—"}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </div>
        ) : null}
      </DialogContent>
    </Dialog>
  );
}

export function AssignmentsPage() {
  const [searchInput, setSearchInput] = React.useState("");
  const search = useDebouncedValue(searchInput, 300);
  const [subjectFilter, setSubjectFilter] = React.useState("all");
  const [page, setPage] = React.useState(1);

  const [formOpen, setFormOpen] = React.useState(false);
  const [editing, setEditing] = React.useState<AssignmentSummary | null>(null);
  const [detailId, setDetailId] = React.useState<number | null>(null);
  const [deleteTarget, setDeleteTarget] = React.useState<AssignmentSummary | null>(null);
  const [deleteBusy, setDeleteBusy] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState<string | null>(null);

  const metaResource = useAsyncResource(() => getMeta(), "admin-meta");
  const subjects = metaResource.data?.subjects ?? [];

  const key = JSON.stringify([search, subjectFilter, page]);
  const { data, loading, error, reload } = useAsyncResource(
    () =>
      listAssignments({
        search: search.trim() || undefined,
        subject_id: subjectFilter === "all" ? undefined : Number(subjectFilter),
        page,
        page_size: PAGE_SIZE,
      }),
    key,
  );

  const subjectItems: Record<string, string> = {
    all: "All subjects",
    ...Object.fromEntries(subjects.map((s) => [String(s.id), `${s.subject_code} — ${s.subject_name}`])),
  };

  async function handleDelete() {
    if (!deleteTarget) return;
    setDeleteBusy(true);
    setDeleteError(null);
    try {
      await deleteAssignment(deleteTarget.id);
      toast.success(`Deleted "${deleteTarget.title}".`);
      setDeleteTarget(null);
      reload();
    } catch (err) {
      setDeleteError(errorMessage(err));
    } finally {
      setDeleteBusy(false);
    }
  }

  return (
    <div>
      <PageIntro
        eyebrow="Assignment management"
        title={
          <>
            Assignment <span className="highlight-word">board</span>
          </>
        }
        description="Create assignments for enrolled subjects, update deadlines and inspect derived per-student statuses."
        action={
          <Button
            type="button"
            onClick={() => {
              setEditing(null);
              setFormOpen(true);
            }}
          >
            <PlusIcon className="size-4" aria-hidden="true" />
            Create assignment
          </Button>
        }
      />

      <div className="tactile-card mb-4 p-4">
        <div className="grid gap-3 md:grid-cols-[1fr_20rem]">
          <div className="relative">
            <SearchIcon
              className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              type="search"
              value={searchInput}
              onChange={(event) => {
                setSearchInput(event.target.value);
                setPage(1);
              }}
              placeholder="Search title, subject code or name…"
              aria-label="Search assignments"
              className="pl-9"
              maxLength={100}
            />
          </div>
          <Select
            items={subjectItems}
            value={subjectFilter}
            onValueChange={(value) => {
              if (typeof value === "string") {
                setSubjectFilter(value);
                setPage(1);
              }
            }}
          >
            <SelectTrigger
              aria-label="Filter by subject"
              className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All subjects</SelectItem>
              {subjects.map((subject) => (
                <SelectItem key={subject.id} value={String(subject.id)}>
                  {subject.subject_code} — {subject.subject_name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {metaResource.error && !metaResource.data ? (
        <ErrorPanel compact title="Could not load subjects" error={metaResource.error} />
      ) : null}

      {loading && !data ? (
        <TableLoading label="Loading assignments…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorPanel compact error={error} onRetry={reload} className="mb-4" /> : null}
          {data.items.length === 0 ? (
            <EmptyPanel
              icon={ClipboardListIcon}
              title="No assignments match"
              description="Adjust the search or filters, or create a new assignment."
              action={
                <Button
                  type="button"
                  size="sm"
                  onClick={() => {
                    setEditing(null);
                    setFormOpen(true);
                  }}
                >
                  <PlusIcon className="size-4" aria-hidden="true" />
                  Create assignment
                </Button>
              }
            />
          ) : (
            <div className="tactile-card overflow-hidden">
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-ivory hover:bg-ivory">
                      <TableHead>Assignment</TableHead>
                      <TableHead>Deadline</TableHead>
                      <TableHead>Students</TableHead>
                      <TableHead>Status mix</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.items.map((assignment) => (
                      <TableRow key={assignment.id}>
                        <TableCell>
                          <p className="font-semibold text-foreground">{assignment.title}</p>
                          <p className="text-xs text-muted-foreground">
                            {assignment.subject_code} · {assignment.subject_name}
                          </p>
                        </TableCell>
                        <TableCell>
                          <p className="text-sm">{formatDate(assignment.deadline)}</p>
                          <p className="text-xs text-muted-foreground">
                            {formatDateTime(assignment.deadline)}
                          </p>
                        </TableCell>
                        <TableCell className="text-right tabular-nums">
                          {assignment.total_students}
                        </TableCell>
                        <TableCell>
                          <StatusCounts item={assignment} />
                        </TableCell>
                        <TableCell>
                          <div className="flex justify-end gap-1">
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              aria-label={`View ${assignment.title}`}
                              title="View details"
                              onClick={() => setDetailId(assignment.id)}
                            >
                              <EyeIcon className="size-4" aria-hidden="true" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              aria-label={`Edit ${assignment.title}`}
                              title="Edit"
                              onClick={() => {
                                setEditing(assignment);
                                setFormOpen(true);
                              }}
                            >
                              <PencilIcon className="size-4" aria-hidden="true" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              className="text-terracotta hover:bg-terracotta-soft"
                              aria-label={`Delete ${assignment.title}`}
                              title="Delete"
                              onClick={() => {
                                setDeleteError(null);
                                setDeleteTarget(assignment);
                              }}
                            >
                              <Trash2Icon className="size-4" aria-hidden="true" />
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            </div>
          )}
          <Pagination meta={data.meta} onPageChange={setPage} disabled={loading} />
        </>
      ) : null}

      {formOpen && (
        <AssignmentFormDialog
          key={editing?.id ?? "new"}
          open={formOpen}
          onOpenChange={setFormOpen}
          meta={metaResource.data}
          editing={editing}
          onSaved={reload}
        />
      )}

      {detailId !== null && (
        <AssignmentDetailDialog
          key={detailId}
          assignmentId={detailId}
          onClose={() => setDetailId(null)}
        />
      )}

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
        title="Delete this assignment?"
        description={
          deleteTarget
            ? `This removes "${deleteTarget.title}" and all student assignment statuses attached to it.`
            : ""
        }
        confirmLabel="Delete assignment"
        destructive
        busy={deleteBusy}
        error={deleteError}
        onConfirm={handleDelete}
      />
    </div>
  );
}
