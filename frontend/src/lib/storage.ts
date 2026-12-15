import { DEFAULT_PROVIDER_CONFIGS } from "./mock-data";
import type { ProviderConfig, ProviderId } from "./types";

const STORAGE_KEY = "aurora-chat-ui-prefs-v2";

export interface PersistedPrefs {
  activeConversationId: string | null;
  activeProviderId: ProviderId;
  providerConfigs: Record<ProviderId, Pick<ProviderConfig, "status" | "selectedModel" | "validatedAt">>;
  tavilyConfigured: boolean;
  tavilyValidatedAt?: string;
  sidebarOpen: boolean;
  workspaceId: string;
}

const DEFAULT_PREFS: PersistedPrefs = {
  activeConversationId: null,
  activeProviderId: "gemini",
  providerConfigs: {
    openai: { status: "unconfigured", selectedModel: null },
    gemini: { status: "unconfigured", selectedModel: null },
    anthropic: { status: "unconfigured", selectedModel: null },
    openrouter: { status: "unconfigured", selectedModel: null },
  },
  tavilyConfigured: false,
  tavilyValidatedAt: undefined,
  sidebarOpen: true,
  workspaceId: "local-workspace",
};

export function loadPersistedPrefs(): PersistedPrefs {
  if (typeof window === "undefined") return DEFAULT_PREFS;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_PREFS;
    const parsed = JSON.parse(raw) as Partial<PersistedPrefs>;
    const mergedConfigs = { ...DEFAULT_PREFS.providerConfigs };
    (Object.keys(DEFAULT_PROVIDER_CONFIGS) as ProviderId[]).forEach((id) => {
      const p = parsed.providerConfigs?.[id];
      if (p) {
        mergedConfigs[id] = {
          status: p.status === "valid" ? "valid" : "unconfigured",
          selectedModel: typeof p.selectedModel === "string" ? p.selectedModel : null,
          validatedAt: typeof p.validatedAt === "string" ? p.validatedAt : undefined,
        };
      }
    });
    return {
      activeConversationId:
        typeof parsed.activeConversationId === "string" || parsed.activeConversationId === null
          ? parsed.activeConversationId
          : DEFAULT_PREFS.activeConversationId,
      activeProviderId:
        parsed.activeProviderId && parsed.activeProviderId in DEFAULT_PROVIDER_CONFIGS
          ? (parsed.activeProviderId as ProviderId)
          : DEFAULT_PREFS.activeProviderId,
      providerConfigs: mergedConfigs,
      tavilyConfigured: parsed.tavilyConfigured === true,
      tavilyValidatedAt: typeof parsed.tavilyValidatedAt === "string" ? parsed.tavilyValidatedAt : undefined,
      sidebarOpen: typeof parsed.sidebarOpen === "boolean" ? parsed.sidebarOpen : DEFAULT_PREFS.sidebarOpen,
      workspaceId: typeof parsed.workspaceId === "string" && parsed.workspaceId ? parsed.workspaceId : DEFAULT_PREFS.workspaceId,
    };
  } catch {
    return DEFAULT_PREFS;
  }
}

export function savePersistedPrefs(state: PersistedPrefs) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}
