"""Async HTTP client for Soranix Local API."""

from __future__ import annotations

from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT


class SoranixError(Exception):
    """Base exception for Soranix API errors."""


class SoranixConnectionError(SoranixError):
    """Raised when Soranix cannot be reached."""


class SoranixAuthError(SoranixError):
    """Raised when the Soranix Bearer token or host check fails."""


def normalize_host(host: str) -> str:
    """Normalize user-supplied host/IP by stripping scheme and trailing slashes."""
    cleaned = host.strip()
    for prefix in ("http://", "https://"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :]
            break
    return cleaned.rstrip("/")


class SoranixApiClient:
    """Client for communicating with Soranix Local API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        token: str,
    ) -> None:
        """Initialize the Soranix API client."""
        self._session = session
        self._host = normalize_host(host)
        self._port = port
        self._token = token.strip()
        host_part = (
            f"[{self._host}]"
            if ":" in self._host and not self._host.startswith("[")
            else self._host
        )
        self._base_url = f"http://{host_part}:{self._port}/api/v1"

    @property
    def host(self) -> str:
        """Return the configured host."""
        return self._host

    @property
    def port(self) -> int:
        """Return the configured port."""
        return self._port

    async def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send an authenticated request to the Soranix Local API."""
        url = f"{self._base_url}/{path.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/json",
        }
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        try:
            async with self._session.request(
                method,
                url,
                headers=headers,
                json=payload,
                timeout=timeout,
            ) as resp:
                if resp.status in (401, 403):
                    raise SoranixAuthError(f"Authentication failed ({resp.status})")
                try:
                    data = await resp.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError) as err:
                    if resp.status >= 400:
                        raise SoranixError(f"HTTP {resp.status}") from err
                    raise SoranixError(
                        f"Invalid JSON response from Soranix (HTTP {resp.status})"
                    ) from err

                if resp.status >= 400:
                    msg = (
                        data.get("error", f"HTTP {resp.status}")
                        if isinstance(data, dict)
                        else f"HTTP {resp.status}"
                    )
                    raise SoranixError(str(msg))

                if not isinstance(data, dict):
                    raise SoranixError(
                        f"Unexpected response payload from Soranix (HTTP {resp.status})"
                    )
                return data
        except (aiohttp.ClientError, TimeoutError) as err:
            raise SoranixConnectionError(
                f"Cannot reach Soranix at {url}: {err}"
            ) from err

    async def async_get_status(self) -> dict[str, Any]:
        """Fetch the current player status."""
        return await self._request("GET", "status")

    async def async_command(self, command: str) -> dict[str, Any]:
        """Send a button command (play, pause, toggle, stop, next, prev)."""
        return await self._request("POST", command)

    async def async_set_volume(self, volume_pct: int) -> dict[str, Any]:
        """Set player volume (0-100)."""
        clamped = max(0, min(100, int(volume_pct)))
        return await self._request("POST", "volume", {"volume": clamped})

    async def async_seek(self, position_ms: int) -> dict[str, Any]:
        """Seek to a position in milliseconds."""
        return await self._request(
            "POST", "seek", {"position_ms": max(0, int(position_ms))}
        )

    async def async_set_shuffle(self, shuffle: bool) -> dict[str, Any]:
        """Set shuffle state."""
        return await self._request("POST", "shuffle", {"shuffle": bool(shuffle)})

    async def async_set_repeat(self, repeat: str) -> dict[str, Any]:
        """Set repeat mode ('off', 'all', or 'one')."""
        return await self._request("POST", "repeat", {"repeat": repeat})

    async def async_get_cover(self) -> tuple[bytes | None, str | None]:
        """Fetch the current track's cover image bytes and content type."""
        url = f"{self._base_url}/cover"
        headers = {"Authorization": f"Bearer {self._token}"}
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        try:
            async with self._session.request(
                "GET", url, headers=headers, timeout=timeout
            ) as resp:
                if resp.status != 200:
                    return None, None
                content_type = resp.headers.get("Content-Type", "image/jpeg")
                return await resp.read(), content_type
        except (aiohttp.ClientError, TimeoutError):
            return None, None
