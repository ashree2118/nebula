"use client";
import { ArrowUpRight, Plus } from "lucide-react";
import Link from "next/link";
import { ErrorState } from "@/components/ErrorState";
import { EmptyState, PageHeader } from "@/components/PageHeader";
import { Spinner } from "@/components/Spinner";
import { Button } from "@/components/ui/button";
import { apiFetch, type CampaignOut } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function CampaignsPage() {
  const { data, error, loading, reload } = useApi<CampaignOut[]>("/api/campaigns");

  async function resetDemo() {
    if (!window.confirm("Delete all campaigns, prospects, drafts and activity? This cannot be undone.")) return;
    await apiFetch("/api/admin/reset", { method: "POST" });
    await reload();
  }
  async function loadSample() {
    await apiFetch("/api/admin/seed-demo", { method: "POST" });
    await reload();
  }
  return (
    <div>
      <PageHeader
        title="Campaigns"
        description="Describe who you want to reach. Nebula finds them, researches each with cited evidence, and drafts for your approval."
        actions={
          <>
            <Button variant="ghost" size="sm" onClick={resetDemo} className="rounded-full text-muted-foreground hover:text-destructive">
              Reset demo data
            </Button>
            <Button asChild className="rounded-full">
              <Link href="/campaigns/new"><Plus /> New campaign</Link>
            </Button>
          </>
        }
      />
      {loading && <Spinner />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && (
        <EmptyState>
          <p className="font-medium text-foreground">Welcome to Nebula. Nothing here yet.</p>
          <p className="mx-auto mt-1 max-w-md">
            Load the sample campaign to see a finished run, a scored prospect with evidence, and a draft waiting for approval. Or create your own.
          </p>
          <div className="mt-4 flex justify-center gap-2">
            <Button onClick={loadSample} className="rounded-full">Load sample data</Button>
            <Button asChild variant="outline" className="rounded-full">
              <Link href="/campaigns/new">New campaign</Link>
            </Button>
          </div>
        </EmptyState>
      )}
      <ul className="grid gap-4 sm:grid-cols-2">
        {data?.map((c) => (
          <li key={c.id}>
            <Link
              href={`/campaigns/${c.id}`}
              className="group block h-full rounded-2xl border border-border bg-white p-5 shadow-card transition-shadow hover:shadow-[0_6px_24px_rgb(20_23_28/0.10)]"
            >
              <div className="flex items-start justify-between gap-3">
                <h2 className="font-semibold">{c.name}</h2>
                <ArrowUpRight className="size-4 shrink-0 text-muted-foreground transition-colors group-hover:text-foreground" />
              </div>
              <p className="mt-1.5 line-clamp-2 text-sm text-muted-foreground">{c.target_description}</p>
              <p className="mt-4 text-xs text-muted-foreground/80">{new Date(c.created_at).toLocaleString()}</p>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
