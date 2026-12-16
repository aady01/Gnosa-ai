from __future__ import annotations

import asyncio
import ipaddress
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

Resolver = Callable[[str], Awaitable[list[str]]]


@dataclass(frozen=True)
class LinkStatus:
    ok: bool
    status_code: int | None


async def default_resolver(host: str) -> list[str]:
    loop = asyncio.get_running_loop()
    infos = await loop.getaddrinfo(host, None)
    return [str(info[4][0]) for info in infos]


def _is_internal(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
        or addr.is_unspecified
    )


async def validate(
    urls: list[str],
    *,
    resolver: Resolver = default_resolver,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, LinkStatus]:
    results: dict[str, LinkStatus] = {}
    unique = list(dict.fromkeys(urls))
    semaphore = asyncio.Semaphore(10)

    async with httpx.AsyncClient(timeout=5.0, follow_redirects=True, transport=transport) as client:

        async def check(url: str) -> LinkStatus:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                return LinkStatus(False, None)
            try:
                addresses = await resolver(parsed.hostname)
            except Exception:
                return LinkStatus(False, None)
            if not addresses or any(_is_internal(a) for a in addresses):
                return LinkStatus(False, None)
            async with semaphore:
                try:
                    response = await client.head(url)
                    code = response.status_code
                    if code >= 400:
                        response = await client.get(url)
                        code = response.status_code
                    return LinkStatus(200 <= code < 400, code)
                except httpx.HTTPError:
                    return LinkStatus(False, None)

        for url, status in zip(
            unique, await asyncio.gather(*(check(u) for u in unique)), strict=True
        ):
            results[url] = status
    return results
