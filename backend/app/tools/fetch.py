import ipaddress
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel

MAX_DOWNLOAD_BYTES = 200_000
MAX_TEXT_CHARS = 8000
DENY_DOMAINS = ("linkedin.com", "facebook.com", "twitter.com", "x.com", "instagram.com")


class FetchResult(BaseModel):
    url: str
    text: str = ""
    truncated: bool = False
    error: str | None = None


def _resolve(host: str) -> list[str]:
    return [i[4][0] for i in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)]


def _is_denied(host: str) -> bool:
    return any(host == d or host.endswith("." + d) for d in DENY_DOMAINS)


def _is_private(ip: str) -> bool:
    a = ipaddress.ip_address(ip)
    return a.is_private or a.is_loopback or a.is_link_local or a.is_reserved or a.is_multicast


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.replace("\x00", "").strip())


def _check_url(url: str) -> str | None:
    p = urlparse(url)
    if p.scheme != "https" or not p.hostname:
        return "Only https URLs are allowed."
    host = p.hostname.lower()
    if _is_denied(host):
        return "This domain is not allowed."
    try:
        ips = [host] if _is_ip(host) else _resolve(host)
    except OSError:
        return "Could not resolve host."
    if not ips or any(_is_private(ip) for ip in ips):
        return "Host resolves to a private address."
    return None


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


async def fetch_page(url: str) -> FetchResult:
    err = _check_url(url)
    if err:
        return FetchResult(url=url, error=err)
    try:
        chunks: list[bytes] = []
        size = 0
        truncated = False
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            async with client.stream("GET", url) as resp:
                if resp.status_code != 200:
                    return FetchResult(url=url, error=f"HTTP {resp.status_code}")
                async for chunk in resp.aiter_bytes():
                    size += len(chunk)
                    chunks.append(chunk)
                    if size >= MAX_DOWNLOAD_BYTES:
                        truncated = True
                        break
        parser = _Text()
        parser.feed(b"".join(chunks).decode("utf-8", errors="ignore").replace("\x00", ""))
        text = " ".join(parser.parts)
        if len(text) > MAX_TEXT_CHARS:
            text, truncated = text[:MAX_TEXT_CHARS], True
        return FetchResult(url=url, text=text, truncated=truncated)
    except httpx.HTTPError as e:
        return FetchResult(url=url, error=f"Fetch failed: {type(e).__name__}")
