import { describe, expect, it, vi, beforeEach } from "vitest";

function streamFromChunks(chunks: string[]) {
  const encoder = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    start(controller) {
      for (const c of chunks) controller.enqueue(encoder.encode(c));
      controller.close();
    },
  });
}

describe("streamChat SSE parsing", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.resetModules();
  });

  it("parses events across chunk boundaries", async () => {
    const body = streamFromChunks([
      "event: start\ndata: {\"type\":\"start\",\"conversation_id\":\"c1\",\"message_id\":\"m1\"}\n\n",
      "event: token\ndata: {\"type\":\"token\",\"content\":\"Hel",
      "lo\"}\n\nevent: final\ndata: {\"type\":\"final\",\"conversation_id\":\"c1\",\"message_id\":\"m1\",\"content\":\"Hello\",\"sources\":[]}\n\n",
    ]);

    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, body }));
    const { streamChat } = await import("./api");
    const events: Array<{ type: string; [k: string]: unknown }> = [];

    await streamChat({
      message: "hi",
      conversation_id: null,
      provider: "openai",
      model: "gpt-4o",
      options: { web_search: false },
      onEvent: (e) => events.push(e),
    });

    expect(events.map((e) => e.type)).toEqual(["start", "token", "final"]);
    expect(events[1].content).toBe("Hello");
    expect(events[2].conversation_id).toBe("c1");
  });
});
