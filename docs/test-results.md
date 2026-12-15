# Test results

Recorded 2026-12-15 on the `feat/nebula-build` branch. Commands are run from the repo root.

## Automated suites

| Suite | Command | Result |
|---|---|---|
| Backend (pytest, fakes for LLM/tools, SQLite) | `cd backend && .venv/Scripts/python.exe -m pytest -q` | **106 passed** |
| Frontend (vitest + Testing Library) | `cd frontend && npx vitest run` | **14 passed** (3 files) |
| Frontend production build | `cd frontend && npm run build` | **succeeds** (11 static pages, TypeScript clean) |

What the backend tests cover: auth and token tampering; guardrails (prompt-injection stripping, delimiter forgery, draft citation validation, evidence cap); tools (Tavily live + fallback to seed, SSRF/private-IP/social-domain blocking, size limits); MCP server/client (tool listing, argument validation, API-key gate, real route reachable); LLM wrapper (structured-output retry, 429/Groq-400 retry, pacing, reasoning effort); agent nodes and graph (step limits, cancellation, zero-result runs, insufficient-evidence retry, contacted-prospect skip, injection stays inside the untrusted block, per-prospect error isolation); run endpoint (SSE order, persistence, stop/disconnect cancels and stops LLM calls, rate limit, token cap); REST routes and the approval state machine (edit-then-approve keeps edited text, no double-approve, redraft versions); config safety.

## Live end-to-end runs (real Groq + Tavily + MCP over HTTP, local SQLite)

Run with the real keys from `.env` against a local backend (not the production database).

| # | Date | Outcome | What it showed |
|---|---|---|---|
| 1 | 2026-12-15 | Failed at first LLM call | Groq returned 404: `llama-3.3-70b-versatile` and `llama-3.1-8b-instant` are no longer available to this account. Default models changed to `openai/gpt-oss-120b` / `openai/gpt-oss-20b`. |
| 2 | 2026-12-15 | Failed in discovery | My local server was on a port other than the default, so the backend could not reach its own MCP endpoint (`$PORT`). Test setup issue, not a code bug. |
| 3 | 2026-12-15 | Failed after 5 searches | Groq free tier is 8,000 tokens/min per model; 10-result tool payloads exhausted it (429s). Fixed with smaller payloads, a token-per-minute pacer, `retry-after` handling, up to 3 attempts, and `reasoning_effort=low`. |
| 4 | 2026-12-15 | **Completed** | Plan, discovery (live `web_search` + `seed_lookup`), history check, research (live Tavily), qualification. 9 tool calls, 8 agent steps, **15,306 tokens**, 30 events. The one prospect (a seed prospect) scored 80 / medium confidence but the model flagged `insufficient_evidence` (no "why now" signal found), so Nebula **wrote no draft** instead of inventing personalization. |

Also fixed because the live environment exposed it: the `DATABASE_URL` from `.env` used `postgresql://`, which would load the wrong driver; it is now normalised to `postgresql+psycopg://` (tested).

## Real-model evals (`backend/evals`, `RUN_EVALS=1`)

See the section appended below once the run finishes.

## Not verified yet

- The drafting path against the real model has not produced a draft in a live run (run 4 correctly declined). It is covered only by fakes until a run on real companies yields one.
- Connection to the Neon database, the Render and Vercel deployments, and CORS between them.
- A Langfuse trace appearing in the dashboard.
- A manual browser walk-through of the UI (login, run view, Stop, approval flow).
