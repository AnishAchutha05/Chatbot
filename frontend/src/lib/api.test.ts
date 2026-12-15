import { beforeEach, describe, expect, it, vi } from "vitest";

describe("api client", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.resetModules();
    localStorage.clear();
  });

  it("sends X-Workspace-Id and parses JSON", async () => {
    localStorage.setItem("aurora_workspace_id", "ws-test");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ providers: [] }),
    });
    vi.stubGlobal("fetch", fetchMock);
    const { api } = await import("./api");
    await api.getProviders();
    const [url, init] = fetchMock.mock.calls[0];
    expect(String(url)).toContain("/api/v1/providers");
    expect((init.headers as Headers).get("X-Workspace-Id")).toBe("ws-test");
  });

  it("throws ApiError with backend error message", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 400,
      json: async () => ({ error: { code: "CONFIGURATION_ERROR", message: "Tavily missing" } }),
    });
    vi.stubGlobal("fetch", fetchMock);
    const { api, ApiError } = await import("./api");
    await expect(api.getTavilyStatus()).rejects.toBeInstanceOf(ApiError);
    await expect(api.getTavilyStatus()).rejects.toMatchObject({ message: "Tavily missing", status: 400, code: "CONFIGURATION_ERROR" });
  });
});
