"use client";
import Link from "next/link";
import { use, useState } from "react";
import { DraftEditor } from "@/components/DraftEditor";
import { ErrorState } from "@/components/ErrorState";
import { EvidenceList } from "@/components/EvidenceList";
import { ScoreBadge, SourceBadge, StatusBadge } from "@/components/ScoreBadge";
import { Spinner } from "@/components/Spinner";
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
  const post = (path: string, body?: unknown) =>
    apiFetch(path, { method: path.includes("drafts") && body ? "PATCH" : "POST", body: body ? JSON.stringify(body) : undefined });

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
      <Link href={`/campaigns/${id}`} className="text-sm text-indigo-700 hover:underline">← Back to campaign</Link>
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold">{p.name}</h1>
        <span className="text-slate-600">{p.role} · {p.company}</span>
        <SourceBadge source={p.source_type} />
        <StatusBadge status={p.status} />
      </div>
      {actionError && <ErrorState message={actionError} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="space-y-4">
          <h2 className="font-medium">Research &amp; qualification</h2>
          {q ? (
            <div className="space-y-3 rounded-lg border border-slate-200 bg-white p-4 text-sm">
              <div className="flex items-center gap-3">
                <ScoreBadge score={q.score} /> <span className="capitalize">{q.confidence} confidence</span>
              </div>
              {q.insufficient_evidence && (
                <p className="rounded bg-amber-50 p-2 text-amber-800">
                  Not enough reliable evidence to personalize outreach. No draft was written rather than inventing details.
                </p>
              )}
              <div><h3 className="font-medium">Why selected</h3><p className="text-slate-700">{q.why_selected}</p></div>
              <div><h3 className="font-medium">Why now</h3><p className="text-slate-700">{q.why_now}</p></div>
              <div><h3 className="font-medium">Message should focus on</h3><p className="text-slate-700">{q.message_focus}</p></div>
            </div>
          ) : (
            <p className="text-sm text-slate-500">This prospect was not qualified.</p>
          )}
          <h3 className="font-medium">Evidence</h3>
          <EvidenceList evidence={p.evidence} cited={draft?.cited_evidence_ids ?? q?.evidence_ids ?? []} />
        </section>

        <section className="space-y-4">
          <h2 className="font-medium">Draft</h2>
          {draft ? (
            <div className="rounded-lg border border-slate-200 bg-white p-4">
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
            <p className="text-sm text-slate-500">No draft for this prospect.</p>
          )}
          {canRedraft && (
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <label htmlFor="instr" className="mb-1 block text-sm font-medium">Request another draft</label>
              <input id="instr" value={instruction} onChange={(e) => setInstruction(e.target.value)} placeholder="Optional: e.g. shorter, mention the hiring push" className="w-full rounded border border-slate-300 px-3 py-2 text-sm" />
              <button disabled={redrafting} onClick={redraft} className="mt-2 rounded border border-indigo-300 px-3 py-1.5 text-sm text-indigo-700 hover:bg-indigo-50 disabled:opacity-50">
                {redrafting ? "Drafting…" : "Generate new draft"}
              </button>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
