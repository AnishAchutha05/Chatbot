import { describe, expect, it, beforeEach } from "vitest";
import { loadPersistedPrefs, savePersistedPrefs } from "./storage";

describe("storage prefs", () => {
  beforeEach(() => localStorage.clear());

  it("does not persist conversations and keeps prefs", () => {
    savePersistedPrefs({
      activeConversationId: "c1",
      activeProviderId: "openai",
      providerConfigs: {
        openai: { status: "valid", selectedModel: "gpt-4o", validatedAt: "now" },
        gemini: { status: "unconfigured", selectedModel: null },
        anthropic: { status: "unconfigured", selectedModel: null },
        openrouter: { status: "unconfigured", selectedModel: null },
      },
      tavilyConfigured: true,
      tavilyValidatedAt: "now",
      sidebarOpen: false,
      workspaceId: "ws1",
    });
    const raw = localStorage.getItem("aurora-chat-ui-prefs-v2")!;
    expect(raw).not.toContain("messages");
    const loaded = loadPersistedPrefs();
    expect(loaded.activeConversationId).toBe("c1");
    expect(loaded.providerConfigs.openai.selectedModel).toBe("gpt-4o");
    expect(loaded.workspaceId).toBe("ws1");
  });
});
