"use client";
import { ErrorState } from "@/components/ErrorState";
import { Spinner } from "@/components/Spinner";
import type { ActivityOut } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function ActivityPage() {
  const { data, error, loading, reload } = useApi<ActivityOut[]>("/api/activity");
  return (
    <div>
      <h1 className="mb-4 text-2xl font-semibold">Activity</h1>
      {loading && !data && <Spinner />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && <p className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-slate-500">No outreach activity yet.</p>}
      <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200 bg-white">
        {data?.map((a) => (
          <li key={a.id} className="flex items-center gap-3 px-4 py-2 text-sm">
            <span className="w-20 rounded bg-slate-100 px-2 py-0.5 text-center text-xs font-semibold capitalize">{a.kind}</span>
            <span className="font-medium">{a.name}</span>
            <span className="text-slate-500">{a.company}</span>
            <span className="ml-auto text-xs text-slate-400">{new Date(a.created_at).toLocaleString()}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
