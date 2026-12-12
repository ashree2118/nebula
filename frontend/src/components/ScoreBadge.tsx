export function ScoreBadge({ score }: { score: number | null | undefined }) {
  if (score === null || score === undefined) return <span className="text-slate-400">—</span>;
  const tone = score >= 70 ? "bg-emerald-100 text-emerald-800" : score >= 50 ? "bg-amber-100 text-amber-800" : "bg-slate-100 text-slate-600";
  return <span className={`rounded px-2 py-0.5 text-xs font-semibold ${tone}`}>{score}</span>;
}

export function SourceBadge({ source }: { source: string | undefined }) {
  if (!source) return null;
  const live = source === "live";
  return (
    <span className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${live ? "bg-sky-100 text-sky-800" : "bg-violet-100 text-violet-800"}`}>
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
  const tone = good ? "text-emerald-700" : bad ? "text-red-700" : "text-slate-600";
  return <span className={`text-xs font-medium ${tone}`}>{LABELS[status] ?? status}</span>;
}
