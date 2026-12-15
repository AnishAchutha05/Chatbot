"use client";

import { ArrowUp, Globe, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { cn } from "@/lib/utils";

interface ChatInputProps {
  onSend: (content: string, options: { web_search: boolean }) => void;
  onStop: () => void;
  isGenerating: boolean;
  disabled?: boolean;
  variant?: "default" | "center";
}

export function ChatInput({
  onSend,
  onStop,
  isGenerating,
  disabled = false,
  variant = "default",
}: ChatInputProps) {
  const [value, setValue] = useState("");
  const [webSearchEnabled, setWebSearchEnabled] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  const resize = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "0px";
    const next = Math.min(el.scrollHeight, 180);
    el.style.height = `${next}px`;
  };

  useEffect(() => {
    resize();
  }, [value]);

  const canSend = value.trim().length > 0 && !disabled && !isGenerating;

  const handleSend = () => {
    const trimmed = value.trim();
    if (!trimmed || disabled || isGenerating) return;
    onSend(trimmed, { web_search: webSearchEnabled });
    setValue("");
    requestAnimationFrame(() => {
      const el = textareaRef.current;
      if (el) {
        el.style.height = "0px";
        el.focus();
      }
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="bg-[#282A2C] px-4 py-3">
      <textarea
        ref={textareaRef}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="What do you want to build today?"
        rows={1}
        disabled={disabled}
        className={cn(
          "max-h-[180px] w-full resize-none bg-transparent px-1 py-2 leading-6 text-white placeholder:text-white/35 focus:outline-none disabled:cursor-not-allowed disabled:opacity-60",
          variant === "center" ? "min-h-[48px] text-[15px]" : "min-h-[44px] text-[15px]"
        )}
        aria-label="Message input"
      />

      <div className="mt-2 flex items-center justify-end gap-2">
        <button
          type="button"
          onClick={() => setWebSearchEnabled((v) => !v)}
          className={cn(
            "inline-flex h-10 items-center gap-2 rounded-full border px-3 text-xs font-medium transition",
            webSearchEnabled
              ? "border-[#FF0090]/35 bg-[#FF0090]/10 text-[#ff8fca]"
              : "border-[#3C4043] bg-[#333537]/40 text-white/60 hover:bg-[#333537] hover:text-white/85"
          )}
          aria-pressed={webSearchEnabled}
          aria-label="Toggle web search"
          title="Web search"
        >
          <Globe size={14} />
          <span>Web search</span>
        </button>

        {isGenerating ? (
          <button
            type="button"
            onClick={onStop}
            className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#FF0090]/35 bg-[#FF0090]/10 text-[#FF0090] transition hover:bg-[#FF0090]/20"
            aria-label="Stop generating"
            title="Stop generating"
          >
            <Square size={15} fill="currentColor" />
          </button>
        ) : (
          <button
            type="button"
            onClick={handleSend}
            disabled={!canSend}
            className={cn(
              "inline-flex h-10 w-10 items-center justify-center rounded-full transition",
              canSend
                ? "bg-[#FF0090] text-white hover:bg-[#ff1fa0] shadow-glow-sm"
                : "bg-[#333537] text-white/35 cursor-not-allowed"
            )}
            aria-label="Send message"
            title="Send message"
          >
            <ArrowUp size={18} strokeWidth={2.2} />
          </button>
        )}
      </div>
    </div>
  );
}
