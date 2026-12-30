"use client";

import * as React from "react";
import {
  CheckIcon,
  KeyRoundIcon,
  Loader2Icon,
  RefreshCwIcon,
  SearchIcon,
  XIcon,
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
  approvePasswordReset,
  listPasswordResets,
  rejectPasswordReset,
} from "@/services/admin-api";
import type { PasswordResetRequestItem } from "@/types/admin";

const PAGE_SIZE = 10;
const PASSWORD_HINT =
  "At least 12 characters with uppercase, lowercase, number and symbol.";

function resetBadgeVariant(status: PasswordResetRequestItem["status"]) {
  if (status === "pending") return "default" as const;
  if (status === "completed") return "secondary" as const;
  return "destructive" as const;
}

function ApproveDialog({
  request,
  onClose,
  onDone,
}: {
  request: PasswordResetRequestItem;
  onClose: () => void;
  onDone: () => void;
}) {
  const usesProposedPassword = request.has_proposed_password;
  const [password, setPassword] = React.useState("");
  const [confirmPassword, setConfirmPassword] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    if (!usesProposedPassword && password !== confirmPassword) {
      setError("The passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      if (usesProposedPassword) {
        await approvePasswordReset(request.id);
      } else {
        await approvePasswordReset(request.id, password);
      }
      toast.success(`Password change approved for ${request.usn}.`);
      setPassword("");
      setConfirmPassword("");
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open onOpenChange={(open) => !open && !busy && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="font-display text-2xl leading-tight">Approve password reset</DialogTitle>
          <DialogDescription>
            {usesProposedPassword
              ? `Approve the password change requested by ${request.student_name} (${request.usn}). Their proposed password is stored only as a secure hash and cannot be viewed; approving activates it, revokes existing sessions, and is recorded in the audit log.`
              : `Set a new temporary password for ${request.student_name} (${request.usn}). The password is hashed before storage, existing sessions are revoked, and this action is attributed to you in the audit log.`}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && (
            <p role="alert" className="rounded-xl border border-terracotta/30 bg-terracotta-soft px-3 py-2 text-sm text-terracotta">
              {error}
            </p>
          )}
          {usesProposedPassword ? (
            <div className="rounded-xl border border-black/10 bg-ivory/70 px-3.5 py-3 text-xs leading-relaxed text-muted-foreground">
              This request was submitted from the Student Portal login page. The proposed password
              hash is applied directly without being displayed to administrators.
            </div>
          ) : (
            <>
              <div className="space-y-1.5">
                <Label htmlFor="reset-new-password">New password</Label>
                <Input
                  id="reset-new-password"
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
              <div className="space-y-1.5">
                <Label htmlFor="reset-confirm-password">Confirm new password</Label>
                <Input
                  id="reset-confirm-password"
                  type="password"
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="Re-enter the password"
                  maxLength={128}
                  disabled={busy}
                  required
                />
              </div>
            </>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />}
              {usesProposedPassword ? "Approve request" : "Approve and set password"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function PasswordResetPage() {
  const [searchInput, setSearchInput] = React.useState("");
  const search = useDebouncedValue(searchInput, 300);
  const [statusFilter, setStatusFilter] = React.useState("all");
  const [page, setPage] = React.useState(1);

  const [approveTarget, setApproveTarget] = React.useState<PasswordResetRequestItem | null>(null);
  const [rejectTarget, setRejectTarget] = React.useState<PasswordResetRequestItem | null>(null);
  const [rejectBusy, setRejectBusy] = React.useState(false);
  const [rejectError, setRejectError] = React.useState<string | null>(null);

  const key = JSON.stringify([search, statusFilter, page]);
  const { data, loading, error, reload } = useAsyncResource(
    () =>
      listPasswordResets({
        status: statusFilter === "all" ? undefined : statusFilter,
        search: search.trim() || undefined,
        page,
        page_size: PAGE_SIZE,
      }),
    key,
  );

  const statusItems: Record<string, string> = {
    all: "All requests",
    pending: "Pending",
    completed: "Completed",
    rejected: "Rejected",
  };

  async function handleReject() {
    if (!rejectTarget) return;
    setRejectBusy(true);
    setRejectError(null);
    try {
      await rejectPasswordReset(rejectTarget.id);
      toast.success(`Rejected password reset request for ${rejectTarget.usn}.`);
      setRejectTarget(null);
      reload();
    } catch (err) {
      setRejectError(errorMessage(err));
    } finally {
      setRejectBusy(false);
    }
  }

  return (
    <div>
      <PageIntro
        eyebrow="Password reset requests"
        title={
          <>
            Reset <span className="highlight-word">requests</span>
          </>
        }
        description="Review password change requests submitted by students. Approving applies the stored secure password hash; rejection discards it and leaves the current password unchanged. Both are audited."
        action={
          <Button type="button" variant="outline" size="sm" onClick={reload} disabled={loading}>
            <RefreshCwIcon className={loading ? "size-4 animate-spin" : "size-4"} aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      <div className="tactile-card mb-4 p-4">
        <div className="grid gap-3 md:grid-cols-[1fr_14rem]">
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
              placeholder="Search student USN or name…"
              aria-label="Search password reset requests"
              className="pl-9"
              maxLength={100}
            />
          </div>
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
              aria-label="Filter by status"
              className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All requests</SelectItem>
              <SelectItem value="pending">Pending</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
              <SelectItem value="rejected">Rejected</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {loading && !data ? (
        <TableLoading label="Loading password reset requests…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorPanel compact error={error} onRetry={reload} className="mb-4" /> : null}
          {data.items.length === 0 ? (
            <EmptyPanel
              icon={KeyRoundIcon}
              title="No password reset requests match"
              description="Requests submitted by students will appear here for review."
            />
          ) : (
            <div className="tactile-card overflow-hidden">
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-ivory hover:bg-ivory">
                      <TableHead>Student</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Requested</TableHead>
                      <TableHead>Resolved</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.items.map((request) => (
                      <TableRow key={request.id}>
                        <TableCell>
                          <p className="font-semibold text-foreground">{request.student_name}</p>
                          <p className="text-xs text-muted-foreground">{request.usn}</p>
                        </TableCell>
                        <TableCell>
                          <Badge variant={resetBadgeVariant(request.status)} className="capitalize">
                            {request.status}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          <p>{formatDateTime(request.requested_at)}</p>
                          <p>
                            {request.has_proposed_password
                              ? "Student-submitted request"
                              : "Admin-assisted reset"}
                          </p>
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {request.resolved_at ? (
                            <>
                              <p className="text-foreground">
                                {formatDateTime(request.resolved_at)}
                              </p>
                              <p>
                                by {request.resolved_by_username ?? `admin #${request.resolved_by ?? "—"}`}
                              </p>
                            </>
                          ) : (
                            "—"
                          )}
                        </TableCell>
                        <TableCell className="text-right">
                          {request.status === "pending" ? (
                            <div className="flex justify-end gap-1.5">
                              <Button
                                type="button"
                                size="xs"
                                onClick={() => setApproveTarget(request)}
                              >
                                <CheckIcon className="size-3.5" aria-hidden="true" />
                                Approve
                              </Button>
                              <Button
                                type="button"
                                variant="outline"
                                size="xs"
                                className="text-terracotta"
                                onClick={() => {
                                  setRejectError(null);
                                  setRejectTarget(request);
                                }}
                              >
                                <XIcon className="size-3.5" aria-hidden="true" />
                                Reject
                              </Button>
                            </div>
                          ) : (
                            <span className="text-xs text-muted-foreground">Resolved</span>
                          )}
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

      {approveTarget && (
        <ApproveDialog
          key={approveTarget.id}
          request={approveTarget}
          onClose={() => setApproveTarget(null)}
          onDone={() => {
            setApproveTarget(null);
            reload();
          }}
        />
      )}

      <ConfirmDialog
        open={rejectTarget !== null}
        onOpenChange={(open) => {
          if (!open) setRejectTarget(null);
        }}
        title="Reject this reset request?"
        description={
          rejectTarget
            ? `The password reset request from ${rejectTarget.student_name} (${rejectTarget.usn}) will be marked rejected. Their current password remains unchanged.`
            : ""
        }
        confirmLabel="Reject request"
        destructive
        busy={rejectBusy}
        error={rejectError}
        onConfirm={handleReject}
      />
    </div>
  );
}
