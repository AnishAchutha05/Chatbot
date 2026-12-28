"use client";

import * as React from "react";
import {
  BookOpenIcon,
  Loader2Icon,
  PencilIcon,
  PlusIcon,
  SearchIcon,
  Trash2Icon,
  UserPlusIcon,
  UserMinusIcon,
  UsersRoundIcon,
} from "lucide-react";
import { toast } from "sonner";

import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { EmptyPanel } from "@/components/common/empty-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { TableLoading } from "@/components/common/loading-panel";
import { Pagination } from "@/components/common/pagination";
import { PageIntro } from "@/components/common/page-heading";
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
import { useAsyncResource } from "@/hooks/use-async-resource";
import { errorMessage } from "@/lib/format";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import {
  createSubject,
  deleteSubject,
  enrollStudent,
  getMeta,
  getSubjectEnrollments,
  listSubjects,
  unenrollStudent,
  updateSubject,
} from "@/services/admin-api";
import type { MetaResponse, SemesterRef, SubjectEnrollmentsResponse, SubjectSummary } from "@/types/admin";

const PAGE_SIZE = 10;

function semesterLabel(semester: SemesterRef): string {
  return `Sem ${semester.semester_number} · AY ${semester.academic_year_start}-${semester.academic_year_end}`;
}

function SubjectFormDialog({
  open,
  onOpenChange,
  meta,
  editing,
  onSaved,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  meta: MetaResponse | null;
  editing: SubjectSummary | null;
  onSaved: () => void;
}) {
  const [code, setCode] = React.useState(editing?.subject_code ?? "");
  const [name, setName] = React.useState(editing?.subject_name ?? "");
  const [semesterId, setSemesterId] = React.useState(editing ? String(editing.semester_id) : "");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const semesters = meta?.semesters ?? [];
  const semesterItems = Object.fromEntries(semesters.map((s) => [String(s.id), semesterLabel(s)]));

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    if (!semesterId) {
      setError("Choose the semester this subject belongs to.");
      return;
    }
    setBusy(true);
    try {
      if (editing) {
        await updateSubject(editing.id, {
          subject_code: code.trim(),
          subject_name: name.trim(),
          semester_id: Number(semesterId),
        });
        toast.success("Subject updated.");
      } else {
        await createSubject({
          subject_code: code.trim(),
          subject_name: name.trim(),
          semester_id: Number(semesterId),
        });
        toast.success("Subject created.");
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
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">
            {editing ? "Edit subject" : "Add subject"}
          </DialogTitle>
          <DialogDescription>
            Subjects belong to a semester and academic year. Student branches are associated through
            enrollment.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && (
            <p role="alert" className="rounded-xl border border-terracotta/30 bg-terracotta-soft px-3 py-2 text-sm text-terracotta">
              {error}
            </p>
          )}
          <div className="space-y-1.5">
            <Label htmlFor="subject-code">Subject code</Label>
            <Input
              id="subject-code"
              value={code}
              onChange={(event) => setCode(event.target.value)}
              placeholder="e.g. CS301"
              maxLength={50}
              disabled={busy}
              required
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="subject-name">Subject name</Label>
            <Input
              id="subject-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="e.g. Data Structures and Algorithms"
              maxLength={255}
              disabled={busy}
              required
            />
          </div>
          <div className="space-y-1.5">
            <Label>Semester</Label>
            <Select
              items={semesterItems}
              value={semesterId}
              onValueChange={(value) => {
                if (typeof value === "string") setSemesterId(value);
              }}
              disabled={busy}
            >
              <SelectTrigger className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm">
                <SelectValue placeholder="Select semester" />
              </SelectTrigger>
              <SelectContent>
                {semesters.map((semester) => (
                  <SelectItem key={semester.id} value={String(semester.id)}>
                    {semesterLabel(semester)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />}
              {editing ? "Save changes" : "Create subject"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function EnrollmentDialog({
  subject,
  onClose,
  onChanged,
}: {
  subject: SubjectSummary;
  onClose: () => void;
  onChanged: () => void;
}) {
  const [searchInput, setSearchInput] = React.useState("");
  const search = useDebouncedValue(searchInput, 300);
  const [busyId, setBusyId] = React.useState<number | null>(null);
  const [error, setError] = React.useState<unknown>(null);

  const { data, loading, reload } = useAsyncResource<SubjectEnrollmentsResponse>(
    () => getSubjectEnrollments(subject.id, search.trim() || undefined),
    JSON.stringify([subject.id, search]),
  );

  async function handleToggle(studentId: number, enroll: boolean) {
    setBusyId(studentId);
    setError(null);
    try {
      if (enroll) {
        await enrollStudent(subject.id, studentId);
        toast.success("Student enrolled.");
      } else {
        await unenrollStudent(subject.id, studentId);
        toast.success("Student unenrolled.");
      }
      reload();
      onChanged();
    } catch (err) {
      setError(err);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-3xl">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">
            Enrollments · {subject.subject_code}
          </DialogTitle>
          <DialogDescription>
            {subject.subject_name} — Semester {subject.semester_number}. Enroll or remove students
            from this subject.
          </DialogDescription>
        </DialogHeader>

        <div className="relative">
          <SearchIcon
            className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
            aria-hidden="true"
          />
          <Input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Search students by USN or name…"
            aria-label="Search students for enrollment"
            className="pl-9"
            maxLength={100}
          />
        </div>

        {error != null && <ErrorPanel compact error={error} />}

        {loading && !data ? (
          <TableLoading rows={3} label="Loading enrollments…" />
        ) : data ? (
          <div className="max-h-[55svh] space-y-5 overflow-y-auto pr-1">
            <section>
              <p className="eyebrow mb-2">Enrolled ({data.enrolled.length})</p>
              {data.enrolled.length === 0 ? (
                <EmptyPanel
                  icon={UsersRoundIcon}
                  title="No enrolled students"
                  description="Enroll a student from the available list below."
                />
              ) : (
                <div className="overflow-hidden rounded-xl border border-black/15">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Student</TableHead>
                        <TableHead>Branch / Sem</TableHead>
                        <TableHead className="text-right">Attendance</TableHead>
                        <TableHead className="text-right">Action</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {data.enrolled.map((student) => (
                        <TableRow key={student.id}>
                          <TableCell>
                            <p className="font-semibold">{student.name}</p>
                            <p className="text-xs text-muted-foreground">{student.usn}</p>
                          </TableCell>
                          <TableCell className="text-sm">
                            {student.branch_code} · Sem {student.semester_number}
                          </TableCell>
                          <TableCell className="text-right text-sm tabular-nums">
                            {student.attended_classes}/{student.total_classes} ·{" "}
                            {student.attendance_percentage}%
                          </TableCell>
                          <TableCell className="text-right">
                            <Button
                              type="button"
                              variant="outline"
                              size="xs"
                              disabled={busyId === student.id}
                              onClick={() => void handleToggle(student.id, false)}
                            >
                              {busyId === student.id ? (
                                <Loader2Icon className="size-3 animate-spin" aria-hidden="true" />
                              ) : (
                                <UserMinusIcon className="size-3" aria-hidden="true" />
                              )}
                              Unenroll
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </section>

            <section>
              <p className="eyebrow mb-2">Available ({data.available.length})</p>
              {data.available.length === 0 ? (
                <EmptyPanel
                  icon={UsersRoundIcon}
                  title="No available students"
                  description="Every matching student is already enrolled in this subject."
                />
              ) : (
                <div className="overflow-hidden rounded-xl border border-black/15">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Student</TableHead>
                        <TableHead>Branch / Sem</TableHead>
                        <TableHead className="text-right">Action</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {data.available.map((student) => (
                        <TableRow key={student.id}>
                          <TableCell>
                            <p className="font-semibold">{student.name}</p>
                            <p className="text-xs text-muted-foreground">{student.usn}</p>
                          </TableCell>
                          <TableCell className="text-sm">
                            {student.branch_code} · Sem {student.semester_number}
                          </TableCell>
                          <TableCell className="text-right">
                            <Button
                              type="button"
                              size="xs"
                              disabled={busyId === student.id}
                              onClick={() => void handleToggle(student.id, true)}
                            >
                              {busyId === student.id ? (
                                <Loader2Icon className="size-3 animate-spin" aria-hidden="true" />
                              ) : (
                                <UserPlusIcon className="size-3" aria-hidden="true" />
                              )}
                              Enroll
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </section>
          </div>
        ) : null}

        <DialogFooter>
          <Button type="button" variant="outline" onClick={onClose}>
            Done
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function SubjectsPage() {
  const [searchInput, setSearchInput] = React.useState("");
  const search = useDebouncedValue(searchInput, 300);
  const [semesterFilter, setSemesterFilter] = React.useState("all");
  const [page, setPage] = React.useState(1);

  const [formOpen, setFormOpen] = React.useState(false);
  const [editing, setEditing] = React.useState<SubjectSummary | null>(null);
  const [enrollmentSubject, setEnrollmentSubject] = React.useState<SubjectSummary | null>(null);
  const [deleteTarget, setDeleteTarget] = React.useState<SubjectSummary | null>(null);
  const [deleteBusy, setDeleteBusy] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState<string | null>(null);

  const metaResource = useAsyncResource(() => getMeta(), "admin-meta");
  const meta = metaResource.data;
  const semesters = meta?.semesters ?? [];

  const key = JSON.stringify([search, semesterFilter, page]);
  const { data, loading, error, reload } = useAsyncResource(
    () =>
      listSubjects({
        search: search.trim() || undefined,
        semester_id: semesterFilter === "all" ? undefined : Number(semesterFilter),
        page,
        page_size: PAGE_SIZE,
      }),
    key,
  );

  const semesterItems: Record<string, string> = {
    all: "All semesters",
    ...Object.fromEntries(
      semesters.map((s) => [
        String(s.id),
        `Sem ${s.semester_number} (${s.academic_year_start}-${s.academic_year_end})`,
      ]),
    ),
  };

  async function handleDelete() {
    if (!deleteTarget) return;
    setDeleteBusy(true);
    setDeleteError(null);
    try {
      await deleteSubject(deleteTarget.id);
      toast.success(`Deleted ${deleteTarget.subject_code}.`);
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
        eyebrow="Subject management"
        title={
          <>
            Subject <span className="highlight-word">catalog</span>
          </>
        }
        description="Maintain subjects by semester, manage student enrollments and review related assignments and syllabus documents."
        action={
          <Button
            type="button"
            onClick={() => {
              setEditing(null);
              setFormOpen(true);
            }}
          >
            <PlusIcon className="size-4" aria-hidden="true" />
            Add subject
          </Button>
        }
      />

      <div className="tactile-card mb-4 p-4">
        <div className="grid gap-3 md:grid-cols-[1fr_18rem]">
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
              placeholder="Search subject code or name…"
              aria-label="Search subjects"
              className="pl-9"
              maxLength={100}
            />
          </div>
          <Select
            items={semesterItems}
            value={semesterFilter}
            onValueChange={(value) => {
              if (typeof value === "string") {
                setSemesterFilter(value);
                setPage(1);
              }
            }}
          >
            <SelectTrigger
              aria-label="Filter by semester"
              className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All semesters</SelectItem>
              {semesters.map((semester) => (
                <SelectItem key={semester.id} value={String(semester.id)}>
                  Sem {semester.semester_number} ({semester.academic_year_start}-{semester.academic_year_end})
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {metaResource.error && !meta ? (
        <ErrorPanel compact title="Could not load semesters" error={metaResource.error} />
      ) : null}

      {loading && !data ? (
        <TableLoading label="Loading subjects…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorPanel compact error={error} onRetry={reload} className="mb-4" /> : null}
          {data.items.length === 0 ? (
            <EmptyPanel
              icon={BookOpenIcon}
              title="No subjects match these filters"
              description="Adjust the search or add a new subject to get started."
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
                  Add subject
                </Button>
              }
            />
          ) : (
            <div className="tactile-card overflow-hidden">
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-ivory hover:bg-ivory">
                      <TableHead>Subject</TableHead>
                      <TableHead>Semester</TableHead>
                      <TableHead className="text-right">Students</TableHead>
                      <TableHead className="text-right">Assignments</TableHead>
                      <TableHead className="text-right">Syllabus docs</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.items.map((subject) => (
                      <TableRow key={subject.id}>
                        <TableCell>
                          <p className="font-semibold text-foreground">{subject.subject_code}</p>
                          <p className="text-xs text-muted-foreground">{subject.subject_name}</p>
                        </TableCell>
                        <TableCell>
                          <p className="text-sm">Sem {subject.semester_number}</p>
                          <p className="text-xs text-muted-foreground">
                            {subject.academic_year_start}-{subject.academic_year_end}
                          </p>
                        </TableCell>
                        <TableCell className="text-right tabular-nums">{subject.enrolled_students}</TableCell>
                        <TableCell className="text-right tabular-nums">{subject.assignment_count}</TableCell>
                        <TableCell className="text-right tabular-nums">
                          {subject.syllabus_document_count}
                        </TableCell>
                        <TableCell>
                          <div className="flex justify-end gap-1">
                            <Button
                              type="button"
                              variant="outline"
                              size="xs"
                              onClick={() => setEnrollmentSubject(subject)}
                            >
                              <UsersRoundIcon className="size-3.5" aria-hidden="true" />
                              Enrollments
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              aria-label={`Edit ${subject.subject_code}`}
                              title="Edit"
                              onClick={() => {
                                setEditing(subject);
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
                              aria-label={`Delete ${subject.subject_code}`}
                              title="Delete"
                              onClick={() => {
                                setDeleteError(null);
                                setDeleteTarget(subject);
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
        <SubjectFormDialog
          key={editing?.id ?? "new"}
          open={formOpen}
          onOpenChange={setFormOpen}
          meta={meta}
          editing={editing}
          onSaved={reload}
        />
      )}

      {enrollmentSubject && (
        <EnrollmentDialog
          key={enrollmentSubject.id}
          subject={enrollmentSubject}
          onClose={() => setEnrollmentSubject(null)}
          onChanged={reload}
        />
      )}

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
        title="Delete this subject?"
        description={
          deleteTarget
            ? `This permanently removes ${deleteTarget.subject_code} — ${deleteTarget.subject_name}. Subjects with existing enrollments, assignments or syllabus documents are blocked from deletion.`
            : ""
        }
        confirmLabel="Delete subject"
        destructive
        busy={deleteBusy}
        error={deleteError}
        onConfirm={handleDelete}
      />
    </div>
  );
}
