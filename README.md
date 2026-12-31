<div align="center">

<img src="docs/assets/readme-banner.png" alt="Clearcote for Hermes Agent: a stealth browser for your Hermes agent, next to Clyde the chameleon" width="100%" />

# Clearcote browser for Hermes Agent

**A stealth browser for your Hermes agent.**

[![Hermes Agent](https://img.shields.io/badge/Hermes_Agent-0.23.6%2B-12b9ad?style=flat-square&labelColor=0d0f14&color=12b9ad)](#requirements)
[![License](https://img.shields.io/badge/license-MIT-12b9ad?style=flat-square&labelColor=0d0f14&color=12b9ad)](LICENSE)
[![Discord](https://img.shields.io/badge/Discord-join-12b9ad?logo=discord&logoColor=white&style=flat-square&labelColor=0d0f14&color=12b9ad)](https://discord.gg/WxvCjAnXZm)

[Website](https://www.clearcotelabs.com/?utm_source=hermes-plugin&utm_medium=readme&utm_content=hero-nav) · [Docs](https://www.clearcotelabs.com/docs?utm_source=hermes-plugin&utm_medium=readme&utm_content=hero-nav) · [Pricing](https://www.clearcotelabs.com/pricing?utm_source=hermes-plugin&utm_medium=readme&utm_content=hero-nav) · [Discord](https://discord.gg/WxvCjAnXZm)

</div>

<img src="docs/assets/how-it-helps.gif" alt="Clearcote is picked as the browser in the agent's settings. The agent's tools stay the same, and every session gets a browser with its own identity." width="100%" />

Run Hermes's built-in browser tools on [Clearcote](https://www.clearcotelabs.com/?utm_source=hermes-plugin&utm_medium=readme): a stealth Chromium
with fingerprint personas built into the engine. Each Hermes browser session gets its own local
Clearcote browser with a fresh, consistent persona (canvas, WebGL, fonts, screen, timezone), so
sites see a normal Chrome instead of an automated one.

Hermes keeps its own tools (navigate, click, type, snapshot, screenshot); this plugin only supplies
the browser they drive, over a loopback CDP connection.

## Requirements

- Hermes Agent 0.23.6 or newer (tested on 1.0.2).
- The `clearcote` Python package, 0.74 or newer: Hermes installs it with the plugin.
- Linux, macOS or Windows. In Docker the browser runs without Chromium's sandbox (see below).

## Install

```bash
hermes plugins install clearcotelabs/hermes-browser-clearcote
hermes plugins enable browser-clearcote
```

Then pick **Clearcote** under Browser Automation in `hermes tools`, or set it in `config.yaml`:

```yaml
browser:
  cloud_provider: clearcote
```

The first session downloads the Clearcote browser for your OS (one time, about 150 MB), so it takes
longer than the ones after it.

## Settings

All optional. Set them with `hermes tools`, `hermes plugins config browser-clearcote`, or in the
profile's `.env`.

| Setting | What it does |
|---|---|
| `CLEARCOTE_LICENSE_KEY` | Clearcote Pro licence key. Without it the free engine runs. |
| `CLEARCOTE_PROXY` | Proxy URL for the browser, e.g. `http://user:pass@host:port` or `socks5://host:port`. Timezone, locale and geolocation then follow the proxy's exit IP. |
| `CLEARCOTE_PLATFORM` | Persona OS: `windows`, `macos` or `linux`. |
| `CLEARCOTE_HEADED` | `1` shows the browser window instead of running headless. |
| `CLEARCOTE_PROFILE_DIR` | A persistent profile folder, so logins survive between sessions. One session at a time per folder. |

## What this plugin does on your machine

- **Starts a local browser process** for every Hermes browser session and stops it when Hermes
  closes the session. The CDP port listens on 127.0.0.1 only.
- **The browser does not get Hermes's environment.** It starts with only the variables a browser
  needs (system paths, home and temp folders, display, locale, fonts), so provider API keys and
  other secrets in Hermes's environment never reach it.
- **The licence key comes from this profile only.** Without `CLEARCOTE_LICENSE_KEY` in the
  profile's settings the free engine runs; the SDK does not fall back to a key elsewhere on the
  machine (another environment variable, `~/.clearcote/license.key`).
- **Chromium sandbox:** in Docker, as root, or on a Linux host with unprivileged user namespaces
  switched off, the browser starts with `--no-sandbox`, as Hermes's own Chromium launcher does
  there. Everywhere else the sandbox stays on.
- **Network calls made by the Clearcote SDK**, not by the plugin itself:
  - downloads the browser build from GitHub or clearcotelabs.com on first use and when a new build
    ships, and checks its SHA-256 before running it;
  - looks up the browser's public exit IP (api.ipify.org or icanhazip.com, through the proxy when
    one is set) and matches timezone, language and location to it with an offline GeoIP database,
    downloaded once (about 52 MB) from github.com/daijro/geoip-all-in-one;
  - with a Pro licence key: checks the key at lease.clearcotelabs.com and fetches the signed
    fingerprint persona from persona.clearcotelabs.com.
- **Credentials:** the licence key and proxy are read through Hermes's secret scope
  (`get_secret`) and passed to the SDK in memory. The plugin stores nothing and removes them from
  any error message it shows. The plugin sends no telemetry; the Pro licence check above includes
  the SDK and browser version.

The websites you visit see the browser's traffic from your IP, or from the proxy if you set one.

## Development

```bash
pip install -e /path/to/hermes-agent pytest clearcote
cd hermes-browser-clearcote && PYTHONPATH=. pytest -q
hermes plugins validate . --install-deps
```

## More from Clearcote

<img src="docs/assets/clyde.svg" alt="Clyde, the Clearcote chameleon" width="120" align="right" />

| | |
|---|---|
| [Clearcote Browser](https://github.com/clearcotelabs/clearcote-browser) | The browser itself, with SDKs for Python, Node.js and .NET |
| [Profile Manager](https://github.com/clearcotelabs/clearcote-profile-manager) | Create, organize and launch browser profiles from a desktop app |
| [Jet](https://github.com/clearcotelabs/clearcote-jet) | An agent that does a task on a website for you |
| [Profiles](https://github.com/clearcotelabs/clearcote-profiles) | Ready-to-use device profiles from real machines |
| [Tracker](https://github.com/clearcotelabs/clearcote-tracker) | Which websites work in the Clearcote browser |

[Website](https://www.clearcotelabs.com/?utm_source=hermes-plugin&utm_medium=readme&utm_content=more) · [Docs](https://www.clearcotelabs.com/docs?utm_source=hermes-plugin&utm_medium=readme&utm_content=more) · [Pricing](https://www.clearcotelabs.com/pricing?utm_source=hermes-plugin&utm_medium=readme&utm_content=more) · [Discord](https://discord.gg/WxvCjAnXZm)

## License

MIT
