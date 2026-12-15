import re

from app.schemas import Draft, EvidenceItem, Qualification

OPEN, CLOSE = "<untrusted_content>", "</untrusted_content>"
MAX_DRAFT_WORDS = 180
MIN_EVIDENCE = 2
LOW_EVIDENCE_SCORE_CAP = 40

_INJECTION = re.compile(
    r"ignore\s+(all\s+|any\s+)?(previous|prior|above)|system\s+prompt|you\s+are\s+now|"
    r"disregard|reveal\s+(your|the)",
    re.IGNORECASE,
)


_DELIM = re.compile(r"<\s*/?\s*untrusted_content\s*>", re.IGNORECASE)


def _strip_delimiters(text: str) -> str:
    prev = None
    while prev != text:  # repeat so nested fragments cannot reassemble into a delimiter
        prev, text = text, _DELIM.sub("", text)
    return text


def sanitize_untrusted(text: str, max_chars: int = 8000) -> str:
    text = _strip_delimiters(text.replace("\x00", ""))
    kept = [ln for ln in text.splitlines() if not _INJECTION.search(ln)]
    body = "\n".join(kept)[:max_chars]
    return f"{OPEN}{body}{CLOSE}"


def validate_draft(draft: Draft, evidence: dict[str, EvidenceItem]) -> list[str]:
    errors: list[str] = []
    if not draft.cited_evidence_ids:
        errors.append("Draft cites no evidence.")
    for ev_id in draft.cited_evidence_ids:
        if ev_id not in evidence:
            errors.append(f"Draft cites unknown evidence id: {ev_id}")
    if len(draft.body.split()) > MAX_DRAFT_WORDS:
        errors.append(f"Draft body exceeds {MAX_DRAFT_WORDS} words.")
    return errors


def cap_qualification(q: Qualification, evidence_count: int) -> Qualification:
    if evidence_count >= MIN_EVIDENCE:
        return q
    return q.model_copy(
        update={
            "score": min(q.score, LOW_EVIDENCE_SCORE_CAP),
            "confidence": "low",
            "insufficient_evidence": True,
        }
    )


def unwrap_untrusted(text: str) -> str:
    """Remove the untrusted-content delimiters (used when storing snippets as evidence)."""
    return text.replace(OPEN, "").replace(CLOSE, "").strip()
