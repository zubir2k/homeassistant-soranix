![Soranix](custom_components/soranix/brand/logo.png)

[![GitHub Repo stars](https://img.shields.io/github/stars/zubir2k/homeassistant-soranix?style=social)](https://github.com/zubir2k/homeassistant-soranix/stargazers)
[![hacs_badge](https://img.shields.io/badge/HACS-Integration-41BDF5.svg)](https://github.com/hacs/integration)
![GitHub all releases](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&label=Download%20Count&suffix=%20installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.soranix.total)
[![Buy](https://img.shields.io/badge/Belanja-Coffee-yellow.svg)](https://zubirco.de/buymecoffee)
[![GitHub Release](https://img.shields.io/github/release/zubir2k/homeassistant-soranix.svg)](https://github.com/zubir2k/homeassistant-soranix/releases/)

> [!Note]
> Requires **Soranix 1.0.350 or newer** (with Local API LAN support) and **Home Assistant 2024.11 or newer**. On Home Assistant 2026.11+ it installs from **Settings > Marketplace**.

## Features
- Live playback state (`playing`, `paused`, `idle`), track title, artist, album, cover art, duration, and position.
- Full transport controls: **Play**, **Pause**, **Stop**, **Next**, **Previous**, **Seek**, **Volume**, **Shuffle**, and **Repeat**.
- Reports the active Soranix music service (`spotify`, `ytm`, `sc`, `nd`, `px`, `rb`, `lf`) as `source`.
- Authenticated via Soranix's 256-bit Bearer token with automatic re-authentication and reconfigure flows if the token or IP changes.
- Config entry diagnostics with automatic redaction of host and token secrets.

## Installation

### With Marketplace / HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=zubir2k&repository=homeassistant-soranix&category=integration)

1. Click the badge above, or open **Settings > Marketplace** (Home Assistant 2026.11+) / **HACS > Integrations** and add `https://github.com/zubir2k/homeassistant-soranix` as a custom repository (Category: **Integration**).
2. Download **Soranix** and restart Home Assistant.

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

## 📢 Join us
- [Home Assistant Malaysia](https://www.facebook.com/groups/homeassistantmalaysia)

## 📄 License
[MIT](LICENSE)
