"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AppSidebar } from "@/components/AppSidebar";
import { ChatWorkspace } from "@/components/ChatWorkspace";
import { SettingsModal } from "@/components/SettingsModal";
import { DEFAULT_PROVIDER_CONFIGS } from "@/lib/mock-data";
import { api, streamChat, type BackendConversationDetail, type ChatSSEEvent } from "@/lib/api";
import { loadPersistedPrefs, savePersistedPrefs } from "@/lib/storage";
import type { Conversation, Message, ProviderConfig, ProviderId, TavilyConfig } from "@/lib/types";
import { uid } from "@/lib/utils";

function mapDetailToConversation(detail: BackendConversationDetail): Conversation {
  return {
    id: detail.id,
    title: detail.title,
    createdAt: detail.created_at,
    updatedAt: detail.updated_at,
    providerId: (detail.provider as ProviderId) || "gemini",
    model: detail.model,
    messages: (detail.messages || []).map((m) => ({
      id: m.id,
      role: m.role,
      content: m.content,
      createdAt: m.created_at,
      sources: (m.sources || []).map((s) => ({
        title: s.title,
        url: s.url,
        snippet: s.snippet,
        source_type: s.source_type,
        category: s.category,
        question: s.question,
        source: s.source,
      })),
    })),
  };
}

export default function Home() {
  const [hydrated, setHydrated] = useState(false);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [providerConfigs, setProviderConfigs] =
    useState<Record<ProviderId, ProviderConfig>>(DEFAULT_PROVIDER_CONFIGS);
  const [activeProviderId, setActiveProviderId] = useState<ProviderId>("gemini");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [tavilyConfig, setTavilyConfig] = useState<TavilyConfig>({
    apiKey: "",
    status: "unconfigured",
  });
  const [providerModels, setProviderModels] = useState<Record<ProviderId, string[]>>({
    openai: [],
    gemini: [],
    anthropic: [],
    openrouter: [],
  });
  const abortRef = useRef<AbortController | null>(null);

  // Initial load: prefs + backend data
  useEffect(() => {
    const prefs = loadPersistedPrefs();
    setActiveConversationId(prefs.activeConversationId);
    setActiveProviderId(prefs.activeProviderId);
    setSidebarOpen(prefs.sidebarOpen);
    setProviderConfigs((prev) => {
      const next = { ...prev };
      (Object.keys(prev) as ProviderId[]).forEach((id) => {
        const p = prefs.providerConfigs[id];
        next[id] = {
          ...next[id],
          status: p?.status === "valid" ? "valid" : "unconfigured",
          selectedModel: p?.selectedModel ?? null,
          validatedAt: p?.validatedAt,
          apiKey: "",
          error: undefined,
        };
      });
      return next;
    });
    setTavilyConfig((prev) => ({
      ...prev,
      status: prefs.tavilyConfigured ? "valid" : "unconfigured",
      validatedAt: prefs.tavilyValidatedAt,
      apiKey: "",
    }));

    (async () => {
      try {
        const [providersRes, tavilyRes, convRes] = await Promise.all([
          api.getProviders(),
          api.getTavilyStatus(),
          api.listConversations(),
        ]);

        setProviderConfigs((prev) => {
          const next = { ...prev };
          for (const p of providersRes.providers) {
            next[p.id] = {
              ...next[p.id],
              status: p.configured ? "valid" : "unconfigured",
              // keep previously selected model from prefs; backend doesn't store it
              validatedAt: p.configured ? next[p.id].validatedAt : undefined,
            };
          }
          return next;
        });

        setTavilyConfig((prev) => ({
          ...prev,
          status: tavilyRes.configured ? "valid" : "unconfigured",
          error: undefined,
        }));

        setConversations((prev) => {
          const prevById = new Map(prev.map((c) => [c.id, c]));
          const merged = convRes.conversations.map((c) => {
            const existing = prevById.get(c.id);
            return {
              id: c.id,
              title: c.title,
              createdAt: c.created_at,
              updatedAt: c.updated_at,
              providerId: (c.provider as ProviderId) || existing?.providerId || prefs.activeProviderId,
              model: c.model ?? existing?.model ?? null,
              messages: existing?.messages ?? [],
            };
          });
          const serverIds = new Set(merged.map((c) => c.id));
          const localOnly = prev.filter((c) => !serverIds.has(c.id));
          return [...localOnly, ...merged].sort((a, b) => (a.updatedAt < b.updatedAt ? 1 : -1));
        });

        // Load models for configured providers (active first) and auto-select a model if missing.
        const configuredProviders = providersRes.providers.filter((p) => p.configured).map((p) => p.id as ProviderId);
        const ordered = [
          prefs.activeProviderId,
          ...configuredProviders.filter((id) => id !== prefs.activeProviderId),
        ].filter((id, i, arr) => arr.indexOf(id) === i) as ProviderId[];

        for (const providerId of ordered) {
          if (!configuredProviders.includes(providerId)) continue;
          try {
            const m = await api.getModels(providerId);
            const ids = m.models.map((x) => x.id);
            setProviderModels((prev) => ({ ...prev, [providerId]: ids }));
            setProviderConfigs((prev) => {
              const current = prev[providerId];
              const nextModel =
                current.selectedModel && ids.includes(current.selectedModel)
                  ? current.selectedModel
                  : ids[0] ?? null;
              return { ...prev, [providerId]: { ...current, selectedModel: nextModel, status: "valid" } };
            });
          } catch {
            // Ignore model-load failures here; user can retry from Settings.
          }
        }
      } catch (e) {
        setNotice(e instanceof Error ? e.message : "Could not connect to backend.");
      } finally {
        setHydrated(true);
      }
    })();
  }, []);

  // Persist UI prefs (not conversations)
  useEffect(() => {
    if (!hydrated) return;
    savePersistedPrefs({
      activeConversationId,
      activeProviderId,
      providerConfigs: (Object.keys(providerConfigs) as ProviderId[]).reduce((acc, id) => {
        const c = providerConfigs[id];
        acc[id] = { status: c.status, selectedModel: c.selectedModel, validatedAt: c.validatedAt };
        return acc;
      }, {} as Record<ProviderId, Pick<ProviderConfig, "status" | "selectedModel" | "validatedAt">>),
      tavilyConfigured: tavilyConfig.status === "valid",
      tavilyValidatedAt: tavilyConfig.validatedAt,
      sidebarOpen,
      workspaceId: "local-workspace",
    });
  }, [hydrated, activeConversationId, activeProviderId, providerConfigs, tavilyConfig, sidebarOpen]);

  // Load conversation detail when selected (if messages not loaded)
  useEffect(() => {
    if (!hydrated || !activeConversationId) return;
    const existing = conversations.find((c) => c.id === activeConversationId);
    if (!existing || existing.messages.length > 0) return;
    (async () => {
      try {
        const detail = await api.getConversation(activeConversationId);
        setConversations((prev) =>
          prev.map((c) => (c.id === activeConversationId ? mapDetailToConversation(detail) : c))
        );
      } catch (e) {
        setNotice(e instanceof Error ? e.message : "Could not load conversation.");
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hydrated, activeConversationId]);

  const activeConversation = useMemo(
    () => conversations.find((c) => c.id === activeConversationId) ?? null,
    [conversations, activeConversationId]
  );

  const activeProviderConfig = providerConfigs[activeProviderId];
  const activeModel = activeProviderConfig.selectedModel;

  const refreshConversations = useCallback(async () => {
    try {
      const convRes = await api.listConversations();
      setConversations((prev) => {
        const prevById = new Map(prev.map((c) => [c.id, c]));
        const merged = convRes.conversations.map((c) => {
          const existing = prevById.get(c.id);
          return {
            id: c.id,
            title: c.title,
            createdAt: c.created_at,
            updatedAt: c.updated_at,
            providerId: (c.provider as ProviderId) || existing?.providerId || activeProviderId,
            model: c.model ?? existing?.model ?? null,
            messages: existing?.messages ?? [],
          };
        });
        // Keep any local-only conversations (e.g. temp/just-created) that server hasn't returned yet.
        const serverIds = new Set(merged.map((c) => c.id));
        const localOnly = prev.filter((c) => !serverIds.has(c.id));
        return [...localOnly, ...merged].sort((a, b) => (a.updatedAt < b.updatedAt ? 1 : -1));
      });
    } catch {
      // ignore background refresh errors
    }
  }, [activeProviderId]);

  const handleNewChat = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    setNotice(null);
    setActiveConversationId(null);
    setMobileSidebarOpen(false);
  }, []);

  const handleSelectConversation = useCallback(async (id: string) => {
    if (abortRef.current) abortRef.current.abort();
    setNotice(null);
    setActiveConversationId(id);
    setMobileSidebarOpen(false);
  }, []);

  const handleDeleteConversation = useCallback(async (id: string) => {
    try {
      await api.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      setActiveConversationId((prev) => (prev === id ? null : prev));
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Could not delete conversation.");
    }
  }, []);

  const updateProviderConfig = useCallback((id: ProviderId, patch: Partial<ProviderConfig>) => {
    setProviderConfigs((prev) => ({ ...prev, [id]: { ...prev[id], ...patch } }));
  }, []);

  const handleValidateApiKey = useCallback(
    async (providerId: ProviderId) => {
      const config = providerConfigs[providerId];
      const key = config.apiKey.trim();
      if (!key) {
        updateProviderConfig(providerId, { status: "invalid", error: "Please enter an API key." });
        return;
      }
      updateProviderConfig(providerId, { status: "validating", error: undefined });
      try {
        await api.validateProvider(providerId, key);
        // Keep key in memory only for this session; backend stores encrypted copy.
        updateProviderConfig(providerId, {
          status: "valid",
          error: undefined,
          validatedAt: new Date().toISOString(),
          // keep existing selectedModel; fetch models below
        });
        // fetch models
        try {
          const res = await api.getModels(providerId);
          const ids = res.models.map((m) => m.id);
          setProviderModels((prev) => ({ ...prev, [providerId]: ids }));
          setProviderConfigs((prev) => {
            const current = prev[providerId];
            const nextModel =
              current.selectedModel && ids.includes(current.selectedModel)
                ? current.selectedModel
                : ids[0] ?? null;
            return { ...prev, [providerId]: { ...current, selectedModel: nextModel } };
          });
        } catch (e) {
          // validation succeeded but model listing failed
          updateProviderConfig(providerId, {
            error: e instanceof Error ? e.message : "Validated, but could not load models.",
          });
        }
      } catch (e) {
        updateProviderConfig(providerId, {
          status: "invalid",
          error: e instanceof Error ? e.message : "Validation failed.",
        });
      }
    },
    [providerConfigs, updateProviderConfig]
  );

  const handleSaveTavilyKey = useCallback(async () => {
    const key = tavilyConfig.apiKey.trim();
    if (!key) {
      setTavilyConfig((prev) => ({ ...prev, status: "invalid", error: "Please enter a Tavily API key." }));
      return;
    }
    setTavilyConfig((prev) => ({ ...prev, status: "validating", error: undefined }));
    try {
      await api.validateTavily(key);
      setTavilyConfig((prev) => ({
        ...prev,
        status: "valid",
        error: undefined,
        validatedAt: new Date().toISOString(),
      }));
    } catch (e) {
      setTavilyConfig((prev) => ({
        ...prev,
        status: "invalid",
        error: e instanceof Error ? e.message : "Validation failed.",
      }));
    }
  }, [tavilyConfig.apiKey]);

  const handleSendMessage = useCallback(
    async (content: string, options: { web_search: boolean }) => {
      const trimmed = content.trim();
      if (!trimmed || isGenerating) return;

      let modelToUse = activeModel;
      if (!modelToUse) {
        // Try to recover: if provider is configured, load models and auto-pick the first.
        try {
          const status = providerConfigs[activeProviderId]?.status;
          if (status === "valid") {
            const m = await api.getModels(activeProviderId);
            const ids = m.models.map((x) => x.id);
            if (ids.length > 0) {
              modelToUse = ids[0];
              setProviderModels((prev) => ({ ...prev, [activeProviderId]: ids }));
              setProviderConfigs((prev) => ({
                ...prev,
                [activeProviderId]: { ...prev[activeProviderId], selectedModel: prev[activeProviderId].selectedModel || ids[0] },
              }));
            }
          }
        } catch {
          // fall through to user-facing notice
        }
      }

      if (!modelToUse) {
        setNotice("Select a provider and model in Settings before sending a message.");
        setSettingsOpen(true);
        return;
      }

      const now = new Date().toISOString();
      const userMessage: Message = { id: uid("msg"), role: "user", content: trimmed, createdAt: now };
      const assistantId = uid("msg");
      const assistantMessage: Message = {
        id: assistantId,
        role: "assistant",
        content: "",
        createdAt: now,
        isStreaming: true,
      };

      let targetConversationId = activeConversationId;
      if (!targetConversationId) {
        const tempId = uid("conv");
        const newConv: Conversation = {
          id: tempId,
          title: trimmed.slice(0, 60),
          createdAt: now,
          updatedAt: now,
          messages: [userMessage, assistantMessage],
          providerId: activeProviderId,
          model: modelToUse,
        };
        setConversations((prev) => [newConv, ...prev]);
        setActiveConversationId(tempId);
        targetConversationId = tempId;
      } else {
        setConversations((prev) =>
          prev.map((c) =>
            c.id === targetConversationId
              ? { ...c, messages: [...c.messages, userMessage, assistantMessage], updatedAt: now }
              : c
          )
        );
      }

      setIsGenerating(true);
      setNotice(null);
      const controller = new AbortController();
      abortRef.current = controller;

      const updateAssistant = (patch: Partial<Message>) => {
        setConversations((prev) =>
          prev.map((c) => {
            if (c.id !== targetConversationId) return c;
            return { ...c, messages: c.messages.map((m) => (m.id === assistantId ? { ...m, ...patch } : m)) };
          })
        );
      };

      try {
        await streamChat({
          message: trimmed,
          conversation_id: activeConversationId, // null for new chat
          provider: activeProviderId,
          model: modelToUse,
          options,
          signal: controller.signal,
          onEvent: (event: ChatSSEEvent) => {
            if (event.type === "start") {
              const realId = event.conversation_id;
              if (realId && targetConversationId !== realId) {
                setConversations((prev) =>
                  prev.map((c) => (c.id === targetConversationId ? { ...c, id: realId } : c))
                );
                setActiveConversationId(realId);
                targetConversationId = realId;
              }
            } else if (event.type === "status") {
              setNotice(event.message);
            } else if (event.type === "tool_start") {
              setNotice(
                event.tool === "web_search"
                  ? "Searching the web..."
                  : event.tool === "retrieve_memory"
                  ? "Checking memories..."
                  : event.tool === "store_memory"
                  ? "Saving memory..."
                  : event.tool === "search_exam_faqs" || event.tool === "search_academic_faqs"
                  ? "Searching academic knowledge base..."
                  : `Running ${event.tool}...`
              );
            } else if (event.type === "tool_end") {
              // keep notice until next event/token/final
            } else if (event.type === "token") {
              setNotice(null);
              setConversations((prev) =>
                prev.map((c) => {
                  if (c.id !== targetConversationId) return c;
                  return {
                    ...c,
                    messages: c.messages.map((m) =>
                      m.id === assistantId ? { ...m, content: m.content + event.content, isStreaming: true } : m
                    ),
                  };
                })
              );
            } else if (event.type === "final") {
              setNotice(null);
              setConversations((prev) =>
                prev.map((c) => {
                  if (c.id !== targetConversationId) return c;
                  return {
                    ...c,
                    updatedAt: new Date().toISOString(),
                    messages: c.messages.map((m) =>
                      m.id === assistantId
                        ? {
                            ...m,
                            content: event.content || m.content,
                            isStreaming: false,
                            sources: (event.sources || []).map((s) => ({
                              title: s.title,
                              url: s.url,
                              snippet: s.snippet,
                              source_type: s.source_type,
                              category: s.category,
                              question: s.question,
                              source: s.source,
                            })),
                          }
                        : m
                    ),
                  };
                })
              );
              void refreshConversations();
            } else if (event.type === "error") {
              setNotice(event.message);
              updateAssistant({ isStreaming: false, content: event.message || "An error occurred." });
            }
          },
        });
      } catch (e) {
        if ((e as Error).name === "AbortError") {
          updateAssistant({ isStreaming: false });
        } else {
          const msg = e instanceof Error ? e.message : "Could not connect to backend.";
          setNotice(msg);
          setConversations((prev) =>
            prev.map((c) => {
              if (c.id !== targetConversationId) return c;
              return {
                ...c,
                messages: c.messages.map((m) =>
                  m.id === assistantId && !m.content
                    ? { ...m, content: `Error: ${msg}`, isStreaming: false }
                    : m.id === assistantId
                    ? { ...m, isStreaming: false }
                    : m
                ),
              };
            })
          );
        }
      } finally {
        setIsGenerating(false);
        abortRef.current = null;
      }
    },
    [activeConversationId, activeModel, activeProviderId, isGenerating, providerConfigs, refreshConversations]
  );

  return (
    <div className="relative min-h-screen bg-[#131314] text-white">
      <div className="relative z-10 flex h-screen overflow-hidden">
        <AppSidebar
          conversations={conversations}
          activeConversationId={activeConversationId}
          sidebarOpen={sidebarOpen}
          mobileOpen={mobileSidebarOpen}
          onToggleSidebar={() => setSidebarOpen((v) => !v)}
          onCloseMobile={() => setMobileSidebarOpen(false)}
          onNewChat={handleNewChat}
          onSelectConversation={handleSelectConversation}
          onDeleteConversation={handleDeleteConversation}
          onOpenSettings={() => setSettingsOpen(true)}
        />

        <ChatWorkspace
          conversation={activeConversation}
          activeProviderId={activeProviderId}
          activeModel={activeModel}
          isGenerating={isGenerating}
          sidebarOpen={sidebarOpen}
          onOpenMobileSidebar={() => setMobileSidebarOpen(true)}
          onToggleSidebar={() => setSidebarOpen((v) => !v)}
          onOpenSettings={() => setSettingsOpen(true)}
          onSendMessage={handleSendMessage}
          onStopGenerating={() => {
            if (abortRef.current) abortRef.current.abort();
          }}
          notice={notice}
        />
      </div>

      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        providerConfigs={providerConfigs}
        activeProviderId={activeProviderId}
        onActiveProviderChange={(id) => {
          setActiveProviderId(id);
          // Ensure models are loaded for the newly active provider.
          const cfg = providerConfigs[id];
          const models = providerModels[id] || [];
          if (cfg?.status === "valid" && models.length === 0) {
            void (async () => {
              try {
                const res = await api.getModels(id);
                const ids = res.models.map((m) => m.id);
                setProviderModels((prev) => ({ ...prev, [id]: ids }));
                setProviderConfigs((prev) => {
                  const current = prev[id];
                  const nextModel =
                    current.selectedModel && ids.includes(current.selectedModel)
                      ? current.selectedModel
                      : ids[0] ?? null;
                  return { ...prev, [id]: { ...current, selectedModel: nextModel } };
                });
              } catch {
                /* ignore */
              }
            })();
          }
        }}
        onUpdateProviderConfig={updateProviderConfig}
        onValidateApiKey={handleValidateApiKey}
        tavilyConfig={tavilyConfig}
        onUpdateTavilyConfig={(patch) => setTavilyConfig((prev) => ({ ...prev, ...patch }))}
        onSaveTavilyKey={handleSaveTavilyKey}
        providerModels={providerModels}
        onLoadModels={async (providerId) => {
          try {
            const res = await api.getModels(providerId);
            const ids = res.models.map((m) => m.id);
            setProviderModels((prev) => ({ ...prev, [providerId]: ids }));
            setProviderConfigs((prev) => {
              const current = prev[providerId];
              const nextModel =
                current.selectedModel && ids.includes(current.selectedModel)
                  ? current.selectedModel
                  : ids[0] ?? null;
              return { ...prev, [providerId]: { ...current, selectedModel: nextModel } };
            });
          } catch (e) {
            setNotice(e instanceof Error ? e.message : "Could not load models.");
          }
        }}
      />
    </div>
  );
}
