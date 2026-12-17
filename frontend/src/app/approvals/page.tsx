"use client";
import { ArrowRight } from "lucide-react";
import Link from "next/link";
import { ErrorState } from "@/components/ErrorState";
import { EmptyState, PageHeader } from "@/components/PageHeader";
import { ScoreBadge, SourceBadge } from "@/components/ScoreBadge";
import { Spinner } from "@/components/Spinner";
import type { ApprovalItem } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function ApprovalsPage() {
  const { data, error, loading, reload } = useApi<ApprovalItem[]>("/api/approvals");
  return (
    <div>
      <PageHeader title="Approval queue" description="Every message waits here for a human decision. Nothing is sent automatically." />
      {loading && !data && <Spinner />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && <EmptyState>Nothing waiting for review.</EmptyState>}
      <ul className="space-y-3">
        {data?.map((a) => (
          <li key={a.draft.id} className="rounded-2xl border border-border bg-white p-5 shadow-card">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">{a.prospect.name}</span>
              <span className="text-sm text-muted-foreground">{a.prospect.role} · {a.prospect.company}</span>
              <SourceBadge source={a.prospect.source_type} />
              <ScoreBadge score={a.score} />
              <Link
                href={`/campaigns/${a.prospect.campaign_id}/prospects/${a.prospect.id}`}
                className="ml-auto inline-flex items-center gap-1 rounded-full bg-primary px-3.5 py-1.5 text-sm font-medium text-primary-foreground"
              >
                Review <ArrowRight className="size-3.5" />
              </Link>
            </div>
            <p className="mt-3 text-sm font-medium">{a.draft.subject}</p>
            <p className="mt-1 line-clamp-3 whitespace-pre-line text-sm text-muted-foreground">{a.draft.body}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}
