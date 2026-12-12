import type { ProspectProgress, StepView } from "@/lib/runReducer";
import { ScoreBadge, SourceBadge, StatusBadge } from "./ScoreBadge";

function ToolCallCard({ step }: { step: StepView }) {
  return (
    <li className="ml-4 rounded border border-slate-200 bg-white p-2 text-xs">
      <div className="flex items-center gap-2">
        <span className={`h-2 w-2 rounded-full ${step.status === "running" ? "animate-pulse bg-amber-500" : "bg-emerald-500"}`} />
        <code className="font-semibold text-indigo-700">{step.name}</code>
        <code className="truncate text-slate-500">{JSON.stringify(step.args)}</code>
      </div>
      {step.result !== undefined && (
        <pre className="mt-1 max-h-24 overflow-auto whitespace-pre-wrap break-words text-slate-600">{step.result}</pre>
      )}
    </li>
  );
}

export function RunTimeline({ steps }: { steps: StepView[] }) {
  if (steps.length === 0) return null;
  return (
    <ol className="space-y-1.5" aria-label="Agent steps">
      {steps.map((s) =>
        s.kind === "tool" ? (
          <ToolCallCard key={s.key} step={s} />
        ) : (
          <li key={s.key} className="pt-2 text-sm font-medium text-slate-800">
            {s.name}
            {s.prospect ? <span className="font-normal text-slate-500"> · {s.prospect}</span> : null}
          </li>
        ),
      )}
    </ol>
  );
}

export function ProspectProgressList({ prospects }: { prospects: Record<string, ProspectProgress> }) {
  const rows = Object.entries(prospects);
  if (rows.length === 0) return null;
  return (
    <ul className="space-y-2">
      {rows.map(([k, p]) => (
        <li key={k} className="flex items-center justify-between rounded border border-slate-200 bg-white px-3 py-2 text-sm">
          <div>
            <span className="font-medium">{p.name}</span> <span className="text-slate-500">· {p.company}</span>
          </div>
          <div className="flex items-center gap-2">
            <SourceBadge source={p.source_type} />
            <ScoreBadge score={p.score} />
            <StatusBadge status={p.status} />
          </div>
        </li>
      ))}
    </ul>
  );
}
