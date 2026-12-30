"use client";

import * as React from "react";
import {
  CheckCircle2Icon,
  FileClockIcon,
  FileUpIcon,
  Loader2Icon,
  PowerOffIcon,
  RefreshCwIcon,
  RotateCcwIcon,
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
import { useAsyncResource } from "@/hooks/use-async-resource";
import { errorMessage, formatDateTime } from "@/lib/format";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import {
  activateSyllabus,
  deactivateSyllabus,
  deleteSyllabus,
  getMeta,
  ingestSyllabus,
  listSyllabus,
} from "@/services/admin-api";
import type { SyllabusDocumentSummary } from "@/types/admin";

const PAGE_SIZE = 10;

function IngestDialog({
  open,
  onOpenChange,
  onIngested,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onIngested: (subjectCode: string, version: string) => void;
}) {
  const metaResource = useAsyncResource(() => getMeta(), "admin-meta-syllabus");
  const meta = metaResource.data;
  const subjects = meta?.subjects ?? [];
  const years = meta?.academic_years ?? [];

  const [subjectId, setSubjectId] = React.useState("");
  const [yearId, setYearId] = React.useState("");
  const [version, setVersion] = React.useState("");
  const [setActive, setSetActive] = React.useState(true);
  const [file, setFile] = React.useState<File | null>(null);
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const subjectItems = Object.fromEntries(
    subjects.map((s) => [String(s.id), `${s.subject_code} — ${s.subject_name}`]),
  );
  const yearItems = Object.fromEntries(
    years.map((y) => [String(y.id), `AY ${y.start_year}-${y.end_year}`]),
  );

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    const subject = subjects.find((s) => String(s.id) === subjectId);
    const year = years.find((y) => String(y.id) === yearId);
    if (!subject) {
      setError("Choose the subject this syllabus belongs to.");
      return;
    }
    if (!year) {
      setError("Choose the academic year for this syllabus.");
      return;
    }
    if (!version.trim()) {
      setError("Enter a version label (for example v1).");
      return;
    }
    if (!file) {
      setError("Select a PDF syllabus document to upload.");
      return;
    }
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported.");
      return;
    }

    setBusy(true);
    try {
      const result = await ingestSyllabus({
        subject_code: subject.subject_code,
        academic_year_start: year.start_year,
        academic_year_end: year.end_year,
        version: version.trim(),
        set_active: setActive,
        file,
      });
      toast.success(
        `Ingested ${result.subject_code} ${result.version} (${result.chunk_count} chunk${result.chunk_count === 1 ? "" : "s"}).`,
      );
      onOpenChange(false);
      onIngested(result.subject_code, result.version);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!busy) onOpenChange(next);
      }}
    >
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">Upload syllabus PDF</DialogTitle>
          <DialogDescription>
            The PDF is parsed with Docling, chunked and embedded into the subject knowledge base.
            Duplicate subject/year/version combinations are rejected.
          </DialogDescription>
        </DialogHeader>

        {metaResource.loading && !meta ? (
          <TableLoading rows={2} label="Loading subjects and academic years…" />
        ) : metaResource.error && !meta ? (
          <ErrorPanel compact error={metaResource.error} onRetry={metaResource.reload} />
        ) : subjects.length === 0 || years.length === 0 ? (
          <EmptyPanel
            icon={FileClockIcon}
            title="Reference data required"
            description="Create an academic year, semester and subject before uploading a syllabus document."
          />
        ) : (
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

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label>Academic year</Label>
                <Select
                  items={yearItems}
                  value={yearId}
                  onValueChange={(value) => {
                    if (typeof value === "string") setYearId(value);
                  }}
                  disabled={busy}
                >
                  <SelectTrigger className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm">
                    <SelectValue placeholder="Select academic year" />
                  </SelectTrigger>
                  <SelectContent>
                    {years.map((year) => (
                      <SelectItem key={year.id} value={String(year.id)}>
                        AY {year.start_year}-{year.end_year}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="syllabus-version">Version</Label>
                <Input
                  id="syllabus-version"
                  value={version}
                  onChange={(event) => setVersion(event.target.value)}
                  placeholder="e.g. v1"
                  maxLength={50}
                  disabled={busy}
                  required
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="syllabus-file">Syllabus PDF</Label>
              <Input
                id="syllabus-file"
                type="file"
                accept="application/pdf,.pdf"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                disabled={busy}
                required
                className="h-auto py-2 file:mr-3 file:rounded-lg file:border-[1.5px] file:border-black file:bg-cream file:px-3 file:py-1.5 file:text-xs file:font-semibold"
              />
              {file && (
                <p className="text-xs text-muted-foreground">
                  {file.name} · {(file.size / 1024).toFixed(1)} KB
                </p>
              )}
            </div>

            <label className="flex items-start gap-2.5 rounded-xl border border-black/15 bg-ivory px-3.5 py-3 text-sm">
              <input
                type="checkbox"
                checked={setActive}
                onChange={(event) => setSetActive(event.target.checked)}
                disabled={busy}
                className="mt-0.5 size-4 accent-[#403e3d]"
              />
              <span>
                <span className="block font-semibold">Set as active syllabus</span>
                <span className="block text-xs text-muted-foreground">
                  Replaces the currently active version for this subject and academic year.
                </span>
              </span>
            </label>

            {busy && (
              <p className="flex items-start gap-2 rounded-xl border border-black/15 bg-cream px-3.5 py-2.5 text-xs leading-relaxed text-muted-foreground">
                <Loader2Icon className="mt-0.5 size-4 shrink-0 animate-spin" aria-hidden="true" />
                Processing the PDF with Docling and generating embeddings. This can take a moment —
                keep this dialog open.
              </p>
            )}

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => onOpenChange(false)}
                disabled={busy}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={busy}>
                {busy ? (
                  <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />
                ) : (
                  <FileUpIcon className="size-4" aria-hidden="true" />
                )}
                {busy ? "Ingesting…" : "Ingest syllabus"}
              </Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
}

export function SyllabusPage() {
  const [searchInput, setSearchInput] = React.useState("");
  const search = useDebouncedValue(searchInput, 300);
  const [subjectFilter, setSubjectFilter] = React.useState("all");
  const [activeFilter, setActiveFilter] = React.useState("all");
  const [page, setPage] = React.useState(1);

  const [ingestOpen, setIngestOpen] = React.useState(false);
  const [activateTarget, setActivateTarget] = React.useState<SyllabusDocumentSummary | null>(null);
  const [activateBusy, setActivateBusy] = React.useState(false);
  const [activateError, setActivateError] = React.useState<string | null>(null);
  const [deactivateTarget, setDeactivateTarget] = React.useState<SyllabusDocumentSummary | null>(null);
  const [deactivateBusy, setDeactivateBusy] = React.useState(false);
  const [deactivateError, setDeactivateError] = React.useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = React.useState<SyllabusDocumentSummary | null>(null);
  const [deleteBusy, setDeleteBusy] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState<string | null>(null);

  const metaResource = useAsyncResource(() => getMeta(), "admin-meta-syllabus-list");
  const subjects = metaResource.data?.subjects ?? [];

  const key = JSON.stringify([search, subjectFilter, activeFilter, page]);
  const { data, loading, error, reload } = useAsyncResource(
    () =>
      listSyllabus({
        search: search.trim() || undefined,
        subject_id: subjectFilter === "all" ? undefined : Number(subjectFilter),
        active: activeFilter === "all" ? undefined : activeFilter === "active",
        page,
        page_size: PAGE_SIZE,
      }),
    key,
  );

  const subjectItems: Record<string, string> = {
    all: "All subjects",
    ...Object.fromEntries(subjects.map((s) => [String(s.id), `${s.subject_code} — ${s.subject_name}`])),
  };
  const activeItems: Record<string, string> = {
    all: "All versions",
    active: "Active only",
    inactive: "Inactive only",
  };

  async function handleActivate() {
    if (!activateTarget) return;
    setActivateBusy(true);
    setActivateError(null);
    try {
      await activateSyllabus(activateTarget.id);
      toast.success(`Reactivated ${activateTarget.subject_code} ${activateTarget.version}.`);
      setActivateTarget(null);
      reload();
    } catch (err) {
      setActivateError(errorMessage(err));
    } finally {
      setActivateBusy(false);
    }
  }

  async function handleDeactivate() {
    if (!deactivateTarget) return;
    setDeactivateBusy(true);
    setDeactivateError(null);
    try {
      await deactivateSyllabus(deactivateTarget.id);
      toast.success(`Deactivated ${deactivateTarget.subject_code} ${deactivateTarget.version}.`);
      setDeactivateTarget(null);
      reload();
    } catch (err) {
      setDeactivateError(errorMessage(err));
    } finally {
      setDeactivateBusy(false);
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return;
    setDeleteBusy(true);
    setDeleteError(null);
    try {
      await deleteSyllabus(deleteTarget.id);
      toast.success(`Permanently deleted ${deleteTarget.subject_code} ${deleteTarget.version}.`);
      setDeleteTarget(null);
      if (data && data.items.length === 1 && page > 1) {
        setPage(page - 1);
      } else {
        reload();
      }
    } catch (err) {
      setDeleteError(errorMessage(err));
    } finally {
      setDeleteBusy(false);
    }
  }

  return (
    <div>
      <PageIntro
        eyebrow="Syllabus management"
        title={
          <>
            Syllabus <span className="highlight-word">library</span>
          </>
        }
        description="Ingest PDF syllabus documents through the existing Docling, chunking and embedding pipeline, and control which version is active."
        action={
          <div className="flex gap-2">
            <Button type="button" variant="outline" size="sm" onClick={reload} disabled={loading}>
              <RefreshCwIcon className={loading ? "size-4 animate-spin" : "size-4"} aria-hidden="true" />
              Refresh
            </Button>
            <Button type="button" onClick={() => setIngestOpen(true)}>
              <FileUpIcon className="size-4" aria-hidden="true" />
              Upload PDF
            </Button>
          </div>
        }
      />

      <div className="tactile-card mb-4 p-4">
        <div className="grid gap-3 md:grid-cols-[1fr_18rem_11rem]">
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
              placeholder="Search subject or version…"
              aria-label="Search syllabus documents"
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
          <Select
            items={activeItems}
            value={activeFilter}
            onValueChange={(value) => {
              if (typeof value === "string") {
                setActiveFilter(value);
                setPage(1);
              }
            }}
          >
            <SelectTrigger
              aria-label="Filter by active status"
              className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All versions</SelectItem>
              <SelectItem value="active">Active only</SelectItem>
              <SelectItem value="inactive">Inactive only</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {metaResource.error && !metaResource.data ? (
        <ErrorPanel compact title="Could not load subjects" error={metaResource.error} />
      ) : null}

      {loading && !data ? (
        <TableLoading label="Loading syllabus documents…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorPanel compact error={error} onRetry={reload} className="mb-4" /> : null}
          {data.items.length === 0 ? (
            <EmptyPanel
              icon={FileClockIcon}
              title="No syllabus documents match"
              description="Upload a PDF syllabus to build the subject knowledge base, or adjust the filters."
              action={
                <Button type="button" size="sm" onClick={() => setIngestOpen(true)}>
                  <FileUpIcon className="size-4" aria-hidden="true" />
                  Upload PDF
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
                      <TableHead>Academic year</TableHead>
                      <TableHead>Version</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead className="text-right">Chunks</TableHead>
                      <TableHead>Updated</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.items.map((doc) => (
                      <TableRow key={doc.id}>
                        <TableCell>
                          <p className="font-semibold text-foreground">{doc.subject_code}</p>
                          <p className="text-xs text-muted-foreground">{doc.subject_name}</p>
                        </TableCell>
                        <TableCell className="text-sm">
                          {doc.academic_year_start}-{doc.academic_year_end}
                        </TableCell>
                        <TableCell className="text-sm font-semibold">{doc.version}</TableCell>
                        <TableCell>
                          {doc.is_active ? (
                            <Badge variant="default" className="gap-1">
                              <CheckCircle2Icon className="size-3" aria-hidden="true" />
                              Active
                            </Badge>
                          ) : (
                            <Badge variant="secondary">Inactive</Badge>
                          )}
                        </TableCell>
                        <TableCell className="text-right tabular-nums">{doc.chunk_count}</TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {formatDateTime(doc.updated_at)}
                        </TableCell>
                        <TableCell className="text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            {doc.is_active ? (
                              <Button
                                type="button"
                                variant="outline"
                                size="xs"
                                onClick={() => {
                                  setDeactivateError(null);
                                  setDeactivateTarget(doc);
                                }}
                              >
                                <PowerOffIcon aria-hidden="true" />
                                Deactivate
                              </Button>
                            ) : (
                              <Button
                                type="button"
                                variant="outline"
                                size="xs"
                                onClick={() => {
                                  setActivateError(null);
                                  setActivateTarget(doc);
                                }}
                              >
                                <RotateCcwIcon aria-hidden="true" />
                                Reactivate
                              </Button>
                            )}
                            <Button
                              type="button"
                              variant="destructive"
                              size="xs"
                              onClick={() => {
                                setDeleteError(null);
                                setDeleteTarget(doc);
                              }}
                            >
                              <Trash2Icon aria-hidden="true" />
                              Delete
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

      {ingestOpen && (
        <IngestDialog
          open={ingestOpen}
          onOpenChange={setIngestOpen}
          onIngested={() => reload()}
        />
      )}

      <ConfirmDialog
        open={activateTarget !== null}
        onOpenChange={(open) => {
          if (!open) setActivateTarget(null);
        }}
        title="Reactivate this syllabus version?"
        description={
          activateTarget
            ? `${activateTarget.subject_code} ${activateTarget.version} (${activateTarget.academic_year_start}-${activateTarget.academic_year_end}) becomes the active syllabus for its subject and academic year. Any previously active version will be deactivated.`
            : ""
        }
        confirmLabel="Reactivate version"
        busy={activateBusy}
        error={activateError}
        onConfirm={handleActivate}
      />

      <ConfirmDialog
        open={deactivateTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeactivateTarget(null);
        }}
        title="Deactivate this syllabus version?"
        description={
          deactivateTarget
            ? `${deactivateTarget.subject_code} ${deactivateTarget.version} (${deactivateTarget.academic_year_start}-${deactivateTarget.academic_year_end}) will be excluded from student syllabus retrieval. Its document record, ${deactivateTarget.chunk_count} chunk${deactivateTarget.chunk_count === 1 ? "" : "s"} and embeddings are preserved and can be reactivated later.`
            : ""
        }
        confirmLabel="Deactivate version"
        busy={deactivateBusy}
        error={deactivateError}
        onConfirm={handleDeactivate}
      />

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
        title="Permanently delete this syllabus document?"
        description={
          deleteTarget
            ? `${deleteTarget.subject_code} ${deleteTarget.version} (${deleteTarget.academic_year_start}-${deleteTarget.academic_year_end}) and all ${deleteTarget.chunk_count} associated chunk${deleteTarget.chunk_count === 1 ? "" : "s"} and embeddings will be permanently deleted. This cannot be undone.`
            : ""
        }
        confirmLabel="Delete permanently"
        destructive
        busy={deleteBusy}
        error={deleteError}
        onConfirm={handleDelete}
      />
    </div>
  );
}
