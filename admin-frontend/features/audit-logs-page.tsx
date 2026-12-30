"use client";

import * as React from "react";
import { RefreshCwIcon, ScrollTextIcon, SearchIcon } from "lucide-react";

import { EmptyPanel } from "@/components/common/empty-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { TableLoading } from "@/components/common/loading-panel";
import { Pagination } from "@/components/common/pagination";
import { PageIntro } from "@/components/common/page-heading";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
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
import { formatDateTime } from "@/lib/format";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { listAuditLogs } from "@/services/admin-api";

const PAGE_SIZE = 25;

const ENTITY_TYPES = [
  "admin",
  "student",
  "subject",
  "attendance",
  "assignment",
  "syllabus_document",
  "password_reset_request",
];

export function AuditLogsPage() {
  const [actionInput, setActionInput] = React.useState("");
  const action = useDebouncedValue(actionInput, 300);
  const [entityType, setEntityType] = React.useState("all");
  const [page, setPage] = React.useState(1);

  const key = JSON.stringify([action, entityType, page]);
  const { data, loading, error, reload } = useAsyncResource(
    () =>
      listAuditLogs({
        action: action.trim() || undefined,
        entity_type: entityType === "all" ? undefined : entityType,
        page,
        page_size: PAGE_SIZE,
      }),
    key,
  );

  const entityItems: Record<string, string> = {
    all: "All entity types",
    ...Object.fromEntries(ENTITY_TYPES.map((type) => [type, type.replace(/_/g, " ")])),
  };

  return (
    <div>
      <PageIntro
        eyebrow="Audit logs"
        title={
          <>
            Admin <span className="highlight-word">audit trail</span>
          </>
        }
        description="Read-only record of administrative and student-request events. Entries capture the actor, action, entity and time — never passwords or secrets."
        action={
          <Button type="button" variant="outline" size="sm" onClick={reload} disabled={loading}>
            <RefreshCwIcon className={loading ? "size-4 animate-spin" : "size-4"} aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      <div className="tactile-card mb-4 p-4">
        <div className="grid gap-3 md:grid-cols-[1fr_16rem]">
          <div className="relative">
            <SearchIcon
              className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              type="search"
              value={actionInput}
              onChange={(event) => {
                setActionInput(event.target.value);
                setPage(1);
              }}
              placeholder="Filter by action, e.g. student.created…"
              aria-label="Filter audit logs by action"
              className="pl-9"
              maxLength={255}
            />
          </div>
          <Select
            items={entityItems}
            value={entityType}
            onValueChange={(value) => {
              if (typeof value === "string") {
                setEntityType(value);
                setPage(1);
              }
            }}
          >
            <SelectTrigger
              aria-label="Filter by entity type"
              className="h-11! w-full rounded-xl border-[1.5px] border-input bg-white px-3 text-sm"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All entity types</SelectItem>
              {ENTITY_TYPES.map((type) => (
                <SelectItem key={type} value={type}>
                  {type.replace(/_/g, " ")}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {loading && !data ? (
        <TableLoading label="Loading audit logs…" />
      ) : error && !data ? (
        <ErrorPanel error={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorPanel compact error={error} onRetry={reload} className="mb-4" /> : null}
          {data.items.length === 0 ? (
            <EmptyPanel
              icon={ScrollTextIcon}
              title="No audit entries match"
              description="Adjust the filters or wait for administrative actions to be recorded."
            />
          ) : (
            <div className="tactile-card overflow-hidden">
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-ivory hover:bg-ivory">
                      <TableHead>Timestamp</TableHead>
                      <TableHead>Admin</TableHead>
                      <TableHead>Action</TableHead>
                      <TableHead>Entity</TableHead>
                      <TableHead className="text-right">Entity ID</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.items.map((item) => (
                      <TableRow key={item.id}>
                        <TableCell className="text-xs text-muted-foreground">
                          {formatDateTime(item.timestamp)}
                        </TableCell>
                        <TableCell className="text-sm font-semibold">
                          {item.admin_username ?? "Student / system"}
                          {item.admin_id !== null && (
                            <span className="ml-1.5 text-xs font-normal text-muted-foreground">
                              #{item.admin_id}
                            </span>
                          )}
                        </TableCell>
                        <TableCell>
                          <Badge variant="secondary" className="font-mono text-[0.68rem]">
                            {item.action}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-sm capitalize">
                          {item.entity_type.replace(/_/g, " ")}
                        </TableCell>
                        <TableCell className="text-right text-sm tabular-nums text-muted-foreground">
                          {item.entity_id ?? "—"}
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
    </div>
  );
}
