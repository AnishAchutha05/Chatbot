"use client";

import { Menu, PanelLeftOpen, Settings2, Sparkles } from "lucide-react";
import { PROVIDERS } from "@/lib/mock-data";
import type { Conversation, ProviderId } from "@/lib/types";
import { cn } from "@/lib/utils";
import { ChatInput } from "./ChatInput";
import { MessageList } from "./MessageList";
import { WelcomeScreen } from "./WelcomeScreen";
import { MagicCard } from "@/components/ui/magic-card";
import { Particles } from "@/components/ui/particles";

interface ChatWorkspaceProps {
  conversation: Conversation | null;
  activeProviderId: ProviderId;
  activeModel: string | null;
  isGenerating: boolean;
  sidebarOpen: boolean;
  onOpenMobileSidebar: () => void;
  onToggleSidebar: () => void;
  onOpenSettings: () => void;
  onSendMessage: (content: string, options: { web_search: boolean }) => void;
  onStopGenerating: () => void;
  notice?: string | null;
}

export function ChatWorkspace({
  conversation,
  activeProviderId,
  activeModel,
  isGenerating,
  sidebarOpen,
  onOpenMobileSidebar,
  onToggleSidebar,
  onOpenSettings,
  onSendMessage,
  onStopGenerating,
  notice,
}: ChatWorkspaceProps) {
  const provider = PROVIDERS.find((p) => p.id === activeProviderId);
  // Show chat view whenever a conversation is active (including optimistic first-send temp state).
  const showChat = !!conversation;

  return (
    <main className="relative flex min-w-0 flex-1 flex-col bg-[#131314]">
      {/* Header */}
      <header className="relative z-20 flex items-center justify-between gap-3 border-b border-[#3C4043] px-4 py-3 md:px-6">
        <div className="flex min-w-0 items-center gap-2">
          <button
            type="button"
            onClick={onOpenMobileSidebar}
            className="inline-flex rounded-lg p-2 text-white/70 transition hover:bg-[#333537] hover:text-white md:hidden"
            aria-label="Open sidebar"
          >
            <Menu size={20} />
          </button>
          {!sidebarOpen && (
            <button
              type="button"
              onClick={onToggleSidebar}
              className="hidden rounded-lg p-2 text-white/70 transition hover:bg-[#333537] hover:text-white md:inline-flex"
              aria-label="Open sidebar"
              title="Open sidebar"
            >
              <PanelLeftOpen size={20} />
            </button>
          )}

          <div className="min-w-0 pl-1">
            <div className="flex items-center gap-2">
              <h1 className="truncate text-sm font-semibold text-white/95 md:text-[15px]">
                {conversation?.title || "New chat"}
              </h1>
              {conversation && (
                <span className="hidden rounded-full border border-[#3C4043] px-2 py-0.5 text-[10px] text-white/45 sm:inline-flex">
                  {conversation.messages.length} messages
                </span>
              )}
            </div>
            <p className="truncate text-[11px] text-white/40">
              Academic study help across 10 subjects
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 md:gap-3">
          <button
            type="button"
            onClick={onOpenSettings}
            className="group flex items-center gap-2 rounded-full border border-[#3C4043] bg-[#1E1F20] px-3 py-1.5 text-left transition hover:border-[#FF0090]/30 hover:bg-[#333537]"
            title="Open settings to change provider and model"
          >
            <span className="flex h-5 w-5 items-center justify-center rounded-full bg-[#FF0090]/15 text-[#FF0090]">
              <Sparkles size={12} />
            </span>
            <span className="hidden max-w-[220px] truncate text-xs text-white/75 sm:block">
              {provider?.name || "Provider"}
              <span className="mx-1.5 text-white/30">·</span>
              <span className={cn(activeModel ? "text-white/85" : "text-white/40")}>
                {activeModel || "No model selected"}
              </span>
            </span>
            <span className="text-xs text-white/70 sm:hidden">Model</span>
          </button>

          <button
            type="button"
            onClick={onOpenSettings}
            className="inline-flex rounded-lg p-2 text-white/65 transition hover:bg-[#333537] hover:text-white"
            aria-label="Open settings"
            title="Settings"
          >
            <Settings2 size={18} />
          </button>
        </div>
      </header>

      {/* Content */}
      <div className="relative flex min-h-0 flex-1 flex-col overflow-hidden">
        {!showChat ? (
          <div className="relative flex flex-1 flex-col items-center justify-center overflow-y-auto px-4 py-10 md:px-6">
            <Particles
              className="absolute inset-0 z-0"
              quantity={90}
              ease={80}
              color="#ffffff"
              size={0.5}
              staticity={40}
            />
            <div className="relative z-10 mx-auto flex w-full max-w-3xl flex-col items-center">
              <WelcomeScreen />

              <div className="mt-8 w-full">
                <MagicCard
                  className="rounded-3xl"
                  gradientFrom="#FF0090"
                  gradientTo="#D4A853"
                  gradientColor="#3a1a2d"
                  gradientOpacity={0.45}
                  gradientSize={260}
                >
                  <ChatInput
                    onSend={onSendMessage}
                    onStop={onStopGenerating}
                    isGenerating={isGenerating}
                    disabled={false}
                    variant="center"
                  />
                </MagicCard>
                {notice && (
                  <p className="mt-3 text-center text-xs text-white/45">{notice}</p>
                )}
                <p className="mt-3 text-center text-[11px] text-white/35">
                  Answers use the academic knowledge base when relevant. Simulated educational content (not official board material).
                </p>
              </div>
            </div>
          </div>
        ) : (
          <>
            <MessageList messages={conversation.messages} isGenerating={isGenerating} />
            <div className="border-t border-[#3C4043] bg-[#131314] px-4 pb-4 pt-3 md:px-6 md:pb-6">
              <div className="mx-auto w-full max-w-4xl">
                <MagicCard
                  className="rounded-3xl"
                  gradientFrom="#FF0090"
                  gradientTo="#D4A853"
                  gradientColor="#3a1a2d"
                  gradientOpacity={0.35}
                  gradientSize={260}
                >
                  <ChatInput
                    onSend={onSendMessage}
                    onStop={onStopGenerating}
                    isGenerating={isGenerating}
                    disabled={false}
                  />
                </MagicCard>
                {notice && (
                  <p className="mt-3 text-center text-xs text-white/45">{notice}</p>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
