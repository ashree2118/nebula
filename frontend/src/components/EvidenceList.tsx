import { ExternalLink } from "lucide-react";
import type { ProspectDetail } from "@/lib/api";
import { cleanSnippet } from "@/lib/cleanSnippet";
import { cn } from "@/lib/utils";
import { SourceBadge } from "./ScoreBadge";

export function EvidenceList({ evidence, cited }: { evidence: ProspectDetail["evidence"]; cited: string[] }) {
  if (evidence.length === 0) return <p className="text-sm text-muted-foreground">No evidence was collected.</p>;
  return (
    <ul className="space-y-2">
      {evidence.map((e) => {
        const isCited = cited.includes(e.ref);
        return (
          <li
            key={e.id}
            className={cn("rounded-xl border p-3 text-sm", isCited ? "border-brand/30 bg-accent" : "border-border bg-white")}
          >
            <div className="mb-1.5 flex items-center gap-2 text-xs text-muted-foreground">
              <code className="rounded bg-muted px-1.5 py-0.5 font-semibold text-foreground">{e.ref}</code>
              <SourceBadge source={e.source_type} />
              {isCited && <span className="font-medium text-accent-foreground">cited in draft</span>}
            </div>
            <p className="leading-relaxed">{cleanSnippet(e.snippet)}</p>
            {e.url && (
              <a href={e.url} target="_blank" rel="noreferrer" className="mt-1.5 flex items-center gap-1 truncate text-xs text-brand hover:underline">
                <ExternalLink className="size-3 shrink-0" />
                <span className="truncate">{e.url}</span>
              </a>
            )}
          </li>
        );
      })}
    </ul>
  );
}
