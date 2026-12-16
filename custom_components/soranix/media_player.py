"""Media player platform for Soranix."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import SoranixConfigEntry
from .const import DOMAIN
from .coordinator import SoranixCoordinator

REPEAT_MAP: dict[str, RepeatMode] = {
    "off": RepeatMode.OFF,
    "all": RepeatMode.ALL,
    "one": RepeatMode.ONE,
}
REVERSE_REPEAT_MAP: dict[RepeatMode, str] = {v: k for k, v in REPEAT_MAP.items()}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SoranixConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Soranix media player from a config entry."""
    async_add_entities([SoranixMediaPlayer(entry.runtime_data, entry)])


class SoranixMediaPlayer(CoordinatorEntity[SoranixCoordinator], MediaPlayerEntity):
    """Representation of a Soranix desktop player."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_media_content_type = MediaType.MUSIC
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.SEEK
        | MediaPlayerEntityFeature.SHUFFLE_SET
        | MediaPlayerEntityFeature.REPEAT_SET
    )
    _unrecorded_attributes = frozenset({"service", "track_uri"})

    def __init__(
        self, coordinator: SoranixCoordinator, entry: SoranixConfigEntry
    ) -> None:
        """Initialize the Soranix media player."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_player"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Soranix ({coordinator.client.host})",
            manufacturer="Soranix",
            model="Desktop Player",
            sw_version=coordinator.data.get("version") if coordinator.data else None,
        )
        self._position_updated_at: datetime | None = dt_util.utcnow()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self._position_updated_at = dt_util.utcnow()
        super()._handle_coordinator_update()

    @property
    def _status(self) -> dict[str, Any]:
        """Return the current coordinator status dict."""
        return self.coordinator.data or {}

    @property
    def _track(self) -> dict[str, Any]:
        """Return the active track metadata dict."""
        return self._status.get("track") or {}

    @property
    def state(self) -> MediaPlayerState:
        """Return the current playback state."""
        raw = self._status.get("state")
        if raw == "playing":
            return MediaPlayerState.PLAYING
        if raw == "paused":
            return MediaPlayerState.PAUSED
        if not self._status.get("ready", True):
            return MediaPlayerState.OFF
        return MediaPlayerState.IDLE

    @property
    def volume_level(self) -> float | None:
        """Return the volume level (0..1)."""
        vol = self._status.get("volume")
        return max(0.0, min(1.0, float(vol) / 100.0)) if vol is not None else None

    @property
    def media_title(self) -> str | None:
        """Return the title of the current track."""
        return self._track.get("title")

    @property
    def media_artist(self) -> str | None:
        """Return the artist(s) of the current track."""
        artists = self._track.get("artists") or []
        return ", ".join(str(a) for a in artists if a) or None

    @property
    def media_album_name(self) -> str | None:
        """Return the album name of the current track."""
        return self._track.get("album") or None

    @property
    def media_image_url(self) -> str | None:
        """Return the cover image URL of the current track."""
        cover = self._track.get("cover")
        return str(cover) if cover and str(cover).startswith(("http://", "https://")) else None

    @property
    def media_duration(self) -> int | None:
        """Return the duration of current track in seconds."""
        dur_ms = self._status.get("duration_ms")
        return int(dur_ms // 1000) if dur_ms and dur_ms > 0 else None

    @property
    def media_position(self) -> int | None:
        """Return the position of current track in seconds."""
        pos_ms = self._status.get("position_ms")
        return int(pos_ms // 1000) if pos_ms is not None and self._track else None

    @property
    def media_position_updated_at(self) -> datetime | None:
        """Return the timestamp of the last position update."""
        return self._position_updated_at if self._track else None

    @property
    def shuffle(self) -> bool | None:
        """Return whether shuffle is enabled."""
        return bool(self._status.get("shuffle")) if "shuffle" in self._status else None

    @property
    def repeat(self) -> RepeatMode | None:
        """Return the current repeat mode."""
        return REPEAT_MAP.get(str(self._status.get("repeat", "off")), RepeatMode.OFF)

    @property
    def source(self) -> str | None:
        """Return the active Soranix music service."""
        return self._status.get("service")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        attrs: dict[str, Any] = {}
        if svc := self._status.get("service"):
            attrs["service"] = svc
        if uri := self._track.get("uri"):
            attrs["track_uri"] = uri
        return attrs

    async def async_media_play(self) -> None:
        """Send play command."""
        await self.coordinator.client.async_command("play")
        await self.coordinator.async_request_refresh()

    async def async_media_pause(self) -> None:
        """Send pause command."""
        await self.coordinator.client.async_command("pause")
        await self.coordinator.async_request_refresh()

    async def async_media_stop(self) -> None:
        """Send stop command."""
        await self.coordinator.client.async_command("stop")
        await self.coordinator.async_request_refresh()

    async def async_media_next_track(self) -> None:
        """Send next track command."""
        await self.coordinator.client.async_command("next")
        await self.coordinator.async_request_refresh()

    async def async_media_previous_track(self) -> None:
        """Send previous track command."""
        await self.coordinator.client.async_command("prev")
        await self.coordinator.async_request_refresh()

    async def async_set_volume_level(self, volume: float) -> None:
        """Set volume level (0..1)."""
        await self.coordinator.client.async_set_volume(round(volume * 100))
        await self.coordinator.async_request_refresh()

    async def async_media_seek(self, position: float) -> None:
        """Seek to position in seconds."""
        await self.coordinator.client.async_seek(round(position * 1000))
        await self.coordinator.async_request_refresh()

    async def async_set_shuffle(self, shuffle: bool) -> None:
        """Enable or disable shuffle."""
        await self.coordinator.client.async_set_shuffle(shuffle)
        await self.coordinator.async_request_refresh()

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        """Set repeat mode."""
        await self.coordinator.client.async_set_repeat(
            REVERSE_REPEAT_MAP.get(repeat, "off")
        )
        await self.coordinator.async_request_refresh()
