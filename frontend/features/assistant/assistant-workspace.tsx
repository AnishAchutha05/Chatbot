"use client";

import * as React from "react";
import { useSearchParams } from "next/navigation";
import {
  ArrowRightIcon,
  BookOpenIcon,
  CalendarCheckIcon,
  ClipboardListIcon,
  GraduationCapIcon,
  HistoryIcon,
  PlusIcon,
  SparklesIcon,
  type LucideIcon,
} from "lucide-react";
import { toast } from "sonner";

import { PixelCloudHero } from "@/components/brand/pixel-logo";
import { ChatComposer } from "@/components/assistant/chat-composer";
import { ChatMessage, type UiMessage } from "@/components/assistant/chat-message";
import { ConversationPanel } from "@/components/assistant/conversation-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { readSseStream } from "@/lib/api/sse";
import { errorMessage } from "@/lib/format";
import {
  deleteConversation,
  getConversation,
  getConversations,
  postChatMessage,
} from "@/services/api/chat";
import { tryRefreshSession } from "@/services/api/http";
import type { ConversationSummary } from "@/types/api";

const SUGGESTIONS: { title: string; prompt: string; icon: LucideIcon; accent: string }[] = [
  {
    title: "Attendance check",
    prompt: "How is my attendance across all subjects?",
    icon: CalendarCheckIcon,
    accent: "bg-sage-soft",
  },
  {
    title: "Upcoming deadlines",
    prompt: "Which assignments are due soon and what are their deadlines?",
    icon: ClipboardListIcon,
    accent: "bg-accent/60",
  },
  {
    title: "Syllabus topics",
    prompt: "What topics are covered in my syllabus?",
    icon: BookOpenIcon,
    accent: "bg-blue-grey-soft",
  },
  {
    title: "Academic snapshot",
    prompt: "Give me an overview of my academic profile and enrolled subjects.",
    icon: GraduationCapIcon,
    accent: "bg-cream-deep",
  },
];

function parsePayload(data: string): Record<string, unknown> {
  try {
    const parsed: unknown = JSON.parse(data);
    return parsed && typeof parsed === "object" ? (parsed as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

function ConversationSkeleton() {
  return (
    <div className="mx-auto max-w-3xl space-y-6 py-2" aria-label="Loading conversation">
      <div className="flex justify-end">
        <Skeleton className="h-16 w-2/3 rounded-2xl bg-cream-deep/70" />
      </div>
      <div className="flex gap-3">
        <Skeleton className="size-8 shrink-0 rounded-xl bg-cream-deep/70" />
        <div className="flex-1 space-y-2.5">
          <Skeleton className="h-3 w-20 bg-cream/80" />
          <Skeleton className="h-24 w-full rounded-2xl bg-cream/70" />
        </div>
      </div>
    </div>
  );
}

export function AssistantWorkspace() {
  const searchParams = useSearchParams();
  const initialQuery = (searchParams.get("q") ?? "").trim().slice(0, 4000);

  const [conversations, setConversations] = React.useState<ConversationSummary[]>([]);
  const [historyLoading, setHistoryLoading] = React.useState(true);
  const [historyError, setHistoryError] = React.useState<unknown>(null);
  const [historyOpen, setHistoryOpen] = React.useState(false);
  const [deletingId, setDeletingId] = React.useState<number | null>(null);

  const [activeConversationId, setActiveConversationId] = React.useState<number | null>(null);
  const [messages, setMessages] = React.useState<UiMessage[]>([]);
  const [loadingConversation, setLoadingConversation] = React.useState(false);
  const [conversationError, setConversationError] = React.useState<unknown>(null);

  const [input, setInput] = React.useState(initialQuery);
  const [isStreaming, setIsStreaming] = React.useState(false);

  const scrollRef = React.useRef<HTMLDivElement>(null);
  const nearBottomRef = React.useRef(true);
  const abortRef = React.useRef<AbortController | null>(null);
  const loadRequestRef = React.useRef(0);
  const messageCounterRef = React.useRef(0);

  const refreshConversations = React.useCallback(async (showLoading = false) => {
    if (showLoading) setHistoryLoading(true);
    try {
      const data = await getConversations();
      setConversations(data);
      setHistoryError(null);
    } catch (error) {
      setHistoryError(error);
    } finally {
      if (showLoading) setHistoryLoading(false);
    }
  }, []);

  React.useEffect(() => {
    let active = true;
    getConversations()
      .then((data) => {
        if (!active) return;
        setConversations(data);
        setHistoryError(null);
      })
      .catch((error: unknown) => {
        if (active) setHistoryError(error);
      })
      .finally(() => {
        if (active) setHistoryLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  React.useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  const refreshConversationsRef = React.useRef(refreshConversations);
  React.useEffect(() => {
    refreshConversationsRef.current = refreshConversations;
  }, [refreshConversations]);

  React.useEffect(() => {
    if (!nearBottomRef.current) return;
    const container = scrollRef.current;
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }, [messages, loadingConversation, conversationError]);

  const nextMessageId = (prefix: string) => {
    messageCounterRef.current += 1;
    return `${prefix}-${messageCounterRef.current}`;
  };

  async function runCompletion({
    prompt,
    assistantId,
  }: {
    prompt: string;
    assistantId: string;
  }) {
    setIsStreaming(true);
    setConversationError(null);
    nearBottomRef.current = true;

    const controller = new AbortController();
    abortRef.current = controller;

    let conversationId = activeConversationId;
    let accumulated = "";
    let sawDone = false;

    try {
      const requestPayload = {
        message: prompt,
        conversation_id: conversationId,
      };

      let response = await postChatMessage(requestPayload, controller.signal);

      if (response.status === 401) {
        const refreshed = await tryRefreshSession();
        if (!refreshed) {
          if (typeof window !== "undefined") {
            window.dispatchEvent(new Event("saa:unauthorized"));
          }
          throw new ApiError("Your session has expired. Please sign in again.", 401);
        }
        response = await postChatMessage(requestPayload, controller.signal);
      }

      if (!response.ok) {
        let detail = `The assistant request failed (${response.status}).`;
        try {
          const payload = (await response.json()) as unknown;
          if (
            payload &&
            typeof payload === "object" &&
            "detail" in payload &&
            typeof (payload as Record<string, unknown>).detail === "string"
          ) {
            detail = (payload as Record<string, unknown>).detail as string;
          }
        } catch {
          // Keep the generic fallback message.
        }
        throw new ApiError(detail, response.status);
      }

      if (!response.body) {
        throw new Error("The assistant returned an empty stream. Please try again.");
      }

      for await (const event of readSseStream(response)) {
        const payload = parsePayload(event.data);

        if (event.event === "meta") {
          if (typeof payload.conversation_id === "number") {
            conversationId = payload.conversation_id;
            setActiveConversationId(conversationId);
          }
        } else if (event.event === "token") {
          if (typeof payload.text === "string" && payload.text.length > 0) {
            accumulated += payload.text;
            setMessages((previous) =>
              previous.map((message) =>
                message.id === assistantId
                  ? { ...message, content: accumulated, pending: true }
                  : message,
              ),
            );
          }
        } else if (event.event === "done") {
          sawDone = true;
          if (typeof payload.conversation_id === "number") {
            conversationId = payload.conversation_id;
            setActiveConversationId(conversationId);
          }
        } else if (event.event === "error") {
          const detail =
            typeof payload.detail === "string" && payload.detail.trim()
              ? payload.detail
              : "The assistant couldn’t complete that request.";
          throw new ApiError(detail, 502);
        }
      }

      if (!accumulated.trim()) {
        throw new Error(
          sawDone
            ? "The assistant finished without returning a response. Please try again."
            : "The connection closed before the assistant responded. Please try again.",
        );
      }

      setMessages((previous) =>
        previous.map((message) =>
          message.id === assistantId
            ? { ...message, content: accumulated, pending: false, error: null }
            : message,
        ),
      );
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        setMessages((previous) =>
          previous.flatMap((message) => {
            if (message.id !== assistantId) return [message];
            const content = message.content || accumulated;
            if (!content.trim()) return [];
            return [{ ...message, content, pending: false, stopped: true }];
          }),
        );
      } else {
        const message = errorMessage(error);
        setMessages((previous) =>
          previous.map((item) =>
            item.id === assistantId
              ? {
                  ...item,
                  content: accumulated || item.content,
                  pending: false,
                  error: message,
                }
              : item,
          ),
        );
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
      }
      setIsStreaming(false);
      void refreshConversationsRef.current();
    }
  }

  function sendNewMessage(raw: string) {
    const prompt = raw.trim();
    if (!prompt || isStreaming) return;

    const userMessageId = nextMessageId("user");
    const assistantMessageId = nextMessageId("assistant");

    setConversationError(null);
    nearBottomRef.current = true;
    setMessages((previous) => [
      ...previous,
      { id: userMessageId, role: "user", content: prompt },
      {
        id: assistantMessageId,
        role: "assistant",
        content: "",
        pending: true,
        retryPrompt: prompt,
      },
    ]);
    setInput("");
    void runCompletion({ prompt, assistantId: assistantMessageId });
  }

  function retryMessage(message: UiMessage) {
    if (isStreaming || !message.retryPrompt) return;
    nearBottomRef.current = true;
    setMessages((previous) =>
      previous.map((item) =>
        item.id === message.id
          ? { ...item, content: "", pending: true, error: null, stopped: false }
          : item,
      ),
    );
    void runCompletion({ prompt: message.retryPrompt, assistantId: message.id });
  }

  function stopGeneration() {
    abortRef.current?.abort();
  }

  async function loadConversation(conversationId: number) {
    const requestId = ++loadRequestRef.current;
    setActiveConversationId(conversationId);
    setLoadingConversation(true);
    setConversationError(null);
    nearBottomRef.current = true;
    try {
      const detail = await getConversation(conversationId);
      if (loadRequestRef.current !== requestId) return;
      setMessages(
        detail.messages.map((message) => ({
          id: `history-${message.id}`,
          role: message.role === "user" ? "user" : "assistant",
          content: message.content,
        })),
      );
    } catch (error) {
      if (loadRequestRef.current !== requestId) return;
      setMessages([]);
      setConversationError(error);
    } finally {
      if (loadRequestRef.current === requestId) {
        setLoadingConversation(false);
      }
    }
  }

  function handleSelectConversation(conversationId: number) {
    if (isStreaming) return;
    setHistoryOpen(false);
    void loadConversation(conversationId);
  }

  function handleNewChat() {
    if (isStreaming) return;
    loadRequestRef.current += 1;
    setActiveConversationId(null);
    setMessages([]);
    setConversationError(null);
    setLoadingConversation(false);
    setHistoryOpen(false);
    setInput("");
    window.requestAnimationFrame(() => {
      document.getElementById("assistant-composer")?.focus();
    });
  }

  async function handleDeleteConversation(conversationId: number) {
    if (isStreaming || deletingId !== null) return;
    setDeletingId(conversationId);
    try {
      await deleteConversation(conversationId);
      setConversations((previous) => previous.filter((item) => item.id !== conversationId));
      if (activeConversationId === conversationId) {
        loadRequestRef.current += 1;
        setActiveConversationId(null);
        setMessages([]);
        setConversationError(null);
        setLoadingConversation(false);
      }
      toast.success("Conversation deleted.");
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setDeletingId(null);
    }
  }

  const activeConversation = conversations.find((item) => item.id === activeConversationId);
  const activeTitle =
    activeConversation?.title?.trim() ||
    (messages.length > 0 ? "Conversation" : "New conversation");

  const panelProps = {
    conversations,
    loading: historyLoading,
    error: historyError,
    activeId: activeConversationId,
    deletingId,
    disabled: isStreaming,
    onSelect: handleSelectConversation,
    onDelete: (id: number) => void handleDeleteConversation(id),
    onNew: handleNewChat,
    onRetry: () => void refreshConversations(true),
  };

  return (
    <div className="flex h-full min-h-[30rem] min-w-0 gap-3">
      {/* Desktop conversation history */}
      <aside className="hidden w-64 shrink-0 overflow-hidden rounded-2xl border-[1.5px] border-black bg-white/90 shadow-[3px_3px_0_0_rgba(64,62,61,0.1)] lg:flex">
        <ConversationPanel {...panelProps} />
      </aside>

      {/* Mobile conversation history drawer */}
      <Sheet open={historyOpen} onOpenChange={setHistoryOpen}>
        <SheetContent
          side="left"
          className="w-[19.5rem] border-r-[1.5px] border-black bg-white p-0 sm:max-w-[19.5rem]"
        >
          <SheetHeader className="sr-only">
            <SheetTitle>Conversation history</SheetTitle>
            <SheetDescription>Open or manage your previous chats with the assistant.</SheetDescription>
          </SheetHeader>
          <ConversationPanel {...panelProps} className="h-full" />
        </SheetContent>
      </Sheet>

      {/* Chat workspace */}
      <section
        aria-label="Chat with the AI Assistant"
        className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden rounded-2xl border-[1.5px] border-black bg-white shadow-[3px_3px_0_0_rgba(64,62,61,0.1)]"
      >
        <div className="flex shrink-0 items-center justify-between gap-3 border-b border-black/10 px-3 py-2.5 sm:px-4">
          <div className="flex min-w-0 items-center gap-2.5">
            <Button
              type="button"
              variant="outline"
              size="icon"
              className="shrink-0 lg:hidden"
              onClick={() => setHistoryOpen(true)}
              aria-label="Open conversation history"
            >
              <HistoryIcon className="size-4" aria-hidden="true" />
            </Button>
            <span className="hidden size-9 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-accent shadow-[2px_2px_0_0_rgba(64,62,61,0.22)] sm:flex">
              <SparklesIcon className="size-4" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-foreground">{activeTitle}</p>
              <p className="truncate text-[0.7rem] text-muted-foreground">
                {isStreaming
                  ? "Streaming response…"
                  : loadingConversation
                    ? "Loading conversation…"
                    : "Grounded in your academic records"}
              </p>
            </div>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="shrink-0 lg:hidden"
            onClick={handleNewChat}
            disabled={isStreaming}
          >
            <PlusIcon className="size-3.5" aria-hidden="true" />
            New
          </Button>
        </div>

        <div
          ref={scrollRef}
          onScroll={(event) => {
            const el = event.currentTarget;
            nearBottomRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 90;
          }}
          className="scrollbar-soft min-h-0 flex-1 overflow-y-auto px-4 py-5 sm:px-6"
        >
          {loadingConversation ? (
            <ConversationSkeleton />
          ) : conversationError ? (
            <div className="mx-auto max-w-2xl py-4">
              <ErrorPanel
                title="Couldn’t open that conversation"
                error={conversationError}
                onRetry={
                  activeConversationId !== null
                    ? () => void loadConversation(activeConversationId)
                    : undefined
                }
              />
            </div>
          ) : messages.length === 0 ? (
            <div className="mx-auto flex w-full max-w-2xl flex-col items-center py-2 text-center sm:py-5">
              <PixelCloudHero className="mb-4 w-40 sm:w-48" />
              <p className="eyebrow flex items-center gap-1.5">
                <SparklesIcon className="size-3.5" aria-hidden="true" />
                AI Assistant
              </p>
              <h2 className="mt-2 font-display text-3xl leading-tight text-foreground sm:text-4xl">
                How can I help with your{" "}
                <span className="highlight-word">semester?</span>
              </h2>
              <p className="mt-3 max-w-lg text-sm leading-relaxed text-muted-foreground">
                Ask about attendance, deadlines, your academic profile or syllabus topics. I read
                your live student records and explain what I find.
              </p>

              <div className="mt-6 grid w-full gap-2.5 sm:grid-cols-2">
                {SUGGESTIONS.map((suggestion) => (
                  <button
                    key={suggestion.title}
                    type="button"
                    onClick={() => sendNewMessage(suggestion.prompt)}
                    disabled={isStreaming}
                    className="group flex items-start gap-3 rounded-2xl border-[1.5px] border-black bg-white p-3.5 text-left shadow-[2px_2px_0_0_rgba(64,62,61,0.12)] transition-all hover:-translate-y-0.5 hover:bg-ivory hover:shadow-[3px_3px_0_0_rgba(64,62,61,0.2)] focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/60 disabled:pointer-events-none disabled:opacity-50"
                  >
                    <span
                      className={`flex size-9 shrink-0 items-center justify-center rounded-xl border border-black ${suggestion.accent}`}
                    >
                      <suggestion.icon className="size-4" aria-hidden="true" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-foreground">
                          {suggestion.title}
                        </span>
                        <ArrowRightIcon
                          className="size-3.5 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-foreground"
                          aria-hidden="true"
                        />
                      </span>
                      <span className="mt-1 block text-xs leading-relaxed text-muted-foreground">
                        “{suggestion.prompt}”
                      </span>
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto flex max-w-3xl flex-col gap-5">
              {messages.map((message) => (
                <ChatMessage
                  key={message.id}
                  message={message}
                  onRetry={retryMessage}
                  isStreaming={isStreaming}
                />
              ))}
            </div>
          )}
        </div>

        <div className="shrink-0 border-t border-black/10 bg-ivory/55 px-3 py-3 sm:px-5 sm:py-4">
          <div className="mx-auto max-w-3xl">
            <ChatComposer
              value={input}
              onChange={setInput}
              onSubmit={() => sendNewMessage(input)}
              onStop={stopGeneration}
              isStreaming={isStreaming}
              autoFocus={Boolean(initialQuery)}
            />
          </div>
        </div>
      </section>
    </div>
  );
}
