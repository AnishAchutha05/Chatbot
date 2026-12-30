"use client";

import * as React from "react";
import {
  CalendarCheckIcon,
  Loader2Icon,
  PencilIcon,
  RefreshCwIcon,
  SearchIcon,
} from "lucide-react";
import { toast } from "sonner";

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
import { errorMessage, formatDateTime, formatPercent } from "@/lib/format";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { getMeta, listAttendance, upsertAttendance } from "@/services/admin-api";
import type { AttendanceRecordItem } from "@/types/admin";

const PAGE_SIZE = 15;

function AttendanceEditDialog({
  record,
  onClose,
  onSaved,
}: {
  record: AttendanceRecordItem;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [attended, setAttended] = React.useState(String(record.attended_classes));
  const [total, setTotal] = React.useState(String(record.total_classes));
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const attendedNum = Number(attended);
  const totalNum = Number(total);
  const validNumbers =
    Number.isInteger(attendedNum) &&
    Number.isInteger(totalNum) &&
    attendedNum >= 0 &&
    totalNum >= 0;
  const previewPercent =
    validNumbers && totalNum > 0 ? Math.round((attendedNum / totalNum) * 1000) / 10 : 0;

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    if (!validNumbers) {
      setError("Enter whole numbers of classes (0 or more).");
      return;
    }
    if (attendedNum > totalNum) {
      setError("Attended classes cannot exceed total classes.");
      return;
    }
    setBusy(true);
    try {
      await upsertAttendance(record.student_subject_id, {
        attended_classes: attendedNum,
        total_classes: totalNum,
      });
      toast.success("Attendance saved.");
      onClose();
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">Update attendance</DialogTitle>
          <DialogDescription>
            {record.student_name} ({record.usn}) · {record.subject_code} {record.subject_name}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && (
            <p role="alert" className="rounded-xl border border-terracotta/30 bg-terracotta-soft px-3 py-2 text-sm text-terracotta">
              {error}
            </p>
          )}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label htmlFor="attendance-attended">Attended classes</Label>
              <Input
                id="attendance-attended"
                type="number"
                min={0}
                step={1}
                value={attended}
                onChange={(event) => setAttended(event.target.value)}
                disabled={busy}
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="attendance-total">Total classes</Label>
              <Input
                id="attendance-total"
                type="number"
                min={0}
                step={1}
                value={total}
                onChange={(event) => setTotal(event.target.value)}
                disabled={busy}
                required
              />
            </div>
          </div>
          <div className="flex items-center justify-between rounded-xl border border-black/15 bg-ivory px-3.5 py-2.5 text-sm">
            <span className="text-muted-foreground">Calculated attendance</span>
            <span className="font-semibold tabular-nums">
              {validNumbers && attendedNum <= totalNum ? formatPercent(previewPercent) : "—"}
            </span>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />}
              Save attendance
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function AttendancePage() {
  const [searchInput, setSearchInput] = React.useState("");
  const search = useDebouncedValue(searchInput, 300);
  const [subjectFilter, setSubjectFilter] = React.useState("all");
  const [page, setPage] = React.useState(1);
  const [editing, setEditing] = React.useState<AttendanceRecordItem | null>(null);

  const metaResource = useAsyncResource(() => getMeta(), "admin-meta");
  const subjects = metaResource.data?.subjects ?? [];

  const key = JSON.stringify([search, subjectFilter, page]);
  const { data, loading, error, reload } = useAsyncResource(
    () =>
      listAttendance({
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

  return (
    <div>
      <PageIntro
        eyebrow="Attendance management"
        title={
          <>
            Attendance <span className="highlight-word">records</span>
          </>
        }
        description="Review attendance for enrolled students and update attended and total class counts. Attended classes can never exceed total classes."
        action={
          <Button type="button" variant="outline" size="sm" onClick={reload} disabled={loading}>
            <RefreshCwIcon className={loading ? "size-4 animate-spin" : "size-4"} aria-hidden="true" />
            Refresh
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
              placeholder="Search by student USN or name…"
              aria-label="Search attendance by student"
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
        <TableLoading label="Loading attendance…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorPanel compact error={error} onRetry={reload} className="mb-4" /> : null}
          {data.items.length === 0 ? (
            <EmptyPanel
              icon={CalendarCheckIcon}
              title="No attendance records match"
              description="Attendance rows appear for students enrolled in subjects. Adjust filters or enroll students from the Subjects section."
            />
          ) : (
            <div className="tactile-card overflow-hidden">
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-ivory hover:bg-ivory">
                      <TableHead>Student</TableHead>
                      <TableHead>Subject</TableHead>
                      <TableHead className="text-right">Attended</TableHead>
                      <TableHead className="text-right">Total</TableHead>
                      <TableHead className="text-right">Percentage</TableHead>
                      <TableHead>Updated</TableHead>
                      <TableHead className="text-right">Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.items.map((record) => (
                      <TableRow key={record.student_subject_id}>
                        <TableCell>
                          <p className="font-semibold text-foreground">{record.student_name}</p>
                          <p className="text-xs text-muted-foreground">
                            {record.usn} · {record.branch_code}
                          </p>
                        </TableCell>
                        <TableCell>
                          <p className="font-semibold">{record.subject_code}</p>
                          <p className="text-xs text-muted-foreground">{record.subject_name}</p>
                        </TableCell>
                        <TableCell className="text-right tabular-nums">{record.attended_classes}</TableCell>
                        <TableCell className="text-right tabular-nums">{record.total_classes}</TableCell>
                        <TableCell className="text-right">
                          <Badge
                            variant={
                              record.total_classes === 0
                                ? "secondary"
                                : record.attendance_percentage >= 85
                                  ? "default"
                                  : record.attendance_percentage >= 75
                                    ? "secondary"
                                    : "destructive"
                            }
                          >
                            {formatPercent(record.attendance_percentage)}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {record.updated_at ? formatDateTime(record.updated_at) : "Not recorded"}
                        </TableCell>
                        <TableCell className="text-right">
                          <Button
                            type="button"
                            variant="outline"
                            size="xs"
                            onClick={() => setEditing(record)}
                          >
                            <PencilIcon className="size-3.5" aria-hidden="true" />
                            Update
                          </Button>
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

      {editing && (
        <AttendanceEditDialog
          key={`${editing.student_subject_id}-${editing.attended_classes}-${editing.total_classes}`}
          record={editing}
          onClose={() => setEditing(null)}
          onSaved={reload}
        />
      )}
    </div>
  );
}
