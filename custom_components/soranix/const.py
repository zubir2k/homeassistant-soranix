"""Constants for the Soranix integration."""

from __future__ import annotations

DOMAIN = "soranix"
VERSION = "0.2.4"

DEFAULT_PORT = 8889
DEFAULT_SCAN_INTERVAL = 5
REQUEST_TIMEOUT = 8

GITHUB_LATEST_RELEASE_URL = (
    "https://api.github.com/repos/mixooo/Soranix/releases/latest"
)
UPDATE_CHECK_INTERVAL_HOURS = 6

SERVICE_NAMES: dict[str, str] = {
    "spotify": "Spotify",
    "ytm": "YouTube Music",
    "sc": "SoundCloud",
    "pd": "Pandora",
    "rb": "Radio",
    "ti": "TuneIn",
    "px": "Plex",
    "nd": "Navidrome",
    "jf": "Jellyfin",
    "lf": "Local player",
    "ym": "Yandex Music",
}

SERVICE_ICONS: dict[str, str] = {
    "spotify": "mdi:spotify",
    "ytm": "mdi:youtube",
    "sc": "mdi:soundcloud",
    "pd": "mdi:pandora",
    "rb": "mdi:radio",
    "ti": "mdi:radio",
    "px": "mdi:plex",
    "nd": "mdi:music-circle",
    "jf": "mdi:music-circle",
    "lf": "mdi:folder-music",
    "ym": "mdi:music",
}
