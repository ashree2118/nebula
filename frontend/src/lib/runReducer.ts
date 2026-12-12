import type { RunEventOut } from "./api";

export interface StepView {
  key: number;
  kind: "step" | "tool";
  name: string;
  prospect?: string;
  args?: Record<string, unknown>;
  result?: string;
  status: "running" | "done";
}

export interface ProspectProgress {
  name?: string;
  company?: string;
  role?: string | null;
  status?: string;
  score?: number | null;
  source_type?: string;
  prospect_id?: string;
}

export interface RunViewState {
  status: "idle" | "running" | "done" | "error" | "stopped";
  steps: StepView[];
  prospects: Record<string, ProspectProgress>;
  warnings: string[];
  error?: string;
}

export const initialRunState: RunViewState = { status: "idle", steps: [], prospects: {}, warnings: [] };

type D = Record<string, unknown>;

export function runReducer(state: RunViewState, event: RunEventOut): RunViewState {
  const d = event.data as D;
  switch (event.type) {
    case "run_started":
      return { ...initialRunState, status: "running" };
    case "step_started":
      return {
        ...state,
        steps: [...state.steps, { key: event.seq, kind: "step", name: String(d.name), prospect: d.prospect as string | undefined, status: "done" }],
      };
    case "tool_call":
      return {
        ...state,
        steps: [...state.steps, { key: event.seq, kind: "tool", name: String(d.name), args: d.args as D, status: "running" }],
      };
    case "tool_result": {
      const steps = [...state.steps];
      for (let i = steps.length - 1; i >= 0; i--) {
        if (steps[i].kind === "tool" && steps[i].name === d.name && steps[i].result === undefined) {
          steps[i] = { ...steps[i], status: "done", result: String(d.preview ?? "") };
          break;
        }
      }
      return { ...state, steps };
    }
    case "prospect_update": {
      const key = String(d.index);
      const { index: _index, ...rest } = d;
      void _index;
      return { ...state, prospects: { ...state.prospects, [key]: { ...state.prospects[key], ...(rest as ProspectProgress) } } };
    }
    case "error": {
      const message = String(d.message ?? "Unknown error");
      if (d.recoverable) return { ...state, warnings: [...state.warnings, message] };
      return { ...state, status: "error", error: message };
    }
    case "done": {
      const map: Record<string, RunViewState["status"]> = { completed: "done", cancelled: "stopped", failed: "error" };
      return { ...state, status: map[String(d.status)] ?? "done" };
    }
    default:
      return state;
  }
}

export function markStopped(state: RunViewState): RunViewState {
  return { ...state, status: "stopped" };
}

export function markFailed(state: RunViewState, message: string): RunViewState {
  return { ...state, status: "error", error: message };
}
