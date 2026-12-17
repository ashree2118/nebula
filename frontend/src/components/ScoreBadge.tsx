import { cn } from "@/lib/utils";

export function ScoreBadge({ score }: { score: number | null | undefined }) {
  if (score === null || score === undefined) return <span className="text-muted-foreground">—</span>;
  const tone =
    score >= 70 ? "bg-emerald-50 text-emerald-700 ring-emerald-200"
    : score >= 50 ? "bg-amber-50 text-amber-700 ring-amber-200"
    : "bg-muted text-muted-foreground ring-border";
  return (
    <span className={cn("inline-flex min-w-9 justify-center rounded-full px-2.5 py-0.5 text-xs font-semibold tabular-nums ring-1 ring-inset", tone)}>
      {score}
    </span>
  );
}

export function SourceBadge({ source }: { source: string | undefined }) {
  if (!source) return null;
  const live = source === "live";
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ring-1 ring-inset",
        live ? "bg-sky-50 text-sky-700 ring-sky-200" : "bg-violet-50 text-violet-700 ring-violet-200",
      )}
    >
      {source}
    </span>
  );
}

const LABELS: Record<string, string> = {
  drafted: "Draft ready",
  skipped_insufficient: "Not enough evidence",
  skipped_contacted: "Already contacted",
  low_score: "Low fit",
  draft_failed: "Draft failed checks",
  error: "Error",
  discovered: "Discovered",
  researching: "Researching",
  qualified: "Qualified",
};

export function StatusBadge({ status }: { status: string | undefined }) {
  if (!status) return null;
  const good = status === "drafted";
  const bad = status === "error" || status === "draft_failed";
  const dot = good ? "bg-emerald-500" : bad ? "bg-destructive" : "bg-muted-foreground/50";
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-foreground/80">
      <span className={cn("size-1.5 rounded-full", dot)} />
      {LABELS[status] ?? status}
    </span>
  );
}
