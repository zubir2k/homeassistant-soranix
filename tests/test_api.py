"""Tests for Soranix API client and integration metadata standards."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import MagicMock

import aiohttp
import pytest

COMP_DIR = Path(__file__).resolve().parent.parent / "custom_components" / "soranix"

# Load api.py and const.py directly without requiring homeassistant core installed locally
const_spec = importlib.util.spec_from_file_location("soranix_const", COMP_DIR / "const.py")
const_mod = importlib.util.module_from_spec(const_spec)
sys.modules["custom_components.soranix.const"] = const_mod
const_spec.loader.exec_module(const_mod)

api_spec = importlib.util.spec_from_file_location("custom_components.soranix.api", COMP_DIR / "api.py")
api_mod = importlib.util.module_from_spec(api_spec)
api_spec.loader.exec_module(api_mod)

SoranixApiClient = api_mod.SoranixApiClient
SoranixAuthError = api_mod.SoranixAuthError
SoranixConnectionError = api_mod.SoranixConnectionError


class FakeResponse:
    """Minimal async context manager mocking aiohttp.ClientResponse."""

    def __init__(self, status: int, data: dict) -> None:
        self.status = status
        self._data = data

    async def json(self, content_type=None) -> dict:
        return self._data

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


def make_client(status: int = 200, data: dict | None = None, exc: Exception | None = None):
    """Create a SoranixApiClient with a mocked aiohttp.ClientSession."""
    session = MagicMock(spec=aiohttp.ClientSession)
    if exc:
        session.request.side_effect = exc
    else:
        session.request.return_value = FakeResponse(status, data or {"ok": True})
    return SoranixApiClient(session, "192.168.0.179", 8889, "test-token"), session


@pytest.mark.asyncio
async def test_get_status_and_auth_header() -> None:
    """Verify GET /api/v1/status sends Bearer token and parses JSON."""
    payload = {"state": "playing", "volume": 45, "track": {"title": "Test"}}
    client, session = make_client(200, payload)
    res = await client.async_get_status()
    assert res == payload
    call = session.request.call_args
    assert call.args[0] == "GET"
    assert call.args[1] == "http://192.168.0.179:8889/api/v1/status"
    assert call.kwargs["headers"]["Authorization"] == "Bearer test-token"


@pytest.mark.asyncio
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


@pytest.mark.asyncio
async def test_auth_and_connection_errors() -> None:
    """Verify 401/403 raises SoranixAuthError and network failure raises SoranixConnectionError."""
    client, _ = make_client(401, {"error": "unauthorized"})
    with pytest.raises(SoranixAuthError):
        await client.async_get_status()

    client, _ = make_client(exc=aiohttp.ClientError("refused"))
    with pytest.raises(SoranixConnectionError):
        await client.async_get_status()


def test_manifest_hassfest_order_and_version_sync() -> None:
    """Verify manifest.json follows hassfest key order and matches const.py VERSION."""
    manifest = json.loads((COMP_DIR / "manifest.json").read_text(encoding="utf-8"))
    keys = list(manifest.keys())
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])
    assert manifest["version"] == const_mod.VERSION


def test_brand_images_strict() -> None:
    """Verify brand/ contains only the 8 allowed raster PNG files."""
    expected = {
        "icon.png",
        "icon@2x.png",
        "logo.png",
        "logo@2x.png",
        "dark_icon.png",
        "dark_icon@2x.png",
        "dark_logo.png",
        "dark_logo@2x.png",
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
    e = keys(json.loads((COMP_DIR / "translations" / "en.json").read_text(encoding="utf-8")))
    ms = keys(json.loads((COMP_DIR / "translations" / "ms.json").read_text(encoding="utf-8")))
    assert s == e == ms
