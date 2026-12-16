"""Tests for Soranix API client and integration metadata standards."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import aiohttp
import pytest

from custom_components.soranix import const as const_mod
from custom_components.soranix.api import (
    SoranixApiClient,
    SoranixAuthError,
    SoranixConnectionError,
    SoranixError,
    normalize_host,
)

COMP_DIR = Path(__file__).resolve().parent.parent / "custom_components" / "soranix"


class FakeResponse:
    """Minimal async context manager mocking aiohttp.ClientResponse."""

    def __init__(
        self,
        status: int,
        data: object = None,
        json_exc: Exception | None = None,
        raw: bytes = b"",
        headers: dict | None = None,
    ) -> None:
        self.status = status
        self._data = data
        self._json_exc = json_exc
        self._raw = raw
        self.headers = headers or {}

    async def json(self, content_type=None):
        if self._json_exc is not None:
            raise self._json_exc
        return self._data

    async def read(self) -> bytes:
        return self._raw

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


def make_client(
    status: int = 200,
    data: object = None,
    exc: Exception | None = None,
    json_exc: Exception | None = None,
    host: str = "192.0.2.10",
):
    """Create a SoranixApiClient with a mocked aiohttp.ClientSession."""
    session = MagicMock(spec=aiohttp.ClientSession)
    if exc:
        session.request.side_effect = exc
    else:
        payload = {"ok": True} if data is None and json_exc is None else data
        session.request.return_value = FakeResponse(status, payload, json_exc=json_exc)
    return SoranixApiClient(session, host, 8889, "test-token"), session


def test_normalize_host_and_ipv6() -> None:
    """Verify scheme/slash stripping and IPv6 bracketing."""
    assert normalize_host("  http://192.0.2.10/ ") == "192.0.2.10"
    assert normalize_host("https://soranix.local///") == "soranix.local"

    client, _ = make_client(host="::1")
    assert client.host == "::1"
    assert client._base_url == "http://[::1]:8889/api/v1"


async def test_get_status_and_auth_header() -> None:
    """Verify GET /api/v1/status sends Bearer token and parses JSON."""
    payload = {"state": "playing", "volume": 45, "track": {"title": "Test"}}
    client, session = make_client(200, payload)
    res = await client.async_get_status()
    assert res == payload
    call = session.request.call_args
    assert call.args[0] == "GET"
    assert call.args[1] == "http://192.0.2.10:8889/api/v1/status"
    assert call.kwargs["headers"]["Authorization"] == "Bearer test-token"


async def test_commands_and_clamping() -> None:
    """Verify POST commands, volume clamping, seek, shuffle, and repeat."""
    client, session = make_client(200, {"ok": True})
    await client.async_command("play")
    assert session.request.call_args.args[1].endswith("/play")

    await client.async_set_volume(150)
    assert session.request.call_args.kwargs["json"] == {"volume": 100}

    await client.async_seek(-50)
    assert session.request.call_args.kwargs["json"] == {"position_ms": 0}

    await client.async_set_shuffle(True)
    assert session.request.call_args.kwargs["json"] == {"shuffle": True}

    await client.async_set_repeat("all")
    assert session.request.call_args.kwargs["json"] == {"repeat": "all"}


async def test_auth_connection_and_malformed_json_errors() -> None:
    """Verify auth, connection, HTTP error, and non-JSON responses raise typed errors."""
    client, _ = make_client(401, {"error": "unauthorized"})
    with pytest.raises(SoranixAuthError):
        await client.async_get_status()

    client, _ = make_client(exc=aiohttp.ClientError("refused"))
    with pytest.raises(SoranixConnectionError):
        await client.async_get_status()

    client, _ = make_client(502, json_exc=ValueError("not json"))
    with pytest.raises(SoranixError, match="HTTP 502"):
        await client.async_get_status()

    client, _ = make_client(200, json_exc=ValueError("broken json"))
    with pytest.raises(SoranixError, match="Invalid JSON"):
        await client.async_get_status()

    client, _ = make_client(200, data=["not", "a", "dict"])
    with pytest.raises(SoranixError, match="Unexpected response"):
        await client.async_get_status()


@pytest.mark.asyncio
async def test_get_cover_proxy() -> None:
    """Verify async_get_cover returns image bytes on 200 and None on 404."""
    session = MagicMock(spec=aiohttp.ClientSession)
    session.request.return_value = FakeResponse(200, {}, raw=b"PNGDATA", headers={"Content-Type": "image/png"})
    client = SoranixApiClient(session, "192.168.0.179", 8889, "test-token")
    data, ctype = await client.async_get_cover()
    assert data == b"PNGDATA"
    assert ctype == "image/png"

    session.request.return_value = FakeResponse(404, {})
    assert await client.async_get_cover() == (None, None)


def test_manifest_hassfest_order_and_version_sync() -> None:
    """Verify manifest.json follows hassfest key order and matches const.py VERSION."""
    manifest = json.loads((COMP_DIR / "manifest.json").read_text(encoding="utf-8"))
    keys = list(manifest.keys())
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])
    assert manifest["version"] == const_mod.VERSION
    assert manifest["quality_scale"] == "silver"


def test_brand_images_strict() -> None:
    """Verify brand/ contains only allowed raster PNG files."""
    expected = {
        "icon.png",
        "icon@2x.png",
        "logo.png",
        "logo@2x.png",
    }
    actual = {p.name for p in (COMP_DIR / "brand").iterdir()}
    assert actual == expected


def test_translation_parity() -> None:
    """Verify strings.json, en.json, and ms.json share identical key paths."""

    def keys(obj: dict, prefix: str = "") -> set[str]:
        out: set[str] = set()
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                out |= keys(v, p)
            else:
                out.add(p)
        return out

    s = keys(json.loads((COMP_DIR / "strings.json").read_text(encoding="utf-8")))
    e = keys(
        json.loads((COMP_DIR / "translations" / "en.json").read_text(encoding="utf-8"))
    )
    ms = keys(
        json.loads((COMP_DIR / "translations" / "ms.json").read_text(encoding="utf-8"))
    )
    assert s == e == ms
