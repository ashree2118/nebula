import { describe, expect, it, vi } from "vitest";
import { streamRun } from "./sse";
import type { RunEventOut } from "./api";

function streamOf(chunks: string[], gate?: Promise<void>) {
  const enc = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    async start(controller) {
      for (let i = 0; i < chunks.length; i++) {
        if (i === 1 && gate) await gate;
        controller.enqueue(enc.encode(chunks[i]));
      }
      controller.close();
    },
  });
}

function mockFetch(body: ReadableStream<Uint8Array>, status = 200) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(body, { status, headers: { "content-type": "text/event-stream" } })),
  );
}

describe("streamRun", () => {
  it("parses frames split across chunks", async () => {
    mockFetch(streamOf(['data: {"seq":1,"ty', 'pe":"done","data":{}}\n\n']));
    const events: RunEventOut[] = [];
    await streamRun("/x", { signal: new AbortController().signal, onEvent: (e) => events.push(e) });
    expect(events).toHaveLength(1);
    expect(events[0].seq).toBe(1);
    expect(events[0].type).toBe("done");
  });

  it("ignores comment lines and handles several frames in one chunk", async () => {
    mockFetch(
      streamOf([
        ': ping\n\ndata: {"seq":1,"type":"run_started","data":{}}\n\ndata: {"seq":2,"type":"done","data":{}}\n\n',
      ]),
    );
    const events: RunEventOut[] = [];
    await streamRun("/x", { signal: new AbortController().signal, onEvent: (e) => events.push(e) });
    expect(events.map((e) => e.seq)).toEqual([1, 2]);
  });

  it("stops delivering events after abort", async () => {
    let release!: () => void;
    const gate = new Promise<void>((r) => (release = r));
    mockFetch(
      streamOf(
        ['data: {"seq":1,"type":"run_started","data":{}}\n\n', 'data: {"seq":2,"type":"done","data":{}}\n\n'],
        gate,
      ),
    );
    const ctrl = new AbortController();
    const events: RunEventOut[] = [];
    const p = streamRun("/x", {
      signal: ctrl.signal,
      onEvent: (e) => {
        events.push(e);
        ctrl.abort();
        release();
      },
    });
    await p;
    expect(events).toHaveLength(1);
  });

  it("throws ApiError on non-200", async () => {
    mockFetch(streamOf(['{"detail":"Daily token budget exhausted."}']), 429);
    await expect(
      streamRun("/x", { signal: new AbortController().signal, onEvent: () => {} }),
    ).rejects.toMatchObject({ status: 429, message: "Daily token budget exhausted." });
  });
});
