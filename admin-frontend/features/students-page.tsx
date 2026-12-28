"use client";

import * as React from "react";
import {
  EyeIcon,
  KeyRoundIcon,
  Loader2Icon,
  PencilIcon,
  PlusIcon,
  SearchIcon,
  Trash2Icon,
  UsersRoundIcon,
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
import { useAsyncResource } from "@/hooks/use-async-resource";
import { errorMessage, formatDateTime } from "@/lib/format";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import {
  createStudent,
  deleteStudent,
  getMeta,
  getStudent,
  listStudents,
  updateStudent,
  updateStudentCredentials,
} from "@/services/admin-api";
import type {
  MetaResponse,
  SemesterRef,
  StudentDetail,
  StudentSummary,
} from "@/types/admin";

const PAGE_SIZE = 10;
const PASSWORD_HINT =
  "At least 12 characters with uppercase, lowercase, number and symbol.";

function semesterLabel(semester: SemesterRef): string {
  return `Sem ${semester.semester_number} · AY ${semester.academic_year_start}-${semester.academic_year_end}`;
}

function StudentFormDialog({
  open,
  onOpenChange,
  meta,
  editing,
  onSaved,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  meta: MetaResponse | null;
  editing: StudentSummary | null;
  onSaved: () => void;
}) {
  const [usn, setUsn] = React.useState(editing?.usn ?? "");
  const [name, setName] = React.useState(editing?.name ?? "");
  const [serialNumber, setSerialNumber] = React.useState(editing?.serial_number ?? "");
  const [branchId, setBranchId] = React.useState(editing ? String(editing.branch_id) : "");
  const [semesterId, setSemesterId] = React.useState(editing ? String(editing.semester_id) : "");
  const [password, setPassword] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const branches = meta?.branches ?? [];
  const semesters = meta?.semesters ?? [];
  const branchItems = Object.fromEntries(branches.map((b) => [String(b.id), `${b.code} — ${b.name}`]));
  const semesterItems = Object.fromEntries(semesters.map((s) => [String(s.id), semesterLabel(s)]));

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);

    if (!editing) {
      if (!branchId || !semesterId) {
        setError("Choose a branch and semester for the student.");
        return;
      }
      if (!password) {
        setError("Set an initial password for the student.");
        return;
      }
    }

    setBusy(true);
    try {
      if (editing) {
        await updateStudent(editing.id, {
          usn: usn.trim(),
          name: name.trim(),
          serial_number: serialNumber.trim() || null,
          ...(branchId ? { branch_id: Number(branchId) } : {}),
          ...(semesterId ? { semester_id: Number(semesterId) } : {}),
        });
        toast.success("Student updated.");
      } else {
        await createStudent({
          usn: usn.trim(),
          name: name.trim(),
          serial_number: serialNumber.trim() || null,
          branch_id: Number(branchId),
          semester_id: Number(semesterId),
          password,
        });
        toast.success("Student created.");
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
            {editing ? "Edit student" : "Add student"}
          </DialogTitle>
          <DialogDescription>
            {editing
              ? "Update the student record. Credentials are managed separately."
              : "Create a student record and provision their initial login password."}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && (
            <p role="alert" className="rounded-xl border border-terracotta/30 bg-terracotta-soft px-3 py-2 text-sm text-terracotta">
              {error}
            </p>
          )}
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="student-usn">USN</Label>
              <Input
                id="student-usn"
                value={usn}
                onChange={(event) => setUsn(event.target.value)}
                placeholder="e.g. 1CS22CS001"
                maxLength={50}
                disabled={busy}
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="student-serial">Serial number (optional)</Label>
              <Input
                id="student-serial"
                value={serialNumber}
                onChange={(event) => setSerialNumber(event.target.value)}
                placeholder="e.g. SN-001"
                maxLength={100}
                disabled={busy}
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-name">Full name</Label>
            <Input
              id="student-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Student name"
              maxLength={255}
              disabled={busy}
              required
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Branch</Label>
              <Select
                items={branchItems}
                value={branchId}
                onValueChange={(value) => {
                  if (typeof value === "string") setBranchId(value);
                }}
                disabled={busy}
              >
                <SelectTrigger className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm">
                  <SelectValue placeholder="Select branch" />
                </SelectTrigger>
                <SelectContent>
                  {branches.map((branch) => (
                    <SelectItem key={branch.id} value={String(branch.id)}>
                      {branch.code} — {branch.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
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
          </div>

          {!editing && (
            <div className="space-y-1.5">
              <Label htmlFor="student-password">Initial password</Label>
              <Input
                id="student-password"
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter a strong password"
                maxLength={128}
                disabled={busy}
                required
              />
              <p className="text-xs text-muted-foreground">{PASSWORD_HINT}</p>
            </div>
          )}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />}
              {editing ? "Save changes" : "Create student"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function CredentialsDialog({
  open,
  onOpenChange,
  student,
  onSaved,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  student: StudentSummary | null;
  onSaved: () => void;
}) {
  const [statusValue, setStatusValue] = React.useState<"active" | "disabled">(
    student?.account_status ?? "active",
  );
  const [password, setPassword] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const statusItems: Record<string, string> = { active: "Active", disabled: "Disabled" };

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!student || busy) return;
    setError(null);
    if (!password && statusValue === student.account_status) {
      setError("Change the account status or provide a new password.");
      return;
    }
    setBusy(true);
    try {
      await updateStudentCredentials(student.id, {
        account_status: statusValue,
        ...(password ? { password } : {}),
      });
      toast.success("Student credentials updated.");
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
          <DialogTitle className="font-display text-2xl leading-tight">Manage credentials</DialogTitle>
          <DialogDescription>
            {student ? `${student.name} (${student.usn})` : ""} — update account access or set a new
            password. Passwords are hashed and never shown again.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && (
            <p role="alert" className="rounded-xl border border-terracotta/30 bg-terracotta-soft px-3 py-2 text-sm text-terracotta">
              {error}
            </p>
          )}
          <div className="space-y-1.5">
            <Label>Account status</Label>
            <Select
              items={statusItems}
              value={statusValue}
              onValueChange={(value) => {
                if (value === "active" || value === "disabled") setStatusValue(value);
              }}
              disabled={busy}
            >
              <SelectTrigger className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="active">Active</SelectItem>
                <SelectItem value="disabled">Disabled</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="credential-password">New password (optional)</Label>
            <Input
              id="credential-password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Leave blank to keep current password"
              maxLength={128}
              disabled={busy}
            />
            <p className="text-xs text-muted-foreground">{PASSWORD_HINT}</p>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />}
              Save credentials
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function StudentDetailDialog({
  studentId,
  onClose,
}: {
  studentId: number;
  onClose: () => void;
}) {
  const [detail, setDetail] = React.useState<StudentDetail | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<unknown>(null);

  React.useEffect(() => {
    let cancelled = false;
    getStudent(studentId)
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
  }, [studentId]);

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">
            {detail ? `${detail.name}` : "Student record"}
          </DialogTitle>
          <DialogDescription>
            {detail
              ? `${detail.usn} · ${detail.branch_code} · Semester ${detail.semester_number} · AY ${detail.academic_year_start}-${detail.academic_year_end}`
              : "Loading student record and enrollments…"}
          </DialogDescription>
        </DialogHeader>

        {loading ? (
          <TableLoading rows={3} label="Loading student record…" />
        ) : error ? (
          <ErrorPanel compact error={error} />
        ) : detail ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-xl border border-black/15 bg-ivory p-3">
                <p className="eyebrow">Status</p>
                <Badge
                  variant={detail.account_status === "active" ? "default" : "destructive"}
                  className="mt-1.5"
                >
                  {detail.account_status === "active" ? "Active" : "Disabled"}
                </Badge>
              </div>
              <div className="rounded-xl border border-black/15 bg-ivory p-3">
                <p className="eyebrow">Serial</p>
                <p className="mt-1 text-sm font-semibold">{detail.serial_number ?? "—"}</p>
              </div>
              <div className="rounded-xl border border-black/15 bg-ivory p-3">
                <p className="eyebrow">Branch</p>
                <p className="mt-1 text-sm font-semibold">{detail.branch_code}</p>
              </div>
              <div className="rounded-xl border border-black/15 bg-ivory p-3">
                <p className="eyebrow">Enrolled</p>
                <p className="mt-1 text-sm font-semibold">{detail.enrollments.length}</p>
              </div>
            </div>

            <div>
              <p className="eyebrow mb-2">Subject enrollments and attendance</p>
              {detail.enrollments.length === 0 ? (
                <EmptyPanel
                  icon={UsersRoundIcon}
                  title="No enrollments"
                  description="Enroll this student in a subject from the Subjects section."
                />
              ) : (
                <div className="overflow-hidden rounded-xl border border-black/15">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Subject</TableHead>
                        <TableHead className="text-right">Attended</TableHead>
                        <TableHead className="text-right">Total</TableHead>
                        <TableHead className="text-right">%</TableHead>
                        <TableHead>Updated</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {detail.enrollments.map((item) => (
                        <TableRow key={item.student_subject_id}>
                          <TableCell>
                            <span className="font-semibold">{item.subject_code}</span>
                            <span className="ml-2 text-xs text-muted-foreground">
                              {item.subject_name}
                            </span>
                          </TableCell>
                          <TableCell className="text-right tabular-nums">{item.attended_classes}</TableCell>
                          <TableCell className="text-right tabular-nums">{item.total_classes}</TableCell>
                          <TableCell className="text-right font-semibold tabular-nums">
                            {item.attendance_percentage}%
                          </TableCell>
                          <TableCell className="text-xs text-muted-foreground">
                            {formatDateTime(item.updated_at)}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </div>
          </div>
        ) : null}
      </DialogContent>
    </Dialog>
  );
}

export function StudentsPage() {
  const [searchInput, setSearchInput] = React.useState("");
  const search = useDebouncedValue(searchInput, 300);
  const [branchFilter, setBranchFilter] = React.useState("all");
  const [semesterFilter, setSemesterFilter] = React.useState("all");
  const [statusFilter, setStatusFilter] = React.useState("all");
  const [page, setPage] = React.useState(1);

  const [formOpen, setFormOpen] = React.useState(false);
  const [editing, setEditing] = React.useState<StudentSummary | null>(null);
  const [credentialsFor, setCredentialsFor] = React.useState<StudentSummary | null>(null);
  const [detailId, setDetailId] = React.useState<number | null>(null);
  const [deleteTarget, setDeleteTarget] = React.useState<StudentSummary | null>(null);
  const [deleteBusy, setDeleteBusy] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState<string | null>(null);

  const metaResource = useAsyncResource(() => getMeta(), "admin-meta");
  const meta = metaResource.data;

  const key = JSON.stringify([search, branchFilter, semesterFilter, statusFilter, page]);
  const { data, loading, error, reload } = useAsyncResource(
    () =>
      listStudents({
        search: search.trim() || undefined,
        branch_id: branchFilter === "all" ? undefined : Number(branchFilter),
        semester_id: semesterFilter === "all" ? undefined : Number(semesterFilter),
        account_status: statusFilter === "all" ? undefined : statusFilter,
        page,
        page_size: PAGE_SIZE,
      }),
    key,
  );

  const branches = meta?.branches ?? [];
  const semesters = meta?.semesters ?? [];
  const branchItems: Record<string, string> = {
    all: "All branches",
    ...Object.fromEntries(branches.map((b) => [String(b.id), b.code])),
  };
  const semesterItems: Record<string, string> = {
    all: "All semesters",
    ...Object.fromEntries(semesters.map((s) => [String(s.id), `Sem ${s.semester_number} (${s.academic_year_start}-${s.academic_year_end})`])),
  };
  const statusItems: Record<string, string> = {
    all: "All statuses",
    active: "Active",
    disabled: "Disabled",
  };

  async function handleDelete() {
    if (!deleteTarget) return;
    setDeleteBusy(true);
    setDeleteError(null);
    try {
      await deleteStudent(deleteTarget.id);
      toast.success(`Deleted ${deleteTarget.name}.`);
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
        eyebrow="Student management"
        title={
          <>
            Student <span className="highlight-word">records</span>
          </>
        }
        description="Search, filter and maintain student profiles, account status, credentials and enrollments."
        action={
          <Button
            type="button"
            onClick={() => {
              setEditing(null);
              setFormOpen(true);
            }}
          >
            <PlusIcon className="size-4" aria-hidden="true" />
            Add student
          </Button>
        }
      />

      <div className="tactile-card mb-4 p-4">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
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
              placeholder="Search USN or name…"
              aria-label="Search students"
              className="pl-9"
              maxLength={100}
            />
          </div>
          <Select
            items={branchItems}
            value={branchFilter}
            onValueChange={(value) => {
              if (typeof value === "string") {
                setBranchFilter(value);
                setPage(1);
              }
            }}
          >
            <SelectTrigger
              aria-label="Filter by branch"
              className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All branches</SelectItem>
              {branches.map((branch) => (
                <SelectItem key={branch.id} value={String(branch.id)}>
                  {branch.code} — {branch.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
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
          <Select
            items={statusItems}
            value={statusFilter}
            onValueChange={(value) => {
              if (typeof value === "string") {
                setStatusFilter(value);
                setPage(1);
              }
            }}
          >
            <SelectTrigger
              aria-label="Filter by account status"
              className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All statuses</SelectItem>
              <SelectItem value="active">Active</SelectItem>
              <SelectItem value="disabled">Disabled</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {metaResource.error && !meta ? (
        <ErrorPanel compact title="Could not load branches and semesters" error={metaResource.error} />
      ) : null}

      {loading && !data ? (
        <TableLoading label="Loading students…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorPanel compact error={error} onRetry={reload} className="mb-4" /> : null}
          {data.items.length === 0 ? (
            <EmptyPanel
              icon={UsersRoundIcon}
              title="No students match these filters"
              description="Adjust the search or filters, or add a new student record."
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
                  Add student
                </Button>
              }
            />
          ) : (
            <div className="tactile-card overflow-hidden">
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-ivory hover:bg-ivory">
                      <TableHead>Student</TableHead>
                      <TableHead>Branch</TableHead>
                      <TableHead>Semester</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead className="text-right">Enrolled</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.items.map((student) => (
                      <TableRow key={student.id}>
                        <TableCell>
                          <p className="font-semibold text-foreground">{student.name}</p>
                          <p className="text-xs text-muted-foreground">
                            {student.usn}
                            {student.serial_number ? ` · ${student.serial_number}` : ""}
                          </p>
                        </TableCell>
                        <TableCell>
                          <span className="font-semibold">{student.branch_code}</span>
                          <p className="text-xs text-muted-foreground">{student.branch_name}</p>
                        </TableCell>
                        <TableCell>
                          <p className="text-sm">Sem {student.semester_number}</p>
                          <p className="text-xs text-muted-foreground">
                            {student.academic_year_start}-{student.academic_year_end}
                          </p>
                        </TableCell>
                        <TableCell>
                          <Badge variant={student.account_status === "active" ? "default" : "destructive"}>
                            {student.account_status === "active" ? "Active" : "Disabled"}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-right tabular-nums">{student.enrolled_subjects}</TableCell>
                        <TableCell>
                          <div className="flex justify-end gap-1">
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              aria-label={`View ${student.name}`}
                              title="View record"
                              onClick={() => setDetailId(student.id)}
                            >
                              <EyeIcon className="size-4" aria-hidden="true" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              aria-label={`Edit ${student.name}`}
                              title="Edit"
                              onClick={() => {
                                setEditing(student);
                                setFormOpen(true);
                              }}
                            >
                              <PencilIcon className="size-4" aria-hidden="true" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              aria-label={`Manage credentials for ${student.name}`}
                              title="Credentials"
                              onClick={() => setCredentialsFor(student)}
                            >
                              <KeyRoundIcon className="size-4" aria-hidden="true" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              className="text-terracotta hover:bg-terracotta-soft"
                              aria-label={`Delete ${student.name}`}
                              title="Delete"
                              onClick={() => {
                                setDeleteError(null);
                                setDeleteTarget(student);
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
        <StudentFormDialog
          key={editing?.id ?? "new"}
          open={formOpen}
          onOpenChange={setFormOpen}
          meta={meta}
          editing={editing}
          onSaved={reload}
        />
      )}

      {credentialsFor && (
        <CredentialsDialog
          key={credentialsFor.id}
          open={credentialsFor !== null}
          onOpenChange={(open) => {
            if (!open) setCredentialsFor(null);
          }}
          student={credentialsFor}
          onSaved={reload}
        />
      )}

      {detailId !== null && (
        <StudentDetailDialog
          key={detailId}
          studentId={detailId}
          onClose={() => setDetailId(null)}
        />
      )}

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
        title="Delete this student?"
        description={
          deleteTarget
            ? `This permanently removes ${deleteTarget.name} (${deleteTarget.usn}) along with their credentials, enrollments, attendance, assignment statuses and reset requests.`
            : ""
        }
        confirmLabel="Delete student"
        destructive
        busy={deleteBusy}
        error={deleteError}
        onConfirm={handleDelete}
      />
    </div>
  );
}
