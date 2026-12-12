"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ErrorState } from "@/components/ErrorState";
import { apiFetch, ApiError, type CampaignIn, type CampaignOut } from "@/lib/api";

const list = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);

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

  const input = "w-full rounded border border-slate-300 bg-white px-3 py-2 text-sm";
  const label = "mb-1 block text-sm font-medium";
  return (
    <form onSubmit={submit} className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold">New campaign</h1>
      <div><label className={label} htmlFor="name">Campaign name</label>
        <input id="name" required className={input} value={f.name} onChange={set("name")} /></div>
      <div><label className={label} htmlFor="target">Who are you trying to reach, and why?</label>
        <textarea id="target" required rows={3} className={input} value={f.target} onChange={set("target")} /></div>
      <div className="grid gap-4 sm:grid-cols-2">
        <div><label className={label} htmlFor="ind">Industries (comma separated)</label>
          <input id="ind" className={input} value={f.industries} onChange={set("industries")} /></div>
        <div><label className={label} htmlFor="roles">Roles (comma separated)</label>
          <input id="roles" className={input} value={f.roles} onChange={set("roles")} /></div>
        <div><label className={label} htmlFor="size">Company size</label>
          <input id="size" className={input} value={f.size} onChange={set("size")} /></div>
        <div><label className={label} htmlFor="geo">Geography</label>
          <input id="geo" className={input} value={f.geography} onChange={set("geography")} /></div>
      </div>
      <div><label className={label} htmlFor="off">What do you offer?</label>
        <textarea id="off" required rows={3} className={input} value={f.offering} onChange={set("offering")} /></div>
      <div><label className={label} htmlFor="sender">Sender name</label>
        <input id="sender" required className={input} value={f.sender} onChange={set("sender")} /></div>
      {error && <ErrorState message={error} />}
      <button disabled={busy} className="rounded bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-700 disabled:opacity-50">
        {busy ? "Creating…" : "Create campaign"}
      </button>
    </form>
  );
}
