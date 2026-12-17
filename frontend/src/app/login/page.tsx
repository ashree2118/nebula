"use client";
import { Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError, login } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(password);
      router.replace("/campaigns");
    } catch (err) {
      setError(err instanceof ApiError ? (err.status === 401 ? "Wrong password." : err.message) : "Login failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="mx-auto mt-[12vh] w-full max-w-sm rounded-[28px] border-white/80 shadow-[0_8px_40px_rgb(20_23_28/0.08)]">
      <CardContent className="p-8">
        <span className="mb-5 grid size-11 place-items-center rounded-2xl bg-primary text-primary-foreground">
          <Sparkles className="size-5" />
        </span>
        <h1 className="text-2xl font-semibold tracking-tight">Welcome to Nebula</h1>
        <p className="mt-1 text-sm text-muted-foreground">Prospect intelligence with a human approving every message.</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="pw">Demo password</Label>
            <Input id="pw" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoFocus />
          </div>
          {error && <p className="text-sm text-destructive" role="alert">{error}</p>}
          <Button disabled={busy || !password} className="h-10 w-full rounded-full">
            {busy ? "Signing in…" : "Sign in"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
