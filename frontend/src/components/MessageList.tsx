"use client";

import { useEffect, useRef, useState } from "react";
import type { Message } from "@/lib/types";
import { ChatMessage } from "./ChatMessage";
import { StreamingIndicator } from "./StreamingIndicator";

interface MessageListProps {
  messages: Message[];
  isGenerating: boolean;
}

export function MessageList({ messages, isGenerating }: MessageListProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const [stickToBottom, setStickToBottom] = useState(true);

  const handleScroll = () => {
    const el = containerRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    setStickToBottom(distanceFromBottom < 120);
  };

  useEffect(() => {
    if (!stickToBottom) return;
    bottomRef.current?.scrollIntoView({ behavior: isGenerating ? "auto" : "smooth", block: "end" });
  }, [messages, isGenerating, stickToBottom]);

  // When a new user message is added (message count changes), force stick.
  const prevCountRef = useRef(messages.length);
  useEffect(() => {
    if (messages.length > prevCountRef.current) {
      const last = messages[messages.length - 1];
      if (last?.role === "user") {
        setStickToBottom(true);
        requestAnimationFrame(() => {
          bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
        });
      }
    }
    prevCountRef.current = messages.length;
  }, [messages]);

  const showIndicator =
    isGenerating &&
    (messages.length === 0 ||
      (messages[messages.length - 1]?.role === "assistant" &&
        messages[messages.length - 1]?.content.length === 0));

  return (
    <div
      ref={containerRef}
      onScroll={handleScroll}
      className="flex-1 overflow-y-auto px-4 py-6 md:px-6"
    >
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-6">
        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}

        {showIndicator && (
          <div className="flex items-start gap-4 pl-1">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#FF0090]/15 ring-1 ring-[#FF0090]/30">
              <span className="text-xs font-bold text-[#FF0090]">E</span>
            </div>
            <div className="rounded-2xl border border-[#3C4043] bg-[#1E1F20] px-4 py-3">
              <StreamingIndicator />
            </div>
          </div>
        )}

        <div ref={bottomRef} className="h-px w-full" />
      </div>
    </div>
  );
}
