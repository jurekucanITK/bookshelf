import logging
import time
from collections.abc import Callable

import anyio
import httpx

from bookshelf_mcp.config import Settings
from bookshelf_mcp.errors import BookshelfError, translate_firebase

logger = logging.getLogger(__name__)

SIGN_IN_URL = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword"
REFRESH_URL = "https://securetoken.googleapis.com/v1/token"
EXPIRY_MARGIN = 60


class FirebaseAuth:
    def __init__(
        self,
        settings: Settings,
        http: httpx.AsyncClient,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._settings = settings
        self._http = http
        self._clock = clock
        self._lock = anyio.Lock()
        self._id_token: str | None = None
        self._refresh_token: str | None = None
        self._expires_at = 0.0

    async def token(self, force_refresh: bool = False) -> str:
        missing = self._settings.missing()
        if missing:
            raise BookshelfError(
                f"BookShelf MCP is not configured: missing {', '.join(missing)}"
            )
        async with self._lock:
            if not force_refresh and self._id_token and self._clock() < self._expires_at:
                return self._id_token
            if self._refresh_token:
                try:
                    await self._refresh()
                    return self._id_token
                except BookshelfError:
                    logger.info("Token refresh failed, signing in again")
            await self._sign_in()
            return self._id_token

    async def _sign_in(self) -> None:
        body = await self._post(
            SIGN_IN_URL,
            json={
                "email": self._settings.agent_email,
                "password": self._settings.agent_password,
                "returnSecureToken": True,
            },
        )
        self._store(body.get("idToken"), body.get("refreshToken"), body.get("expiresIn"))

    async def _refresh(self) -> None:
        body = await self._post(
            REFRESH_URL,
            data={"grant_type": "refresh_token", "refresh_token": self._refresh_token},
        )
        self._store(body.get("id_token"), body.get("refresh_token"), body.get("expires_in"))

    def _store(self, id_token: object, refresh_token: object, expires_in: object) -> None:
        if not isinstance(id_token, str) or not id_token:
            raise BookshelfError("Agent login failed: Firebase returned no token.")
        self._id_token = id_token
        if isinstance(refresh_token, str) and refresh_token:
            self._refresh_token = refresh_token
        try:
            lifetime = int(expires_in)
        except (TypeError, ValueError):
            lifetime = 3600
        self._expires_at = self._clock() + lifetime - EXPIRY_MARGIN

    async def _post(self, url: str, **kwargs) -> dict:
        headers = {"X-Goog-Api-Key": self._settings.firebase_api_key}
        try:
            response = await self._http.post(url, headers=headers, **kwargs)
        except httpx.TransportError:
            raise BookshelfError("Firebase Authentication is not reachable.") from None
        try:
            body = response.json()
        except ValueError:
            body = None
        if response.is_error or not isinstance(body, dict):
            raise BookshelfError(translate_firebase(body))
        return body
