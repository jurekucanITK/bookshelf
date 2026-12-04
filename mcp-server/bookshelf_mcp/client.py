import time
from collections.abc import Callable
from typing import Any

import httpx

from bookshelf_mcp.auth import FirebaseAuth
from bookshelf_mcp.config import Settings
from bookshelf_mcp.errors import BookshelfError, connection_error, translate

TIMEOUT = 30.0


class BookshelfClient:
    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.settings = settings
        self._http = httpx.AsyncClient(transport=transport, timeout=TIMEOUT)
        self.auth = FirebaseAuth(settings, self._http, clock)

    async def request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        if params is not None:
            params = {key: value for key, value in params.items() if value is not None}
        response = await self._send(method, path, json, params, await self.auth.token())
        if response.status_code == httpx.codes.UNAUTHORIZED:
            token = await self.auth.token(force_refresh=True)
            response = await self._send(method, path, json, params, token)

        if response.status_code == httpx.codes.NO_CONTENT:
            return None
        try:
            body = response.json()
        except ValueError:
            body = None
        if response.is_error:
            raise BookshelfError(translate(response.status_code, body, response.reason_phrase))
        return body

    async def _send(
        self,
        method: str,
        path: str,
        json: Any,
        params: dict[str, Any] | None,
        token: str,
    ) -> httpx.Response:
        try:
            return await self._http.request(
                method,
                self.settings.api_url + path,
                json=json,
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.TransportError:
            raise BookshelfError(connection_error(self.settings.api_url)) from None

    async def aclose(self) -> None:
        await self._http.aclose()
