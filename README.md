# Nebula

Research-first outreach preparation. Nebula discovers prospects, researches them with cited evidence, scores how well they fit a campaign, and drafts a personalized email. **A human reviews and approves every message. Nebula never contacts anyone.**

Built for the Nebula9.ai Full Stack GenAI Intern assignment.

> Outreach isn't a copywriting problem, it's a research and decision problem. For every prospect Nebula answers: *why selected, what evidence, why now, what to focus on, how confident.* If it can't find enough reliable information it says so instead of inventing personalization.

- **Sample data:** a new visitor sees a landing page; after opening the demo the empty campaign list offers "Load sample data" (a recorded run plus one hand-written sample draft, labelled in the code as sample content, not agent output).
- **Live app:** https://nebula-eight-mauve.vercel.app (no sign-up or password; the first load can take up to a minute while the free-tier backend wakes)
- **Backend API:** https://nebula-h8cy.onrender.com (`/api/health`)
- **Source:** https://github.com/ashree2118/nebula
- **Demo video:** https://drive.google.com/file/d/12ApyRNmuJxcBm98lyLku6BJo9Vxq3Q5_/view?usp=sharing

## What it does

1. **Campaign** – describe the audience (industries, roles, size, geography), what you offer, and who is sending.
2. **Run the agent** – a LangGraph agent plans searches, discovers candidates, checks whether they were already contacted, researches each one, qualifies them (score 0–100 + confidence + reasoning), and drafts an email that cites its evidence.
3. **Review** – research workspace shows evidence, reasoning and the draft. Edit, approve, reject, or ask for another draft. Every approve / mark-sent needs an explicit confirmation.
4. **Track** – approved/sent messages go into an activity log that also prevents duplicate outreach.

The run view streams every step and tool call live, and you can **Stop** a run at any time.

## Architecture

```
Browser (Next.js, TS, Tailwind) ── HTTPS + SSE, bearer token ──►  FastAPI (Render)
  campaigns · live run view ·                                     │
  research workspace ·                                            ├─ LangGraph agent
  approval queue · activity                                       │    plan → discover → [check_history → research
                                                                  │    → qualify → (retry research once) → draft]* 
                                                                  ├─ MCP client ──HTTP──► /mcp  (FastMCP server, same app)
                                                                  │                         web_search · fetch_page
                                                                  │                         seed_lookup · get_activity_history
                                                                  ├─ Groq (OpenAI-compatible API)
                                                                  ├─ Langfuse tracing
                                                                  └─ Postgres (Neon) / SQLite in tests
```

**Agent graph** (`backend/app/agent/`): each prospect goes through `check_history → research → qualify → draft`. `research` is a bounded tool-calling loop (the model decides which tools to call). If evidence is thin the graph loops back to `research` once, then gives up and marks the prospect `skipped_insufficient` – no draft is written.

**Tools via MCP** (`backend/app/mcp_server.py`, `mcp_client.py`): the research tools are served by a real MCP server (streamable HTTP, mounted in the FastAPI app at `/mcp`, protected by `X-API-Key`). The agent talks to them through an MCP client, validating arguments against each tool's JSON schema first.

**Live + seed data** (`backend/app/tools/`): `web_search` uses Tavily; on timeout / rate limit / empty results it falls back to a curated seed dataset (20 companies, 36 fictional prospects). Every piece of evidence is labeled `live` or `seed` in the UI, so a seed result is never passed off as real.

**Structured outputs**: Pydantic models for search plans, candidates, qualifications, drafts and judge verdicts (`schemas.py`). `llm.structured()` validates and retries once with the validation error fed back.

**Guardrails** (`guardrails.py`, `fetch.py`)
- Tool/web content is wrapped in `<untrusted_content>` tags, injection-style lines are stripped, the delimiter can't be forged, and the system prompt says tool content is data, never instructions.
- `fetch_page` is https-only, blocks social domains, resolves the host and rejects private/loopback IPs, caps download and text size.
- Drafts must cite evidence ids that exist; a second small-model "judge" pass checks every cited claim is supported by its snippet. One repair attempt, then `draft_failed`.
- With fewer than 2 evidence items a score is capped at 40 and flagged insufficient, regardless of what the model says.
- Step limits (6 tool calls per prospect, 40 per run), a per-hour run limit, and a daily token cap.
- LLM/tool failures: retried once, then a recoverable `error` event; other prospects continue.

**Observability**: Langfuse traces every LLM call (tokens, latency) via its OpenAI drop-in; no-op without keys. The run view also stores every event (`run_events`) so a past run can be replayed.

**Human in the loop**: approval is database state (`pending_review → approved → sent`, or `rejected`), enforced server-side (invalid transitions return 409). The UI asks for confirmation on approve, reject and mark-as-sent.

## Key decisions and trade-offs

| Decision | Alternatives considered | Why / trade-off |
|---|---|---|
| Next.js frontend + Python FastAPI/LangGraph backend | Single Next.js app with Vercel AI SDK | Python gives explicit graph orchestration and Pydantic structured outputs. Cost: two deployments and an OpenAPI-generated TS contract. |
| LangGraph | Hand-written loop, OpenAI Agents SDK | An explicit graph makes the research → qualify → retry control flow visible and testable. |
| MCP server mounted inside the backend | Separate MCP service; stdio subprocess | Real MCP over HTTP without a third free-tier deployment. Trade-off: it calls itself over loopback. |
| Browser calls the backend directly with a signed bearer token | Proxy through Next.js route handlers | Vercel serverless time limits would cut long SSE runs. Trade-off: CORS config and a public backend URL (hence token + rate/cost limits). |
| Approval as DB state, not a paused graph | LangGraph interrupt + checkpointer | Approvals happen minutes or days later; a paused graph on free-tier hosting would not survive restarts. |
| Seed fallback | Live only | A demo must not fail because a search API was slow. Labeled so it is honest. |
| Groq (gpt-oss) | Claude / OpenAI | Free tier, fast, OpenAI-compatible. Trade-off: smaller open models are weaker at tool calling and strict JSON, which is why every output is validated and retried. |
| `create_all` at startup, no migrations | Alembic | Speed for a 3-day build; fine for a demo, not for production. |

## Setup

Prerequisites: Python 3.12, Node 20+. Free accounts: [Groq](https://console.groq.com), [Tavily](https://tavily.com), [Langfuse](https://langfuse.com) (optional), [Neon](https://neon.tech) (production DB), Render and Vercel (deploy).

```bash
cp .env.example backend/.env        # fill in GROQ_API_KEY, TAVILY_API_KEY, secrets

# backend
cd backend
python -m venv .venv && .venv/Scripts/activate        # or source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
pytest                                                 # 115 tests, no network or keys needed

# frontend
cd ../frontend
cp .env.example .env.local                             # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install && npm run dev                             # http://localhost:3000
npm test
```

Without a `TAVILY_API_KEY` the app runs entirely on seed data. Without `GROQ_API_KEY` runs fail immediately with a clear error event.

When the backend API changes: regenerate the TS types with
`python -c "import json; from app.main import app; json.dump(app.openapi(), open('../frontend/openapi.json','w'))"` then `npm run gen:types` in `frontend/`.

### Deploy

- **Backend (Render):** new Web Service from this repo (`render.yaml` / Docker, root dir `backend`). Set `DATABASE_URL` (Neon, `postgresql+psycopg://...`), `TOKEN_SECRET`, `MCP_API_KEY`, `GROQ_API_KEY`, `TAVILY_API_KEY`, Langfuse keys, and `CORS_ORIGINS=https://<your-app>.vercel.app` (comma-separated; JSON list also works). `MCP_URL` is optional (defaults to loopback on `$PORT`).
- **Frontend (Vercel):** import the repo, root directory `frontend`, env `NEXT_PUBLIC_API_URL=https://<render-service>.onrender.com`.

**Before a demo:** hit `GET /api/health` to wake the free-tier backend, log in, press **Reset demo data** (`POST /api/admin/reset`) for a clean slate.

## Evals

`backend/evals/` – three checks against the real Groq models (uncited/unsupported claims, thin-evidence handling, prompt-injection page). Run with `RUN_EVALS=1 GROQ_API_KEY=… pytest evals`. LLM output varies; treat a failure as a signal, not flakiness to retry. They are separate from the 115 deterministic unit/integration tests.

## Known limitations

- **Free-tier Groq limits are tight:** 8,000 tokens/min and **100 requests/day per model**. A run uses roughly 15-25 requests, so a handful of runs exhaust the day's quota and later runs fail with a rate-limit error. Nebula paces under the per-minute cap and retries, but cannot get around the daily one; use a paid Groq tier for a public demo.
- Live mode finds companies and signals better than named individuals; a person is only named when a public source states their role. Seed prospects are fictional.
- `fetch_page` resolves DNS before connecting (no pinning), so a DNS-rebinding attack is theoretically possible; redirects are not followed.
- Rate limiting is in memory (single instance). One shared demo dataset, no per-user accounts. The password gate is switched off so the demo opens directly: anyone can use it, limited only by the per-IP run limit and the daily token cap, and anyone can press "Reset demo data". To turn the gate back on, set `REQUIRE_PASSWORD=true` and `APP_PASSWORD` on the backend; the login page then shows the password form automatically, with no frontend change.
- No Alembic migrations; schema is created at startup.
- Messages are never sent by Nebula – you copy and send them, then mark them sent.
- Only the most recent run per campaign can be reloaded in the UI.
- The LLM judge reduces but cannot eliminate unsupported claims; human review is the final control.
- Evals have not been run in CI.

## How AI tools were used

This project was built with **Claude Code** (Claude Sonnet) as a pair-programmer: I (the author) chose the problem and the architecture, and the assistant wrote most of the code from a written design and plan, test-first. Because the assignment is about judgment, here are real cases where generated code was wrong and had to be fixed, found by running things rather than reading them:

1. **MCP route was unreachable.** The generated code used `app.mount("/mcp", mcp_app)`. Unit tests with an in-memory MCP client passed, but a real HTTP call returned `307` then `404`: Starlette strips the mount prefix, so the inner `/mcp` route never matched. Fix: register an exact `Route("/mcp", endpoint=gate)` instead, and add a regression test that POSTs `initialize` through the real app.
2. **Library version drift.** `pip install mcp` pulled 2.x, where `FastMCP` no longer exists. Pinned `mcp>=1.2,<2`.
3. **MCP session manager can only run once.** A module-level server worked for one startup but would crash on the second (tests start the app repeatedly). Fix: build a fresh server per app startup (`build_mcp()`).
4. **Deploy-only bug.** The MCP client defaulted to `127.0.0.1:8000`, but Render assigns a different `PORT`. Fixed with a derived `mcp_endpoint` plus a test.
5. **Next.js production build failed** on dynamic routes (`usePathname` outside `<Suspense>`) even though dev worked; wrapped the nav and auth gate in Suspense.
6. **Infinite loop at the step limit.** An independent final review found that once the run hit its step cap, `research` returned early, `qualify` re-queued it, and the graph cycled until LangGraph's recursion limit. The earlier test only covered the cap being hit before discovery. Fix: count the skipped attempt and never retry past the cap, with a regression test. Writing a test for per-prospect error isolation then exposed a second bug (a `check_history` failure still routed to `research`).
7. **Groq-specific failures were not retried.** Groq rejects malformed JSON or tool calls with HTTP 400 (`json_validate_failed`, `tool_use_failed`), which the generic retry logic treated as fatal. Those two codes are now retried once.

## Repository layout

```
backend/app/        main, config, models, schemas, security, guardrails, llm, observability,
                    mcp_server, mcp_client, tools/, agent/ (state, nodes, graph, runner), routes/
backend/tests/      115 tests (fakes for the LLM and toolbox in tests/fakes.py)
backend/evals/      optional real-model evals
frontend/src/       app/ (pages), components/, lib/ (api, sse, runReducer, generated api-types)
docs/superpowers/   design doc and implementation plan
```
