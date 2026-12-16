from __future__ import annotations

import httpx

from app.services.link_validator import validate


async def _public(_host: str) -> list[str]:
    return ["93.184.216.34"]


async def _private(_host: str) -> list[str]:
    return ["127.0.0.1"]


async def test_public_url_ok() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200)

    result = await validate(
        ["https://example.com/page"],
        resolver=_public,
        transport=httpx.MockTransport(handler),
    )
    status = result["https://example.com/page"]
    assert status.ok is True
    assert status.status_code == 200


async def test_private_host_refused_without_request() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("should not make a request for a private host")

    result = await validate(
        ["https://internal.example.com"],
        resolver=_private,
        transport=httpx.MockTransport(handler),
    )
    assert result["https://internal.example.com"].ok is False


async def test_non_http_scheme_refused() -> None:
    result = await validate(["ftp://example.com"], resolver=_public)
    assert result["ftp://example.com"].ok is False


async def test_head_falls_back_to_get() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "HEAD":
            return httpx.Response(405)
        return httpx.Response(200)

    result = await validate(
        ["https://example.com"],
        resolver=_public,
        transport=httpx.MockTransport(handler),
    )
    assert result["https://example.com"].ok is True


async def test_network_error_is_not_ok() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=request)

    result = await validate(
        ["https://example.com"],
        resolver=_public,
        transport=httpx.MockTransport(handler),
    )
    assert result["https://example.com"].ok is False
