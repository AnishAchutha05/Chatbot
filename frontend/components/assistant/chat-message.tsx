"use client";

import * as React from "react";
import { CheckIcon, CopyIcon, RotateCcwIcon, SparklesIcon, TriangleAlertIcon } from "lucide-react";

import { MarkdownContent } from "@/components/assistant/markdown-content";
import { Button } from "@/components/ui/button";

export type UiMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  pending?: boolean;
  error?: string | null;
  stopped?: boolean;
  retryPrompt?: string;
};

function AssistantAvatar() {
  return (
    <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-accent shadow-[2px_2px_0_0_rgba(64,62,61,0.55)]">
      <SparklesIcon className="size-4 text-foreground" aria-hidden="true" />
    </span>
  );
}

export function ChatMessage({
  message,
  onRetry,
  isStreaming,
}: {
  message: UiMessage;
  onRetry: (message: UiMessage) => void;
  isStreaming: boolean;
}) {
  const [copied, setCopied] = React.useState(false);

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[88%] sm:max-w-[78%]">
          <p className="mb-1 text-right text-[0.68rem] font-semibold tracking-[0.14em] text-muted-foreground uppercase">
            You
          </p>
          <div className="rounded-2xl rounded-br-md border-[1.5px] border-black bg-charcoal px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap text-white shadow-[2px_2px_0_0_rgba(64,62,61,0.3)]">
            {message.content}
          </div>
        </div>
      </div>
    );
  }

  const handleCopy = async () => {
    if (!message.content) return;
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      // Clipboard may be unavailable; silently ignore.
    }
  };

  const showEmptyPending = message.pending && !message.content;

  return (
    <div className="flex gap-3">
      <AssistantAvatar />
      <div className="min-w-0 flex-1">
        <div className="mb-1 flex items-center gap-2">
          <p className="text-[0.68rem] font-semibold tracking-[0.14em] text-muted-foreground uppercase">
            Assistant
          </p>
          {message.pending && (
            <span className="inline-flex items-center gap-1.5 text-[0.68rem] font-medium text-muted-foreground">
              <span className="size-1.5 animate-pulse rounded-full bg-accent" aria-hidden="true" />
              {message.content ? "Writing" : "Thinking"}
            </span>
          )}
          {message.stopped && !message.pending && (
            <span className="text-[0.68rem] font-medium text-muted-foreground">Stopped</span>
          )}
          {!message.pending && message.content && !message.error && (
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="ml-auto flex items-center gap-1 rounded-lg px-1.5 py-0.5 text-[0.68rem] font-medium text-muted-foreground transition-colors hover:bg-cream hover:text-foreground"
              aria-label={copied ? "Response copied" : "Copy response"}
            >
              {copied ? (
                <CheckIcon className="size-3.5" aria-hidden="true" />
              ) : (
                <CopyIcon className="size-3.5" aria-hidden="true" />
              )}
              {copied ? "Copied" : "Copy"}
            </button>
          )}
        </div>

        <div className="max-w-[92%] rounded-2xl rounded-tl-md border border-black/15 bg-ivory/70 px-4 py-3">
          {showEmptyPending ? (
            <div className="flex items-center gap-1.5 py-1" aria-label="Assistant is thinking">
              {[0, 1, 2].map((dot) => (
                <span
                  key={dot}
                  className="size-2 animate-bounce rounded-full bg-foreground/45"
                  style={{ animationDelay: `${dot * 120}ms` }}
                />
              ))}
            </div>
          ) : (
            <>
              {message.content && (
                <div className={message.pending ? "stream-caret" : undefined}>
                  <MarkdownContent content={message.content} />
                </div>
              )}
              {message.error && (
                <div
                  role="alert"
                  className={
                    message.content
                      ? "mt-3 rounded-xl border-[1.5px] border-terracotta/35 bg-terracotta-soft/80 p-3"
                      : "rounded-xl border-[1.5px] border-terracotta/35 bg-terracotta-soft/80 p-3"
                  }
                >
                  <p className="flex items-start gap-2 text-sm text-terracotta">
                    <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                    <span>{message.error}</span>
                  </p>
                  {message.retryPrompt && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="mt-2.5"
                      disabled={isStreaming}
                      onClick={() => onRetry(message)}
                    >
                      <RotateCcwIcon className="size-3.5" aria-hidden="true" />
                      Retry
                    </Button>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
