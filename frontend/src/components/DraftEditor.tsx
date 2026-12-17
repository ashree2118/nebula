"use client";
import { Check, Copy, Send, X } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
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

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>
          Version {draft.version} ·{" "}
          <span className="rounded-full bg-muted px-2 py-0.5 font-medium capitalize text-foreground">{draft.status.replace("_", " ")}</span>
        </span>
        <span>{words} words · cites {draft.cited_evidence_ids.join(", ") || "nothing"}</span>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="subject">Subject</Label>
        <Input id="subject" value={subject} disabled={!editable} onChange={(e) => setSubject(e.target.value)} />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="body">Body</Label>
        <Textarea id="body" rows={10} value={body} disabled={!editable} onChange={(e) => setBody(e.target.value)} />
      </div>

      {confirm ? (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm" role="alertdialog">
          <p className="mb-3">
            {confirm === "approve" && "Approve this message? Nebula never sends it for you — you copy and send it yourself."}
            {confirm === "reject" && "Reject this draft?"}
            {confirm === "sent" && "Mark this message as sent? This records it in the activity log and blocks duplicate outreach."}
          </p>
          <div className="flex gap-2">
            <Button disabled={busy} onClick={doConfirm} className="rounded-full">
              {confirm === "approve" ? "Confirm approve" : confirm === "reject" ? "Confirm reject" : "Confirm sent"}
            </Button>
            <Button variant="outline" disabled={busy} onClick={() => setConfirm(null)} className="rounded-full">
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          {editable && (
            <>
              <Button variant="outline" disabled={!dirty || busy} onClick={() => run(() => onSave(subject, body))} className="rounded-full">
                Save edits
              </Button>
              <Button onClick={() => setConfirm("approve")} className="rounded-full">
                <Check /> Approve
              </Button>
              <Button variant="outline" onClick={() => setConfirm("reject")} className="rounded-full text-destructive hover:text-destructive">
                <X /> Reject
              </Button>
            </>
          )}
          {draft.status === "approved" && (
            <>
              <Button
                variant="outline"
                className="rounded-full"
                onClick={async () => {
                  await navigator.clipboard.writeText(`Subject: ${draft.subject}\n\n${draft.body}`);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1500);
                }}
              >
                <Copy /> {copied ? "Copied" : "Copy"}
              </Button>
              <Button onClick={() => setConfirm("sent")} className="rounded-full">
                <Send /> Mark as sent
              </Button>
            </>
          )}
        </div>
      )}
    </div>
  );
}
