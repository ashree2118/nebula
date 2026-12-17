"use client";
import { Play, Square } from "lucide-react";
import { use, useCallback, useEffect, useRef, useState } from "react";
import { ErrorState } from "@/components/ErrorState";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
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
    <div className="space-y-8">
      {campaign.loading && <Spinner />}
      {campaign.error && <ErrorState message={campaign.error} onRetry={campaign.reload} />}
      {campaign.data && <PageHeader title={campaign.data.name} description={campaign.data.target_description} />}

      <section className="rounded-[24px] border border-border bg-white p-5 shadow-card">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="mr-1 text-base font-semibold">Agent run</h2>
          {!running ? (
            <Button onClick={start} className="rounded-full">
              <Play /> {run.status === "error" || run.status === "stopped" ? "Retry run" : "Run agent"}
            </Button>
          ) : (
            <Button onClick={stop} variant="destructive" className="rounded-full">
              <Square /> Stop
            </Button>
          )}
          {!running && (
            <Button variant="ghost" size="sm" onClick={showLastRun} className="rounded-full text-muted-foreground">
              Show last run
            </Button>
          )}
          {running && <Spinner label="Agent working…" />}
          {run.status === "done" && <span className="text-sm font-medium text-success">Run complete</span>}
          {run.status === "stopped" && <span className="text-sm font-medium text-warning">Stopped</span>}
        </div>
        {run.status === "error" && run.error && <div className="mt-4"><ErrorState message={run.error} onRetry={start} /></div>}
        {run.warnings.length > 0 && (
          <ul className="mt-3 space-y-1 text-xs text-warning">{run.warnings.map((w, i) => <li key={i}>⚠ {w}</li>)}</ul>
        )}
        {(run.steps.length > 0 || Object.keys(run.prospects).length > 0) && (
          <div className="mt-5 grid gap-6 border-t border-border pt-5 md:grid-cols-2">
            <RunTimeline steps={run.steps} />
            <ProspectProgressList prospects={run.prospects} />
          </div>
        )}
      </section>

      <section>
        <h2 className="mb-3 text-base font-semibold">Prospects</h2>
        {prospects.loading && !prospects.data && <Spinner />}
        {prospects.error && <ErrorState message={prospects.error} onRetry={prospects.reload} />}
        {prospects.data && <ProspectTable campaignId={id} prospects={prospects.data} />}
      </section>
    </div>
  );
}
