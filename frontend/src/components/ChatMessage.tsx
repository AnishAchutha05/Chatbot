"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import { Copy, Check, ExternalLink, User } from "lucide-react";
import { useState } from "react";
import type { Message } from "@/lib/types";
import { cn, formatTime } from "@/lib/utils";

interface ChatMessageProps {
  message: Message;
}

function CodeBlock({
  language,
  children,
}: {
  language: string | null;
  children: string;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(children);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      // no-op
    }
  };

  return (
    <div className="group/code my-3 overflow-hidden rounded-xl border border-[#3C4043] bg-[#1E1F20]">
      <div className="flex items-center justify-between gap-3 border-b border-[#3C4043] bg-[#1E1F20] px-3 py-2">
        <span className="text-[11px] font-medium uppercase tracking-wider text-white/45">
          {language || "code"}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-[11px] text-white/55 transition hover:bg-[#333537] hover:text-white"
          aria-label="Copy code"
        >
          {copied ? <Check size={13} className="text-[#4ADE80]" /> : <Copy size={13} />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <SyntaxHighlighter
        language={language || "text"}
        style={vscDarkPlus}
        customStyle={{
          margin: 0,
          padding: "1rem 1.1rem",
          background: "transparent",
          fontSize: "0.84rem",
          lineHeight: "1.7",
        }}
        codeTagProps={{
          style: {
            fontFamily:
              "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace",
          },
        }}
        wrapLongLines={false}
      >
        {children}
      </SyntaxHighlighter>
    </div>
  );
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={cn(
        "flex w-full gap-4",
        isUser ? "justify-end" : "justify-start"
      )}
    >
      {!isUser && (
        <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#FF0090]/15 ring-1 ring-[#FF0090]/30">
          <span className="text-xs font-bold text-[#FF0090]">E</span>
        </div>
      )}

      <div className={cn("min-w-0", isUser ? "max-w-[85%] md:max-w-[75%]" : "flex-1 max-w-full")}>
        <div className={cn("mb-1 flex items-center gap-2", isUser ? "justify-end" : "justify-start")}>
          <span className="text-[11px] font-medium tracking-wide text-white/40">
            {isUser ? "You" : "ExamAssist"}
          </span>
          <span className="text-[11px] text-white/25">{formatTime(message.createdAt)}</span>
        </div>

        <div
          className={cn(
            isUser
              ? "rounded-2xl rounded-tr-md bg-[#FF0090]/[0.14] border border-[#FF0090]/20 px-4 py-3.5 text-white/95"
              : "rounded-2xl rounded-tl-md px-1 py-1 text-white/90"
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap text-[0.95rem] leading-7">{message.content}</p>
          ) : (
            <div className="markdown-body">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  pre({ children }) {
                    return <>{children}</>;
                  },
                  code({ className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || "");
                    const codeText = String(children).replace(/\n$/, "");
                    const isBlock = !!match || String(children).includes("\n");
                    if (isBlock) {
                      return <CodeBlock language={match?.[1] ?? null}>{codeText}</CodeBlock>;
                    }
                    return (
                      <code className={className} {...props}>
                        {children}
                      </code>
                    );
                  },
                  a({ href, children }) {
                    return (
                      <a href={href} target="_blank" rel="noreferrer noopener">
                        {children}
                      </a>
                    );
                  },
                }}
              >
                {message.content || " "}
              </ReactMarkdown>
              {message.isStreaming && (
                <span className="ml-0.5 inline-block h-4 w-1.5 translate-y-[2px] rounded-sm bg-[#FF0090] align-baseline animate-pulse" />
              )}
            </div>
          )}
        </div>

        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="mt-3 space-y-2">
            <p className="text-[11px] uppercase tracking-wider text-white/35">Sources</p>
            <div className="flex flex-wrap gap-2">
              {message.sources.map((source, idx) => {
                const isFaq = source.source_type === "faq" || (!source.url && !!source.category);
                const label = isFaq
                  ? `${source.category ? `[${source.category}] ` : ""}${source.question || source.title}`
                  : source.title;
                const content = (
                  <>
                    <ExternalLink size={12} className="text-[#FF0090]" />
                    <span className="max-w-[260px] truncate">{label}</span>
                  </>
                );
                const className = "inline-flex items-center gap-1.5 rounded-full border border-[#3C4043] bg-[#1E1F20] px-3 py-1.5 text-xs text-white/70 transition hover:border-[#FF0090]/30 hover:text-white";
                return source.url ? (
                  <a key={`${source.url}-${idx}`} href={source.url} target="_blank" rel="noreferrer noopener" className={className} title={source.source || source.snippet || source.title}>
                    {content}
                  </a>
                ) : (
                  <span key={`${source.title}-${idx}`} className={className} title={source.source || source.snippet || source.title}>
                    {content}
                  </span>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {isUser && (
        <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white/10 ring-1 ring-white/10">
          <User size={16} className="text-white/75" />
        </div>
      )}
    </div>
  );
}
