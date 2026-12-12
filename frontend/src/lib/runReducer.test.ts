import { describe, expect, it } from "vitest";
import { initialRunState, markStopped, runReducer } from "./runReducer";
import type { RunEventOut } from "./api";

let seq = 0;
const ev = (type: RunEventOut["type"], data: Record<string, unknown> = {}): RunEventOut => ({
  seq: ++seq,
  type,
  data,
});

describe("runReducer", () => {
  it("adds_tool_call_then_attaches_result", () => {
    let s = runReducer(initialRunState, ev("run_started"));
    s = runReducer(s, ev("tool_call", { name: "web_search", args: { query: "q" } }));
    expect(s.steps).toHaveLength(1);
    expect(s.steps[0]).toMatchObject({ kind: "tool", name: "web_search", status: "running" });
    s = runReducer(s, ev("tool_result", { name: "web_search", preview: "3 results" }));
    expect(s.steps[0]).toMatchObject({ status: "done", result: "3 results" });
  });

  it("error_event_sets_error_but_keeps_steps", () => {
    let s = runReducer(initialRunState, ev("run_started"));
    s = runReducer(s, ev("step_started", { name: "plan" }));
    s = runReducer(s, ev("error", { message: "Groq is busy", recoverable: false }));
    expect(s.status).toBe("error");
    expect(s.error).toBe("Groq is busy");
    expect(s.steps).toHaveLength(1);
  });

  it("recoverable_error_keeps_run_going", () => {
    let s = runReducer(initialRunState, ev("run_started"));
    s = runReducer(s, ev("error", { message: "Jo: 429", recoverable: true }));
    expect(s.status).toBe("running");
    expect(s.warnings).toEqual(["Jo: 429"]);
  });

  it("done_sets_status_done_and_cancelled_maps_to_stopped", () => {
    expect(runReducer(runReducer(initialRunState, ev("run_started")), ev("done", { status: "completed" })).status).toBe("done");
    expect(runReducer(runReducer(initialRunState, ev("run_started")), ev("done", { status: "cancelled" })).status).toBe("stopped");
    expect(runReducer(runReducer(initialRunState, ev("run_started")), ev("done", { status: "failed" })).status).toBe("error");
  });

  it("prospect_update_merges_by_index", () => {
    let s = runReducer(initialRunState, ev("prospect_update", { index: 0, name: "Jo", company: "Acme", status: "discovered" }));
    s = runReducer(s, ev("prospect_update", { index: 0, status: "drafted", score: 80, prospect_id: "p1" }));
    expect(s.prospects["0"]).toMatchObject({ name: "Jo", status: "drafted", score: 80, prospect_id: "p1" });
  });

  it("stopped_state_set_on_abort", () => {
    const s = markStopped(runReducer(initialRunState, ev("run_started")));
    expect(s.status).toBe("stopped");
  });
});
