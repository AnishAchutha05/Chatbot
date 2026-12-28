"use client";

import { Loader2Icon, MessageSquareTextIcon, PlusIcon, RefreshCwIcon, Trash2Icon, TriangleAlertIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { errorMessage, formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { ConversationSummary } from "@/types/api";

export function ConversationPanel({
  conversations,
  loading,
  error,
  activeId,
  deletingId,
  disabled,
  onSelect,
  onDelete,
  onNew,
  onRetry,
  className,
}: {
  conversations: ConversationSummary[];
  loading: boolean;
  error: unknown;
  activeId: number | null;
  deletingId: number | null;
  disabled: boolean;
  onSelect: (id: number) => void;
  onDelete: (id: number) => void;
  onNew: () => void;
  onRetry: () => void;
  className?: string;
}) {
  return (
    <div className={cn("flex h-full min-h-0 flex-col", className)}>
      <div className="shrink-0 space-y-3 border-b border-black/10 p-4">
        <div className="flex items-center gap-2">
          <MessageSquareTextIcon className="size-4 text-muted-foreground" aria-hidden="true" />
          <p className="eyebrow">Conversations</p>
        </div>
        <Button type="button" className="w-full" onClick={onNew} disabled={disabled}>
          <PlusIcon className="size-4" aria-hidden="true" />
          New chat
        </Button>
      </div>

      <div className="scrollbar-soft min-h-0 flex-1 overflow-y-auto p-2.5">
        {loading ? (
          <div className="space-y-2" aria-label="Loading conversations">
            {[0, 1, 2, 3].map((item) => (
              <div key={item} className="rounded-xl border border-black/10 p-3">
                <Skeleton className="h-3.5 w-4/5 bg-cream-deep/80" />
                <Skeleton className="mt-2 h-2.5 w-1/3 bg-cream/80" />
              </div>
            ))}
          </div>
        ) : error ? (
          <div
            role="alert"
            className="rounded-xl border border-terracotta/30 bg-terracotta-soft/60 p-3 text-xs text-terracotta"
          >
            <p className="flex items-start gap-1.5 leading-relaxed">
              <TriangleAlertIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
              <span>{errorMessage(error)}</span>
            </p>
            <Button type="button" variant="outline" size="xs" className="mt-2.5" onClick={onRetry}>
              <RefreshCwIcon className="size-3" aria-hidden="true" />
              Reload
            </Button>
          </div>
        ) : conversations.length === 0 ? (
          <div className="px-3 py-8 text-center">
            <div className="mx-auto mb-2.5 flex size-9 items-center justify-center rounded-xl border border-dashed border-black/25 bg-ivory">
              <MessageSquareTextIcon className="size-4 text-muted-foreground" aria-hidden="true" />
            </div>
            <p className="text-sm font-medium text-foreground">No conversations yet</p>
            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
              Your chats with the assistant will be saved here.
            </p>
          </div>
        ) : (
          <ul className="space-y-1.5">
            {conversations.map((conversation) => {
              const active = conversation.id === activeId;
              const title = conversation.title?.trim() || "Untitled conversation";
              const isDeleting = deletingId === conversation.id;
              return (
                <li key={conversation.id} className="group relative">
                  <button
                    type="button"
                    onClick={() => onSelect(conversation.id)}
                    disabled={disabled}
                    aria-current={active ? "true" : undefined}
                    className={cn(
                      "w-full rounded-xl border px-3 py-2.5 pr-9 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-60",
                      active
                        ? "border-black bg-cream shadow-[2px_2px_0_0_rgba(64,62,61,0.18)]"
                        : "border-transparent hover:bg-cream/60",
                    )}
                  >
                    <span className="line-clamp-2 text-sm leading-snug font-medium text-foreground">
                      {title}
                    </span>
                    <span className="mt-1 block text-[0.68rem] font-medium text-muted-foreground">
                      {formatDate(conversation.created_at)}
                    </span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onDelete(conversation.id)}
                    disabled={disabled || isDeleting}
                    aria-label={`Delete conversation: ${title}`}
                    title="Delete conversation"
                    className="absolute top-1/2 right-1.5 flex size-7 -translate-y-1/2 items-center justify-center rounded-lg text-muted-foreground opacity-70 transition-all hover:bg-terracotta-soft hover:text-terracotta focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-40 sm:opacity-0 sm:group-hover:opacity-100 sm:group-focus-within:opacity-100"
                  >
                    {isDeleting ? (
                      <Loader2Icon className="size-3.5 animate-spin" aria-hidden="true" />
                    ) : (
                      <Trash2Icon className="size-3.5" aria-hidden="true" />
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}
