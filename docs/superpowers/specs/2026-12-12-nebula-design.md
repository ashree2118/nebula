# Nebula — Design

AI-powered prospect intelligence and outreach preparation. Built for the Nebula9.ai Full Stack GenAI Intern assignment. Deadline: 15 Dec 2026, 10:00 PM IST.

## Intent

Outreach is a research and decision problem, not a copywriting problem. Nebula helps a BD team find the right people, understand why they are worth contacting and why now, and prepare personalized messages. A human reviews and approves every message. Nebula never contacts anyone on its own.

For every suggested prospect Nebula answers: why selected, what evidence, why now, what the message should focus on, how confident. If evidence is insufficient it says so and does not invent personalization.

## Hard requirements (from the assignment)

- Public GitHub repo with `.env.example`, no secrets.
- Live public deployment that works without local setup.
- README: overview and setup, architecture, key decisions with alternatives and trade-offs, known limitations, AI-tool usage including at least one example of AI-generated code that was fixed.
- 2–5 min demo video with face cam.
- Agent with tool calling, input/output validation, and a step limit.
- MCP: expose tools through an MCP server or connect to one.
- Orchestration framework (or justified custom loop).
- Structured outputs validated with Pydantic/Zod.
- Observability: LLM calls, tool runs, tokens, latency.
- Guardrails: prompt-injection protection, output validation, graceful failure handling.
- Frontend: React/Next.js + TypeScript, streaming with stop, visible agent steps and tool calls, human-in-the-loop approval, loading/error/retry states.
- Excluded: text-to-SQL, chat-with-PDF, generic chat UI, single-prompt tools.

## Goals

- A working end-to-end flow: campaign → discover → research → qualify → draft → approve → track.
- Evidence-backed scoring with explicit confidence and an "insufficient evidence" outcome.
- Transparent agent execution in the UI.
- A demo that cannot fail on camera (seed fallback).
- Everything explainable and defensible by the author in a live technical discussion.

## Non-goals

- Sending messages automatically. Approved messages are copied or marked sent manually. No email/LinkedIn integration in v1.
- Scraping LinkedIn or any site whose terms forbid it.
- Multi-user auth and roles. Single admin; a simple shared-password gate is acceptable.
- Multi-agent orchestration, cross-session memory, model routing. Mentioned in the README as considered and out of scope.
- Full CRM features.

## Anti-goals (failure even if it technically works)

- Fabricated facts in drafts or evidence.
- A pipeline that is just one prompt wrapped in a UI.
- A demo that breaks because a search API was slow or rate-limited.
- Scope so wide that the core flow is shallow.

## Approaches considered

- **A. Single Next.js app (TS, Vercel AI SDK).** (Approaches were presented with Claude as the model; the author later chose Groq.) One deploy, least schedule risk. Weaker on Python AI-ecosystem signal. Not chosen.
- **B. Next.js frontend + Python FastAPI/LangGraph backend. CHOSEN by the author.** Explicit graph orchestration, Pydantic structured outputs, strong fit for the assignment's named frameworks. Cost: two deployments, CORS, a typed API contract between them, higher schedule risk.
- **C. Hand-written agent loop.** Maximum control, easiest to narrate, but must be justified and rebuilds streaming/tool plumbing. Not chosen.

## Architecture (author chose B; the rest are the designer's calls, marked)

```
Next.js (TS) on Vercel  ──HTTPS + SSE──►  FastAPI on Render/Railway
  campaigns, workspace,                     LangGraph agent
  approval queue, activity                  ├─ MCP client ─► Nebula MCP server (research tools)
                                            ├─ Pydantic models (structured outputs)
                                            ├─ guardrails
                                            └─ Langfuse tracing
                                          Postgres (Neon)
```

Designer's calls:

- **LLM (author's decision):** Groq (OpenAI-compatible API, free tier, tool calling). Stronger model (e.g. `llama-3.3-70b-versatile`) for qualification and drafting; small fast model (e.g. `llama-3.1-8b-instant`) for extraction and the draft-support judge. Model names live in env vars so they can change. Groq free-tier rate limits are a known risk: retry with backoff, and keep prompts small. The author has no keys yet; `.env.example` ships with placeholders and the README lists the free accounts to create (Groq, Tavily, Langfuse, Neon, Vercel, Render).
- **Orchestration:** LangGraph. Graph nodes: `plan → discover → research → qualify → draft`, with a conditional edge back to `research` when evidence is insufficient (bounded retries). Global step limit enforced in graph state.
- **MCP:** A Nebula MCP server (Python, FastMCP) is mounted inside the FastAPI app (streamable HTTP, e.g. `/mcp`) and exposes the research tools. The LangGraph agent consumes them through an MCP client. No third deployment.

### Calls made by the designer after the builder check (not yet confirmed by the author unless noted)

- **Campaign shape:** target description, structured criteria (industry, size, roles, geography), plus an offering/value proposition and sender name (needed for drafts).
- **Live data:** live mode finds companies and signals (hiring, launches, funding). A person is named only when a public source states their role (press release, About page, news), cited as evidence. No emails, phone numbers, or personal profiles collected. Seed prospects are fictional people at a mix of real and fictional companies. *(Proposed to the author; no explicit answer yet.)*
- **Live vs seed:** both run through the same agent/tool loop. `seed_lookup` is a normal tool and the fallback. Each result is labeled `live` or `seed` in the UI.
- **Run model:** one run per campaign (discover, then research/qualify/draft per prospect). The run ends once drafts exist. Approval is a database state, not a paused graph, so there is no LangGraph interrupt or checkpointer. "Request another draft" starts a short new run for that prospect.
- **Shared demo:** reviewers share one dataset behind a shared password (given in the README), with a daily cost cap and a "reset demo data" button.
- **Drafts:** email, about 120 words. Citation validation is structural (cited evidence ids exist) plus one small-model judge pass checking each cited claim is supported by its snippet.
- **Tools (behind MCP):**
  - `web_search` (Tavily, live)
  - `fetch_page` (company site/news, with size and domain limits)
  - `seed_lookup` (curated dataset of companies and public-figure-style prospects)
  - `get_activity_history` (dedupe: who has already been contacted)
- **Data source strategy:** live search is the default. On timeout, rate limit, or empty results, fall back to the seed dataset, and the UI labels each item `live` or `seed`. Seed data is clearly fictional or public-company based, never presented as real contact data.
- **Persistence:** Postgres. Tables: campaigns, prospects, evidence (source URL, snippet, retrieved_at, source_type live/seed), qualifications (score, confidence, reasoning, evidence ids), drafts (versions), approvals/activity events.
- **Streaming:** FastAPI SSE endpoint streams typed events (`step_started`, `tool_call`, `tool_result`, `token`, `needs_approval`, `error`, `done`). Client abort cancels the run server-side (Stop button).
- **Structured outputs:** Pydantic models for `CampaignCriteria`, `ProspectCandidate`, `EvidenceItem`, `Qualification` (score 0–100, confidence low/med/high, why_selected, why_now, evidence refs, message_focus, `insufficient_evidence` flag), `Draft`. TS types for the frontend generated from the OpenAPI schema.
- **Guardrails:**
  - Fetched web content is treated as untrusted data: wrapped in delimiters, stripped of instruction-like patterns, and the system prompt states that tool content is data only.
  - Output validation: every claim in a draft must reference an evidence id; a validator rejects drafts citing missing evidence. Qualifier cannot return a score above a cap when evidence count is below a threshold.
  - Tool failures and LLM errors are caught, retried with backoff once, then surfaced as a recoverable error event.
  - Domain allow/deny list and fetch size limits on `fetch_page`.
- **Observability:** Langfuse traces for every run: LLM calls, tool calls, token usage, latency. Trace link visible in the run view.
- **Human-in-the-loop:** The agent never sends. Qualified prospects with drafts land in the approval queue. Admin can edit, approve, reject, or request a new draft (with optional instruction). "Approve" makes the draft available to copy and mark as sent manually. Approval state lives in the database (see run model above).
- **Frontend screens (Next.js, TS, Tailwind + shadcn/ui):** Campaigns (create/list), Run view (live step timeline with tool calls and results, stop button), Prospect research workspace (evidence list, score, confidence, why now), Draft workspace (edit, regenerate), Approval queue, Activity log. Loading, error, and retry states on all async views. Generative UI: prospect cards and score/evidence tables rather than plain text.
- **Evals (small, optional but cheap):** A pytest suite with a handful of fixed prospects checking (a) no uncited claims in drafts, (b) insufficient-evidence prospects are flagged, (c) prompt-injection fixture page does not change agent behavior.
- **Access control:** Single shared-password gate on the frontend and an API key between frontend and backend, so the public backend cannot be freely used to burn LLM credits. Per-run cost cap and rate limit.

## Constraints

- Three days remain. Scope order if time is short: core pipeline and approval flow first, then MCP, guardrails, observability, then evals and polish. The seed fallback and a deployed skeleton come early.
- Free-tier hosting (Vercel, Render/Railway, Neon): cold starts must be handled with a loading state and a warm-up ping before the demo.
- The demo must work for reviewers without their own keys; the live deployment carries the keys.

## Left to the builder

- Exact prompts, scoring rubric weights, and thresholds.
- Seed dataset contents (size ~15–25 companies, ~30–40 prospects across 2–3 industries).
- UI styling details, component structure, repo layout (suggested monorepo: `frontend/`, `backend/`).
- Choice of Render vs Railway, and migration tooling.
