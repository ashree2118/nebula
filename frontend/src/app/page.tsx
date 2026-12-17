import { ArrowRight, FileSearch, Gauge, Layers, MailCheck, ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";
import { RedirectIfSignedIn } from "@/components/RedirectIfSignedIn";
import { Button } from "@/components/ui/button";

const steps = [
  { icon: Layers, title: "Describe a campaign", text: "Who you want to reach, and what you offer." },
  { icon: FileSearch, title: "The agent researches", text: "It plans searches, finds prospects and gathers cited evidence, live on screen." },
  { icon: Gauge, title: "Scored with reasons", text: "Each prospect gets a fit score, a confidence level, and a clear why-now." },
  { icon: MailCheck, title: "You approve every email", text: "Drafts wait in a queue. Nebula never sends anything." },
];

const guardrails = [
  "If evidence is thin, it says so and writes no draft instead of inventing personalization.",
  "Every claim in a draft must cite evidence the agent actually found, and a second model checks it.",
  "Web content is treated as untrusted, so a page cannot give the agent instructions.",
  "Step limits, rate limits and a daily token cap keep runs bounded.",
];

export default function Landing() {
  return (
    <div className="mx-auto max-w-5xl px-5 pb-20 pt-8 sm:px-8">
      <RedirectIfSignedIn />
      <header className="flex items-center justify-between">
        <span className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <span className="grid size-8 place-items-center rounded-xl bg-primary text-primary-foreground">
            <Sparkles className="size-4" />
          </span>
          Nebula
        </span>
        <Button asChild variant="outline" className="rounded-full">
          <Link href="/login">Open the demo</Link>
        </Button>
      </header>

      <section className="py-16 text-center sm:py-24">
        <p className="mx-auto mb-4 w-fit rounded-full border border-border bg-white px-3 py-1 text-xs font-medium text-muted-foreground">
          AI outreach research agent
        </p>
        <h1 className="mx-auto max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-6xl">
          Know why you&apos;re reaching out, before you write a word.
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-base text-muted-foreground sm:text-lg">
          Nebula finds prospects, researches each one with cited evidence, scores the fit, and drafts a personalized
          email. A human approves every message. If it can&apos;t find enough, it tells you instead of making things up.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Button asChild size="lg" className="rounded-full">
            <Link href="/login">
              Open the demo <ArrowRight />
            </Link>
          </Button>
        </div>
        <p className="mt-3 text-xs text-muted-foreground">No sign-up or password needed. The first load can take up to a minute while the server wakes.</p>
      </section>

      <section aria-labelledby="how" className="py-8">
        <h2 id="how" className="mb-5 text-center text-sm font-semibold uppercase tracking-wide text-muted-foreground">
          How it works
        </h2>
        <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {steps.map(({ icon: Icon, title, text }, i) => (
            <li key={title} className="rounded-2xl border border-border bg-white p-5 shadow-card">
              <span className="mb-3 grid size-9 place-items-center rounded-xl bg-accent text-accent-foreground">
                <Icon className="size-4.5" />
              </span>
              <p className="text-xs font-medium text-muted-foreground">Step {i + 1}</p>
              <h3 className="mt-0.5 font-semibold">{title}</h3>
              <p className="mt-1 text-sm text-muted-foreground">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="trust" className="mt-10 rounded-[24px] border border-border bg-white p-6 shadow-card sm:p-8">
        <h2 id="trust" className="flex items-center gap-2 text-xl font-semibold tracking-tight">
          <ShieldCheck className="size-5 text-success" /> Built so you can trust the output
        </h2>
        <ul className="mt-4 grid gap-3 text-sm text-muted-foreground sm:grid-cols-2">
          {guardrails.map((g) => (
            <li key={g} className="flex gap-2">
              <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-success" />
              {g}
            </li>
          ))}
        </ul>
      </section>

      <section className="mt-10 rounded-[24px] border border-dashed border-input bg-white/60 p-6 sm:p-8">
        <h2 className="text-xl font-semibold tracking-tight">Try it in two minutes</h2>
        <ol className="mt-3 list-inside list-decimal space-y-1.5 text-sm text-muted-foreground">
          <li>Open the demo, then open the sample campaign, or press &ldquo;Load sample data&rdquo; if the list is empty.</li>
          <li>Open a prospect to see the score, reasoning and cited evidence.</li>
          <li>Go to Approvals, review the sample draft, then approve it. Nothing is ever sent.</li>
          <li>Create your own campaign and press Run to watch the agent work live. You can stop it at any time.</li>
        </ol>
      </section>
    </div>
  );
}
