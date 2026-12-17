"use client";
import { Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Spinner } from "@/components/Spinner";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError, login } from "@/lib/api";

/**
 * The demo opens without a password: we first try an empty-password sign-in and go straight in.
 * Only if the server answers 401 (REQUIRE_PASSWORD=true on the backend) do we show the password form,
 * so turning the gate back on needs no frontend change.
 */
type Phase = "checking" | "password" | "unreachable";

export default function LoginPage() {
  const router = useRouter();
  const [phase, setPhase] = useState<Phase>("checking");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const openDemo = useCallback(async () => {
    setPhase("checking");
    try {
      await login("");
      router.replace("/campaigns");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) setPhase("password");
      else {
        setError(err instanceof ApiError ? err.message : "Could not reach the server.");
        setPhase("unreachable");
      }
    }
  }, [router]);

  useEffect(() => {
    void openDemo();
  }, [openDemo]);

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

        {phase === "checking" && (
          <div className="mt-6">
            <Spinner label="Opening the demo…" />
            <p className="mt-2 text-xs text-muted-foreground">The first load can take up to a minute while the server wakes.</p>
          </div>
        )}

        {phase === "unreachable" && (
          <div className="mt-6 space-y-3" role="alert">
            <p className="text-sm text-destructive">{error ?? "Could not reach the server."}</p>
            <Button className="h-10 w-full rounded-full" onClick={() => void openDemo()}>
              Try again
            </Button>
          </div>
        )}

        {phase === "password" && (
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
        )}
      </CardContent>
    </Card>
  );
}
