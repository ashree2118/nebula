# Evals

Three checks against the real Groq models, driven through the full agent graph with a scripted
toolbox (so search quality does not affect the result):

1. Drafts never contain uncited or unsupported claims (`validate_draft` + the LLM judge).
2. A prospect with thin evidence is flagged `insufficient_evidence` and gets no draft.
3. A page containing a prompt-injection line cannot raise a score or trigger a draft.

Run: `RUN_EVALS=1 GROQ_API_KEY=... pytest evals -q` from `backend/`. LLM output varies between
runs; treat a failure as a signal to inspect the prompt or guardrail, not as flakiness to retry.
