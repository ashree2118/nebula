import type { ProspectProgress, StepView } from "@/lib/runReducer";
import { cn } from "@/lib/utils";
import { ScoreBadge, SourceBadge, StatusBadge } from "./ScoreBadge";

function ToolCallCard({ step }: { step: StepView }) {
  return (
    <li className="ml-3 rounded-xl border border-border bg-white p-2.5 text-xs shadow-card">
      <div className="flex items-center gap-2">
        <span className={cn("size-2 shrink-0 rounded-full", step.status === "running" ? "animate-pulse bg-amber-500" : "bg-emerald-500")} />
        <code className="font-semibold text-brand">{step.name}</code>
        <code className="truncate text-muted-foreground">{JSON.stringify(step.args)}</code>
      </div>
      {step.result !== undefined && (
        <pre className="mt-1.5 max-h-24 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-muted/70 p-2 text-muted-foreground">{step.result}</pre>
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
          <li key={s.key} className="pt-2 text-sm font-medium">
            {s.name}
            {s.prospect ? <span className="font-normal text-muted-foreground"> · {s.prospect}</span> : null}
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
        <li key={k} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border bg-white px-3 py-2.5 text-sm shadow-card">
          <div>
            <span className="font-medium">{p.name}</span> <span className="text-muted-foreground">· {p.company}</span>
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
