"use client";
import { ErrorState } from "@/components/ErrorState";
import { EmptyState, PageHeader } from "@/components/PageHeader";
import { Spinner } from "@/components/Spinner";
import type { ActivityOut } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function ActivityPage() {
  const { data, error, loading, reload } = useApi<ActivityOut[]>("/api/activity");
  return (
    <div>
      <PageHeader title="Activity" description="Approved and sent outreach. This log also prevents contacting the same person twice." />
      {loading && !data && <Spinner />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && <EmptyState>No outreach activity yet.</EmptyState>}
      {data && data.length > 0 && (
        <ul className="divide-y divide-border overflow-hidden rounded-2xl border border-border bg-white shadow-card">
          {data.map((a) => (
            <li key={a.id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
              <span className="w-20 rounded-full bg-muted px-2.5 py-0.5 text-center text-xs font-semibold capitalize">{a.kind}</span>
              <span className="font-medium">{a.name}</span>
              <span className="text-muted-foreground">{a.company}</span>
              <span className="ml-auto text-xs text-muted-foreground">{new Date(a.created_at).toLocaleString()}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
