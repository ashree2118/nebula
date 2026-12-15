"use client";
import Link from "next/link";
import { ErrorState } from "@/components/ErrorState";
import { Spinner } from "@/components/Spinner";
import type { CampaignOut } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import { apiFetch } from "@/lib/api";

export default function CampaignsPage() {
  const { data, error, loading, reload } = useApi<CampaignOut[]>("/api/campaigns");

  async function resetDemo() {
    if (!window.confirm("Delete all campaigns, prospects, drafts and activity? This cannot be undone.")) return;
    await apiFetch("/api/admin/reset", { method: "POST" });
    await reload();
  }
  return (
    <div>
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Campaigns</h1>
        <button onClick={resetDemo} className="ml-auto mr-3 text-sm text-slate-500 hover:text-red-700">
          Reset demo data
        </button>
        <Link href="/campaigns/new" className="rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700">
          New campaign
        </Link>
      </div>
      {loading && <Spinner />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && (
        <p className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-slate-500">
          No campaigns yet. Create one to start discovering prospects.
        </p>
      )}
      <ul className="grid gap-3 sm:grid-cols-2">
        {data?.map((c) => (
          <li key={c.id}>
            <Link href={`/campaigns/${c.id}`} className="block rounded-lg border border-slate-200 bg-white p-4 hover:border-indigo-300">
              <h2 className="font-medium">{c.name}</h2>
              <p className="mt-1 line-clamp-2 text-sm text-slate-600">{c.target_description}</p>
              <p className="mt-2 text-xs text-slate-400">{new Date(c.created_at).toLocaleString()}</p>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
