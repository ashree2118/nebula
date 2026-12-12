"use client";
import { useState } from "react";
import type { DraftOut } from "@/lib/api";

interface Props {
  draft: DraftOut;
  onSave: (subject: string, body: string) => Promise<void>;
  onApprove: () => Promise<void>;
  onReject: () => Promise<void>;
  onMarkSent: () => Promise<void>;
}

type Confirm = "approve" | "reject" | "sent" | null;

export function DraftEditor({ draft, onSave, onApprove, onReject, onMarkSent }: Props) {
  const [subject, setSubject] = useState(draft.subject);
  const [body, setBody] = useState(draft.body);
  const [confirm, setConfirm] = useState<Confirm>(null);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const editable = draft.status === "pending_review";
  const dirty = subject !== draft.subject || body !== draft.body;
  const words = body.trim() ? body.trim().split(/\s+/).length : 0;

  async function run(fn: () => Promise<void>) {
    setBusy(true);
    try {
      await fn();
    } finally {
      setBusy(false);
      setConfirm(null);
    }
  }

  const doConfirm = () =>
    run(async () => {
      if (confirm === "approve") {
        if (dirty) await onSave(subject, body);
        await onApprove();
      } else if (confirm === "reject") await onReject();
      else if (confirm === "sent") await onMarkSent();
    });

  const field = "w-full rounded border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-50 disabled:text-slate-600";
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between text-xs text-slate-500">
        <span>Version {draft.version} · <span className="font-medium capitalize">{draft.status.replace("_", " ")}</span></span>
        <span>{words} words · cites {draft.cited_evidence_ids.join(", ") || "nothing"}</span>
      </div>
      <div>
        <label htmlFor="subject" className="mb-1 block text-sm font-medium">Subject</label>
        <input id="subject" className={field} value={subject} disabled={!editable} onChange={(e) => setSubject(e.target.value)} />
      </div>
      <div>
        <label htmlFor="body" className="mb-1 block text-sm font-medium">Body</label>
        <textarea id="body" rows={10} className={field} value={body} disabled={!editable} onChange={(e) => setBody(e.target.value)} />
      </div>

      {confirm ? (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm" role="alertdialog">
          <p className="mb-2">
            {confirm === "approve" && "Approve this message? Nebula never sends it for you — you copy and send it yourself."}
            {confirm === "reject" && "Reject this draft?"}
            {confirm === "sent" && "Mark this message as sent? This records it in the activity log and blocks duplicate outreach."}
          </p>
          <div className="flex gap-2">
            <button disabled={busy} onClick={doConfirm} className="rounded bg-indigo-600 px-3 py-1.5 font-medium text-white hover:bg-indigo-700 disabled:opacity-50">
              {confirm === "approve" ? "Confirm approve" : confirm === "reject" ? "Confirm reject" : "Confirm sent"}
            </button>
            <button disabled={busy} onClick={() => setConfirm(null)} className="rounded border border-slate-300 px-3 py-1.5">Cancel</button>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          {editable && (
            <>
              <button disabled={!dirty || busy} onClick={() => run(() => onSave(subject, body))} className="rounded border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-40">Save edits</button>
              <button onClick={() => setConfirm("approve")} className="rounded bg-emerald-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-emerald-700">Approve</button>
              <button onClick={() => setConfirm("reject")} className="rounded border border-red-300 px-3 py-1.5 text-sm text-red-700 hover:bg-red-50">Reject</button>
            </>
          )}
          {draft.status === "approved" && (
            <>
              <button
                onClick={async () => {
                  await navigator.clipboard.writeText(`Subject: ${draft.subject}\n\n${draft.body}`);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1500);
                }}
                className="rounded border border-slate-300 px-3 py-1.5 text-sm"
              >
                {copied ? "Copied" : "Copy"}
              </button>
              <button onClick={() => setConfirm("sent")} className="rounded bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700">Mark as sent</button>
            </>
          )}
        </div>
      )}
    </div>
  );
}
