"use client";

import * as React from "react";
import { ArrowUpIcon, Loader2Icon, SquareIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";

export function ChatComposer({
  value,
  onChange,
  onSubmit,
  onStop,
  isStreaming,
  autoFocus = false,
}: {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  onStop: () => void;
  isStreaming: boolean;
  autoFocus?: boolean;
}) {
  const textareaRef = React.useRef<HTMLTextAreaElement>(null);

  React.useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 176)}px`;
  }, [value]);

  function handleKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      if (!isStreaming && value.trim()) {
        onSubmit();
      }
    }
  }

  const canSend = value.trim().length > 0 && !isStreaming;

  return (
    <div className="space-y-2">
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (canSend) onSubmit();
        }}
        className="rounded-2xl border-[1.5px] border-black bg-white p-2 shadow-[2px_2px_0_0_rgba(64,62,61,0.22)] transition-shadow focus-within:ring-3 focus-within:ring-ring/50"
      >
        <div className="flex items-end gap-2">
          <label htmlFor="assistant-composer" className="sr-only">
            Message the AI Assistant
          </label>
          <Textarea
            ref={textareaRef}
            id="assistant-composer"
            rows={1}
            value={value}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about attendance, assignments, syllabus…"
            autoFocus={autoFocus}
            maxLength={4000}
            disabled={isStreaming}
            className={cn(
              "max-h-44 min-h-11 flex-1 resize-none border-0 bg-transparent px-2.5 py-2.5 text-sm shadow-none focus-visible:ring-0 disabled:bg-transparent disabled:opacity-70",
            )}
          />
          {isStreaming ? (
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={onStop}
              aria-label="Stop generating response"
              className="mb-0.5 shrink-0"
            >
              <SquareIcon className="size-3.5 fill-current" aria-hidden="true" />
            </Button>
          ) : (
            <Button
              type="submit"
              size="icon"
              disabled={!canSend}
              aria-label="Send message"
              className="mb-0.5 shrink-0"
            >
              {isStreaming ? (
                <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />
              ) : (
                <ArrowUpIcon className="size-4" aria-hidden="true" />
              )}
            </Button>
          )}
        </div>
      </form>
      <p className="flex items-center justify-between gap-2 px-1 text-[0.7rem] text-muted-foreground">
        <span>Enter to send · Shift + Enter for a new line</span>
        <span className="hidden sm:inline">Answers use your academic records only</span>
      </p>
    </div>
  );
}
