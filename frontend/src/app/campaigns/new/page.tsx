"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ErrorState } from "@/components/ErrorState";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { apiFetch, ApiError, type CampaignIn, type CampaignOut } from "@/lib/api";

const list = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);

function Field({ id, label, children }: { id: string; label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{label}</Label>
      {children}
    </div>
  );
}

export default function NewCampaignPage() {
  const router = useRouter();
  const [f, setF] = useState({
    name: "", target: "", industries: "", roles: "", size: "", geography: "", offering: "", sender: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
    setF({ ...f, [k]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body: CampaignIn = {
      name: f.name,
      target_description: f.target,
      criteria: {
        industries: list(f.industries),
        roles: list(f.roles),
        company_size: f.size || null,
        geography: f.geography || null,
      },
      offering: f.offering,
      sender_name: f.sender,
    };
    try {
      const c = await apiFetch<CampaignOut>("/api/campaigns", { method: "POST", body: JSON.stringify(body) });
      router.push(`/campaigns/${c.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create campaign.");
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader title="New campaign" description="The more specific the audience and offer, the better the research and drafts." />
      <form onSubmit={submit} className="space-y-5 rounded-[24px] border border-border bg-white p-6 shadow-card">
        <Field id="name" label="Campaign name">
          <Input id="name" required value={f.name} onChange={set("name")} />
        </Field>
        <Field id="target" label="Who are you trying to reach, and why?">
          <Textarea id="target" required rows={3} value={f.target} onChange={set("target")} />
        </Field>
        <div className="grid gap-5 sm:grid-cols-2">
          <Field id="ind" label="Industries (comma separated)">
            <Input id="ind" value={f.industries} onChange={set("industries")} />
          </Field>
          <Field id="roles" label="Roles (comma separated)">
            <Input id="roles" value={f.roles} onChange={set("roles")} />
          </Field>
          <Field id="size" label="Company size">
            <Input id="size" value={f.size} onChange={set("size")} />
          </Field>
          <Field id="geo" label="Geography">
            <Input id="geo" value={f.geography} onChange={set("geography")} />
          </Field>
        </div>
        <Field id="off" label="What do you offer?">
          <Textarea id="off" required rows={3} value={f.offering} onChange={set("offering")} />
        </Field>
        <Field id="sender" label="Sender name">
          <Input id="sender" required value={f.sender} onChange={set("sender")} />
        </Field>
        {error && <ErrorState message={error} />}
        <div className="flex justify-end gap-2 border-t border-border pt-5">
          <Button type="button" variant="outline" className="rounded-full" onClick={() => router.push("/campaigns")}>
            Cancel
          </Button>
          <Button disabled={busy} className="rounded-full">
            {busy ? "Creating…" : "Create campaign"}
          </Button>
        </div>
      </form>
    </div>
  );
}
