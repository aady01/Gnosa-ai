from __future__ import annotations

import json

from app.core.errors import AppError, app_error_handler


async def test_error_envelope() -> None:
    response = await app_error_handler(None, AppError("not_found", "Nope", 404))  # type: ignore[arg-type]
    assert response.status_code == 404
    body = json.loads(response.body)
    assert body == {"error": {"code": "not_found", "message": "Nope"}}
