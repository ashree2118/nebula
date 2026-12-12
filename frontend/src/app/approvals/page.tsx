"use client";
import Link from "next/link";
import { ErrorState } from "@/components/ErrorState";
import { ScoreBadge, SourceBadge } from "@/components/ScoreBadge";
import { Spinner } from "@/components/Spinner";
import type { ApprovalItem } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function ApprovalsPage() {
  const { data, error, loading, reload } = useApi<ApprovalItem[]>("/api/approvals");
  return (
    <div>
      <h1 className="mb-1 text-2xl font-semibold">Approval queue</h1>
      <p className="mb-4 text-sm text-slate-600">Every message waits here for a human decision. Nothing is sent automatically.</p>
      {loading && !data && <Spinner />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && <p className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-slate-500">Nothing waiting for review.</p>}
      <ul className="space-y-3">
        {data?.map((a) => (
          <li key={a.draft.id} className="rounded-lg border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium">{a.prospect.name}</span>
              <span className="text-sm text-slate-500">{a.prospect.role} · {a.prospect.company}</span>
              <SourceBadge source={a.prospect.source_type} />
              <ScoreBadge score={a.score} />
              <Link href={`/campaigns/${a.prospect.campaign_id}/prospects/${a.prospect.id}`} className="ml-auto text-sm font-medium text-indigo-700 hover:underline">Review →</Link>
            </div>
            <p className="mt-2 text-sm font-medium">{a.draft.subject}</p>
            <p className="mt-1 line-clamp-3 whitespace-pre-line text-sm text-slate-600">{a.draft.body}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}
