import functools

from app.config import get_settings

_enabled = False


def init_langfuse() -> bool:
    """Enable Langfuse tracing when keys are configured. No-op otherwise."""
    global _enabled
    s = get_settings()
    _enabled = bool(s.langfuse_public_key and s.langfuse_secret_key)
    if _enabled:
        import os

        os.environ.setdefault("LANGFUSE_PUBLIC_KEY", s.langfuse_public_key)
        os.environ.setdefault("LANGFUSE_SECRET_KEY", s.langfuse_secret_key)
        os.environ.setdefault("LANGFUSE_HOST", s.langfuse_host)
    return _enabled


def is_enabled() -> bool:
    return _enabled


def traced(name: str):
    """Wrap an async function in a Langfuse span when tracing is enabled."""

    def deco(fn):
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            if not _enabled:
                return await fn(*args, **kwargs)
            from langfuse.decorators import observe

            return await observe(name=name)(fn)(*args, **kwargs)

        return wrapper

    return deco


def flush() -> None:
    if _enabled:
        from langfuse import Langfuse

        Langfuse().flush()
