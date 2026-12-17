"use client";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { use, useState } from "react";
import { DraftEditor } from "@/components/DraftEditor";
import { ErrorState } from "@/components/ErrorState";
import { EvidenceList } from "@/components/EvidenceList";
import { ScoreBadge, SourceBadge, StatusBadge } from "@/components/ScoreBadge";
import { Spinner } from "@/components/Spinner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError, apiFetch, type ProspectDetail } from "@/lib/api";
import { streamRun } from "@/lib/sse";
import { useApi } from "@/lib/useApi";

export default function ProspectPage({ params }: { params: Promise<{ id: string; pid: string }> }) {
  const { id, pid } = use(params);
  const { data: p, error, loading, reload } = useApi<ProspectDetail>(`/api/prospects/${pid}`);
  const [actionError, setActionError] = useState<string | null>(null);
  const [instruction, setInstruction] = useState("");
  const [redrafting, setRedrafting] = useState(false);

  async function act(fn: () => Promise<unknown>) {
    setActionError(null);
    try {
      await fn();
      await reload();
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : "Action failed.");
      throw e;
    }
  }
  const draft = p?.latest_draft;
  const post = (path: string) => apiFetch(path, { method: "POST" });

  async function redraft() {
    setRedrafting(true);
    setActionError(null);
    try {
      await streamRun(`/api/prospects/${pid}/redraft`, {
        signal: new AbortController().signal,
        body: { instruction: instruction || null },
        onEvent: (e) => {
          if (e.type === "error") setActionError(String((e.data as { message?: string }).message ?? "Redraft failed."));
        },
      });
      setInstruction("");
      await reload();
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : "Redraft failed.");
    } finally {
      setRedrafting(false);
    }
  }

  if (loading && !p) return <Spinner />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!p) return null;
  const q = p.qualification;
  const canRedraft = q && !q.insufficient_evidence;

  return (
    <div className="space-y-6">
      <Link href={`/campaigns/${id}`} className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"><ArrowLeft className="size-3.5" /> Back to campaign</Link>
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-[28px] font-semibold leading-tight tracking-tight">{p.name}</h1>
        <span className="text-muted-foreground">{p.role} · {p.company}</span>
        <SourceBadge source={p.source_type} />
        <StatusBadge status={p.status} />
      </div>
      {actionError && <ErrorState message={actionError} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="space-y-4">
          <h2 className="text-base font-semibold">Research &amp; qualification</h2>
          {q ? (
            <div className="space-y-3 rounded-2xl border border-border bg-white p-5 text-sm shadow-card">
              <div className="flex items-center gap-3">
                <ScoreBadge score={q.score} /> <span className="capitalize">{q.confidence} confidence</span>
              </div>
              {q.insufficient_evidence && (
                <p className="rounded-xl bg-amber-50 p-3 text-amber-800">
                  Not enough reliable evidence to personalize outreach. No draft was written rather than inventing details.
                </p>
              )}
              <div><h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Why selected</h3><p className="text-foreground/90">{q.why_selected}</p></div>
              <div><h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Why now</h3><p className="text-foreground/90">{q.why_now}</p></div>
              <div><h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Message should focus on</h3><p className="text-foreground/90">{q.message_focus}</p></div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">This prospect was not qualified.</p>
          )}
          <h3 className="text-base font-semibold">Evidence</h3>
          <EvidenceList evidence={p.evidence} cited={draft?.cited_evidence_ids ?? q?.evidence_ids ?? []} />
        </section>

        <section className="space-y-4">
          <h2 className="text-base font-semibold">Draft</h2>
          {draft ? (
            <div className="rounded-2xl border border-border bg-white p-5 shadow-card">
              <DraftEditor
                key={draft.id + draft.status}
                draft={draft}
                onSave={(subject, body) => act(() => apiFetch(`/api/drafts/${draft.id}`, { method: "PATCH", body: JSON.stringify({ subject, body }) }))}
                onApprove={() => act(() => post(`/api/drafts/${draft.id}/approve`))}
                onReject={() => act(() => post(`/api/drafts/${draft.id}/reject`))}
                onMarkSent={() => act(() => post(`/api/drafts/${draft.id}/mark-sent`))}
              />
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No draft for this prospect.</p>
          )}
          {canRedraft && (
            <div className="rounded-2xl border border-border bg-white p-5 shadow-card">
              <Label htmlFor="instr" className="mb-1.5 block">Request another draft</Label>
              <Input id="instr" value={instruction} onChange={(e) => setInstruction(e.target.value)} placeholder="Optional: e.g. shorter, mention the hiring push" />
              <Button variant="outline" disabled={redrafting} onClick={redraft} className="mt-3 rounded-full">
                {redrafting ? "Drafting…" : "Generate new draft"}
              </Button>
            

            </div>
          )}
        </section>
      </div>
    </div>
  );
}
