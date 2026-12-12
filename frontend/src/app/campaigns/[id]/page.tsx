"use client";
import { use, useCallback, useEffect, useRef, useState } from "react";
import { ErrorState } from "@/components/ErrorState";
import { ProspectTable } from "@/components/ProspectTable";
import { ProspectProgressList, RunTimeline } from "@/components/RunTimeline";
import { Spinner } from "@/components/Spinner";
import { ApiError, apiFetch, type CampaignOut, type ProspectDetail, type RunOut } from "@/lib/api";
import { initialRunState, markFailed, markStopped, runReducer, type RunViewState } from "@/lib/runReducer";
import { streamRun } from "@/lib/sse";
import { useApi } from "@/lib/useApi";

export default function CampaignPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const campaign = useApi<CampaignOut>(`/api/campaigns/${id}`);
  const prospects = useApi<ProspectDetail[]>(`/api/campaigns/${id}/prospects`);
  const [run, setRun] = useState<RunViewState>(initialRunState);
  const abortRef = useRef<AbortController | null>(null);
  const lastRunKey = `nebula_last_run_${id}`;

  const start = useCallback(async () => {
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setRun({ ...initialRunState, status: "running" });
    try {
      await streamRun(`/api/campaigns/${id}/run`, {
        signal: ctrl.signal,
        onEvent: (e) => {
          setRun((s) => runReducer(s, e));
          const runId = (e.data as { run_id?: string }).run_id;
          if (e.type === "run_started" && runId) window.localStorage.setItem(lastRunKey, runId);
        },
      });
      if (ctrl.signal.aborted) setRun((s) => markStopped(s));
    } catch (err) {
      setRun((s) => markFailed(s, err instanceof ApiError ? err.message : "The run failed."));
    } finally {
      abortRef.current = null;
      void prospects.reload();
    }
  }, [id, lastRunKey, prospects]);

  const stop = () => abortRef.current?.abort();
  useEffect(() => () => abortRef.current?.abort(), []);

  async function showLastRun() {
    const runId = window.localStorage.getItem(lastRunKey);
    if (!runId) return;
    try {
      const r = await apiFetch<RunOut>(`/api/runs/${runId}`);
      setRun(r.events.reduce(runReducer, initialRunState));
    } catch (err) {
      setRun((s) => markFailed(s, err instanceof ApiError ? err.message : "Could not load the run."));
    }
  }

  const running = run.status === "running";
  return (
    <div className="space-y-6">
      {campaign.loading && <Spinner />}
      {campaign.error && <ErrorState message={campaign.error} onRetry={campaign.reload} />}
      {campaign.data && (
        <div>
          <h1 className="text-2xl font-semibold">{campaign.data.name}</h1>
          <p className="mt-1 text-sm text-slate-600">{campaign.data.target_description}</p>
        </div>
      )}

      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="font-medium">Agent run</h2>
          {!running ? (
            <button onClick={start} className="rounded bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700">
              {run.status === "error" || run.status === "stopped" ? "Retry run" : "Run agent"}
            </button>
          ) : (
            <button onClick={stop} className="rounded bg-red-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-700">Stop</button>
          )}
          {!running && <button onClick={showLastRun} className="text-sm text-slate-500 hover:text-slate-800">Show last run</button>}
          {running && <Spinner label="Agent working…" />}
          {run.status === "done" && <span className="text-sm text-emerald-700">Run complete</span>}
          {run.status === "stopped" && <span className="text-sm text-amber-700">Stopped</span>}
        </div>
        {run.status === "error" && run.error && <div className="mt-3"><ErrorState message={run.error} onRetry={start} /></div>}
        {run.warnings.length > 0 && (
          <ul className="mt-3 space-y-1 text-xs text-amber-800">{run.warnings.map((w, i) => <li key={i}>⚠ {w}</li>)}</ul>
        )}
        <div className="mt-4 grid gap-6 md:grid-cols-2">
          <RunTimeline steps={run.steps} />
          <ProspectProgressList prospects={run.prospects} />
        </div>
      </section>

      <section>
        <h2 className="mb-2 font-medium">Prospects</h2>
        {prospects.loading && !prospects.data && <Spinner />}
        {prospects.error && <ErrorState message={prospects.error} onRetry={prospects.reload} />}
        {prospects.data && <ProspectTable campaignId={id} prospects={prospects.data} />}
      </section>
    </div>
  );
}
