![Soranix](custom_components/soranix/brand/logo.png)

[![GitHub Repo stars](https://raw.githubusercontent.com/zubir2k/homeassistant-soranix/badges/stars.svg)](https://github.com/zubir2k/homeassistant-soranix/stargazers)
[![hacs_badge](https://raw.githubusercontent.com/zubir2k/homeassistant-soranix/badges/hacs-default.svg)](https://github.com/hacs/default)
[![hacs_badge](https://raw.githubusercontent.com/zubir2k/homeassistant-soranix/badges/hacs-integration.svg)](https://github.com/hacs/integration)
[![Download Count](https://raw.githubusercontent.com/zubir2k/homeassistant-soranix/badges/installs.svg)](https://analytics.home-assistant.io/)
[![Buy](https://raw.githubusercontent.com/zubir2k/homeassistant-soranix/badges/belanja-coffee.svg)](https://zubirco.de/buymecoffee)
[![GitHub Release](https://raw.githubusercontent.com/zubir2k/homeassistant-soranix/badges/release.svg)](https://github.com/zubir2k/homeassistant-soranix/releases/)

> [!Note]
> Requires **Soranix 1.0.350 or newer** (with Local API LAN support) and **Home Assistant 2024.11 or newer**. On Home Assistant 2026.11+ it installs from **Settings > Marketplace**.

## Features
- Live playback state (`playing`, `paused`, `idle`), track title, artist, album, cover art, duration, and position.
- Full transport controls: **Play**, **Pause**, **Stop**, **Next**, **Previous**, **Seek**, **Volume**, **Shuffle**, and **Repeat**.
- Reports the active Soranix music service (`Spotify`, `YouTube Music`, `SoundCloud`, `Plex`, `Radio`, `Navidrome`, `Jellyfin`, `TuneIn`, `Pandora`, `Local player`) on `media_player` (`source`) and a dedicated diagnostic `sensor` with dynamic service icons.
- **Connectivity `binary_sensor`** (`on` / `off` even when `media_player` goes `unavailable`) and **`update` entity** for new Soranix releases.
- Bundled **Soranix Dashboard Card** (`custom:soranix-card`) with Winamp `.wsz` skin support, spectrum visualizer, and floating sound notes.
- Authenticated via Soranix's 256-bit Bearer token with automatic re-authentication and reconfigure flows if the token or IP changes.
- Config entry diagnostics with automatic redaction of host and token secrets.

## Installation

### With Marketplace / HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=zubir2k&repository=homeassistant-soranix&category=integration)

1. Open **Settings > Marketplace** (Home Assistant 2026.11+) or **HACS**, search for **Soranix**, and install it (or click the badge above; if it doesn't appear yet, add `https://github.com/zubir2k/homeassistant-soranix` as a custom repository of type **Integration** as a fallback).
2. Restart Home Assistant.

### Manual

1. Copy `custom_components/soranix` into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

## Setup
[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=soranix)

1. In Soranix, open **Settings (Ctrl+P) > Local API**:
   - Turn **On** Local API.
   - Turn on **Allow local network (for Home Assistant on another machine)**.
   - Copy the **Address** (IP) and **Token**.
2. In Home Assistant, go to **Settings > Devices & services > Add integration > Soranix**.
3. Enter the PC's IP address, port (`8889`), and the Bearer token.

## Dashboard Card
The **Soranix Card** (`custom:soranix-card`) is bundled and registered automatically — no manual Lovelace resource setup is needed.

1. Edit any dashboard and choose **Add card > Soranix Card**.
2. Pick your Soranix `media_player` entity and choose a skin:
   - **Soranix (default)**
   - **Winamp Classic (.wsz)**, **Classic Amber (.wsz)**, **Classic Cherry (.wsz)**, **Classic Emerald (.wsz)**
   - **Custom Winamp skin (.wsz URL)** (place `.wsz` files in `/config/www/skins/` and use `/local/skins/name.wsz`)

```yaml
type: custom:soranix-card
entity: media_player.soranix_192_168_1_50
skin: wsz
accent: auto
animation: true
show_cover: false
```

## Example Automation
```yaml
alias: Pause Soranix when leaving home
triggers:
  - trigger: state
    entity_id: person.zubir
    from: "home"
actions:
  - action: media_player.media_pause
    target:
      entity_id: media_player.soranix_192_168_1_50
```

## 🗑️ Removal
1. Go to **Settings > Devices & services**, select **Soranix**, and choose **Delete**.
2. Open **Settings > Marketplace** (Home Assistant 2026.11+) or **HACS**, find **Soranix**, and select **Remove** (or delete `config/custom_components/soranix`).
3. Restart Home Assistant.

## 🎖️ Credits & Attribution
- Built for [Soranix](https://github.com/mixooo/Soranix) by mixooo.
- Bundled MIT-licensed Classic Winamp skins (`Classic`, `Classic Amber`, `Classic Cherry`, `Classic Emerald`) by Ted Steen and fdeox.

## 📢 Join us

<a href="https://home-assistant.my/projects.html">
  <picture>
    <source media="(prefers-color-scheme: dark)"
      srcset="https://home-assistant.my/badge/ha-malaysia-dark.png">
    <source media="(prefers-color-scheme: light)"
      srcset="https://home-assistant.my/badge/ha-malaysia.png">
    <img alt="Home Assistant Malaysia"
      src="https://home-assistant.my/badge/ha-malaysia.png" width="220">
  </picture>
</a>

- [Soranix Discord](https://discord.gg/NGJ5wzVEd5) for help, ideas and news.

## 📄 License
[MIT](LICENSE)
