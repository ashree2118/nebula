import type { ProspectDetail } from "@/lib/api";
import { SourceBadge } from "./ScoreBadge";

export function EvidenceList({ evidence, cited }: { evidence: ProspectDetail["evidence"]; cited: string[] }) {
  if (evidence.length === 0) return <p className="text-sm text-slate-500">No evidence was collected.</p>;
  return (
    <ul className="space-y-2">
      {evidence.map((e) => (
        <li key={e.id} className={`rounded border p-3 text-sm ${cited.includes(e.ref) ? "border-indigo-300 bg-indigo-50" : "border-slate-200 bg-white"}`}>
          <div className="mb-1 flex items-center gap-2 text-xs text-slate-500">
            <code className="font-semibold">{e.ref}</code>
            <SourceBadge source={e.source_type} />
            {cited.includes(e.ref) && <span className="font-medium text-indigo-700">cited in draft</span>}
          </div>
          <p>{e.snippet}</p>
          {e.url && (
            <a href={e.url} target="_blank" rel="noreferrer" className="mt-1 block truncate text-xs text-indigo-700 hover:underline">{e.url}</a>
          )}
        </li>
      ))}
    </ul>
  );
}
