import { API_URL, ApiError, errorFrom, type RunEventOut } from "./api";
import { getToken } from "./auth";

interface StreamOpts {
  signal: AbortSignal;
  onEvent: (e: RunEventOut) => void;
  body?: unknown;
}

/** POST to an SSE endpoint and deliver each `data:` frame. Resolves quietly when aborted. */
export async function streamRun(path: string, opts: StreamOpts): Promise<void> {
  const headers = new Headers({ accept: "text/event-stream" });
  const token = getToken();
  if (token) headers.set("authorization", `Bearer ${token}`);
  if (opts.body !== undefined) headers.set("content-type", "application/json");
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: opts.signal,
    });
  } catch (e) {
    if (opts.signal.aborted) return;
    throw new ApiError(0, "Cannot reach the server. It may be waking up — try again in a few seconds.");
  }
  if (!res.ok || !res.body) throw await errorFrom(res);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      if (opts.signal.aborted) return;
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let idx: number;
      while ((idx = buffer.indexOf("\n\n")) !== -1) {
        const frame = buffer.slice(0, idx);
        buffer = buffer.slice(idx + 2);
        const data = frame
          .split("\n")
          .filter((l) => l.startsWith("data:"))
          .map((l) => l.slice(5).trimStart())
          .join("\n");
        if (!data) continue;
        if (opts.signal.aborted) return;
        opts.onEvent(JSON.parse(data) as RunEventOut);
      }
    }
  } catch (e) {
    if (opts.signal.aborted) return;
    throw e;
  } finally {
    reader.cancel().catch(() => {});
  }
}
