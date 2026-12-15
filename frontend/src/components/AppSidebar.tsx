"use client";

import {
  MessageSquarePlus,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  Trash2,
  X,
} from "lucide-react";
import type { Conversation } from "@/lib/types";
import { cn, formatDateLabel, truncate } from "@/lib/utils";

interface AppSidebarProps {
  conversations: Conversation[];
  activeConversationId: string | null;
  sidebarOpen: boolean;
  mobileOpen: boolean;
  onToggleSidebar: () => void;
  onCloseMobile: () => void;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  onOpenSettings: () => void;
}

export function AppSidebar({
  conversations,
  activeConversationId,
  sidebarOpen,
  mobileOpen,
  onToggleSidebar,
  onCloseMobile,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  onOpenSettings,
}: AppSidebarProps) {
  const sorted = [...conversations].sort(
    (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
  );

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[#1E1F20]">
      {/* Top */}
      <div className="flex items-center justify-between gap-3 border-b border-[#3C4043] px-4 py-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#FF0090]/15 ring-1 ring-[#FF0090]/40">
            <span className="text-sm font-bold text-[#FF0090]">A</span>
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold tracking-wide text-white">
              ExamAssist
            </p>
            <p className="truncate text-[11px] text-white/55">Academic assistant</p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={onToggleSidebar}
            className="hidden rounded-lg p-2 text-white/60 transition hover:bg-[#333537] hover:text-white md:inline-flex"
            aria-label={sidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
            title={sidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
          >
            {sidebarOpen ? <PanelLeftClose size={18} /> : <PanelLeftOpen size={18} />}
          </button>
          <button
            type="button"
            onClick={onCloseMobile}
            className="inline-flex rounded-lg p-2 text-white/60 transition hover:bg-[#333537] hover:text-white md:hidden"
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>
      </div>

      {/* New chat */}
      <div className="p-3">
        <button
          type="button"
          onClick={onNewChat}
          className="group flex w-full items-center gap-3 rounded-xl border border-[#3C4043] bg-[#333537] px-3.5 py-3 text-left text-sm font-medium text-white transition hover:bg-[#3a3c3e] hover:border-[#FF0090]/30"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#FF0090] text-white shadow-glow-sm">
            <MessageSquarePlus size={16} />
          </span>
          <span>New chat</span>
        </button>
      </div>

      {/* Conversations */}
      <div className="px-4 pb-2 pt-2">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-white/40">
          Conversations
        </p>
      </div>
      <div className="flex-1 overflow-y-auto px-2 pb-3">
        {sorted.length === 0 ? (
          <div className="px-3 py-6 text-sm text-white/45">
            No conversations yet. Start a new chat.
          </div>
        ) : (
          <ul className="space-y-1">
            {sorted.map((conv) => {
              const active = conv.id === activeConversationId;
              return (
                <li key={conv.id}>
                  <div
                    className={cn(
                      "group flex items-center gap-2 rounded-xl px-2 py-1.5 transition",
                      active
                        ? "bg-[#333537] ring-1 ring-[#3C4043]"
                        : "hover:bg-[#282A2C]"
                    )}
                  >
                    <button
                      type="button"
                      onClick={() => onSelectConversation(conv.id)}
                      className="flex min-w-0 flex-1 flex-col items-start gap-0.5 px-2 py-1.5 text-left"
                      title={conv.title}
                    >
                      <span
                        className={cn(
                          "w-full truncate text-sm",
                          active ? "text-white" : "text-white/82"
                        )}
                      >
                        {truncate(conv.title, 34)}
                      </span>
                      <span className="text-[11px] text-white/40">
                        {formatDateLabel(conv.updatedAt)}
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteConversation(conv.id);
                      }}
                      className="mr-1 rounded-md p-1.5 text-white/25 opacity-0 transition hover:bg-[#333537] hover:text-[#FF6B7A] group-hover:opacity-100 focus:opacity-100"
                      aria-label={`Delete ${conv.title}`}
                      title="Delete conversation"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {/* Bottom */}
      <div className="border-t border-[#3C4043] p-3">
        <button
          type="button"
          onClick={onOpenSettings}
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm text-white/80 transition hover:bg-[#333537] hover:text-white"
        >
          <Settings size={18} className="text-white/60" />
          <span>Settings</span>
        </button>

        <div className="mt-2 flex items-center gap-3 rounded-xl px-3 py-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-[#FF0090]/70 to-[#D4A853]/70 text-sm font-semibold text-white">
            U
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-white/90">You</p>
            <p className="truncate text-[11px] text-white/45">Local workspace</p>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop sidebar */}
      <aside
        className={cn(
          "relative z-20 hidden h-full shrink-0 border-r border-[#3C4043] transition-[width,opacity] duration-300 ease-out md:block",
          sidebarOpen ? "w-[300px] opacity-100" : "w-0 opacity-0"
        )}
      >
        <div className={cn("h-full w-[300px]", !sidebarOpen && "invisible")}>
          {sidebarContent}
        </div>
      </aside>

      {/* Mobile overlay sidebar */}
      <div
        className={cn(
          "fixed inset-0 z-40 md:hidden",
          mobileOpen ? "pointer-events-auto" : "pointer-events-none"
        )}
      >
        <div
          className={cn(
            "absolute inset-0 bg-black/45 transition-opacity duration-300",
            mobileOpen ? "opacity-100" : "opacity-0"
          )}
          onClick={onCloseMobile}
          aria-hidden="true"
        />
        <aside
          className={cn(
            "absolute inset-y-0 left-0 w-[86%] max-w-[320px] border-r border-[#3C4043] shadow-2xl transition-transform duration-300 ease-out",
            mobileOpen ? "translate-x-0" : "-translate-x-full"
          )}
        >
          {sidebarContent}
        </aside>
      </div>
    </>
  );
}
