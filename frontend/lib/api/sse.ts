/**
 * Minimal SSE helpers for the backend chat endpoint.
 *
 * Backend contract (POST /api/v1/chat, text/event-stream):
 * - event: meta  data: {"conversation_id": number}
 * - event: token data: {"text": string}
 * - event: done  data: {"conversation_id": number}
 * - event: error data: {"detail": string}
 *
 * Uses fetch (not EventSource) because the endpoint is POST and requires CSRF headers.
 */

export type SseEvent = {
  event: string;
  data: string;
};

export async function* readSseStream(response: Response): AsyncGenerator<SseEvent> {
  if (!response.body) return;

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");

    let sepIndex = buffer.indexOf("\n\n");
    while (sepIndex !== -1) {
      const block = buffer.slice(0, sepIndex);
      buffer = buffer.slice(sepIndex + 2);
      sepIndex = buffer.indexOf("\n\n");

      if (!block.trim()) continue;

      let event = "message";
      const dataLines: string[] = [];
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) {
          event = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trimStart());
        }
      }
      yield { event, data: dataLines.join("\n") };
    }
  }
}
