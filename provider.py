"""Clearcote as a Hermes browser provider.

Each Hermes browser session gets its own local Clearcote browser (a stealth Chromium build with
engine-level fingerprint personas), started through the Clearcote Python SDK's ``serve()``. Hermes
drives it over the loopback CDP WebSocket the SDK returns; nothing is sent to a cloud browser.

Settings (all optional, read per profile through Hermes's secret scope):

- ``CLEARCOTE_LICENSE_KEY``  Clearcote Pro licence key. Without it the free engine runs.
- ``CLEARCOTE_PROXY``        Proxy for the browser, e.g. ``http://user:pass@host:port`` or
                             ``socks5://host:port``. Timezone, locale and geolocation then follow the
                             proxy's exit IP.
- ``CLEARCOTE_PLATFORM``     Persona OS: ``windows``, ``macos`` or ``linux`` (default: the SDK's choice).
- ``CLEARCOTE_HEADED``       ``1`` to show a browser window instead of running headless.
- ``CLEARCOTE_PROFILE_DIR``  A persistent profile folder, so logins survive between sessions. Only one
                             session can use a folder at a time.
"""

from __future__ import annotations

import logging
import os
import sys
import threading
import uuid
from typing import Any, Dict, Optional

from agent.browser_provider import BrowserProvider
from agent.secret_scope import get_secret

logger = logging.getLogger(__name__)

_PLATFORMS = {"windows", "macos", "linux"}
_TRUE = {"1", "true", "yes", "on"}

# Session ID -> the SDK's Server handle. Module level so a re-instantiated provider can still close
# the browsers an earlier instance started.
_servers: dict[str, Any] = {}
_lock = threading.Lock()


def _needs_no_sandbox() -> bool:
    """True where Chromium's sandbox cannot start: Linux as root, in a container, or with unprivileged user
    namespaces switched off. The SDK's serve() only covers root, and Hermes's own image runs as a normal
    user inside Docker, where the sandbox helper aborts and the browser never opens its CDP port."""
    if not sys.platform.startswith("linux"):
        return False
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return True
    if os.path.exists("/.dockerenv") or os.path.exists("/run/.containerenv"):
        return True
    for path, off in (("/proc/sys/kernel/unprivileged_userns_clone", "0"),
                      ("/proc/sys/kernel/apparmor_restrict_unprivileged_userns", "1"),
                      ("/proc/sys/user/max_user_namespaces", "0")):
        try:
            with open(path, encoding="ascii") as fh:
                if fh.read().strip() == off:
                    return True
        except OSError:
            continue
    return False


def _setting(name: str) -> str:
    return (get_secret(name) or "").strip()


def _launch_options() -> dict[str, Any]:
    """``clearcote.serve()`` options from the active profile's settings. Raises ValueError on a bad value."""
    options: dict[str, Any] = {
        "headless": _setting("CLEARCOTE_HEADED").lower() not in _TRUE,
        "quiet": True,
        # The browser gets only the variables a browser needs (paths, home, temp, display, locale, fonts),
        # never Hermes's provider credentials or anything else in its environment.
        "inherit_env": False,
        # Only the key this profile resolves counts: the SDK must not fall back to CLEARCOTE_LICENSE_KEY in
        # the process environment, ~/.clearcote/license.key or an inherited run token.
        "license_fallback": False,
    }

    license_key = _setting("CLEARCOTE_LICENSE_KEY")
    if license_key:
        options["license_key"] = license_key

    proxy = _setting("CLEARCOTE_PROXY")
    if proxy:
        if "://" not in proxy:
            raise ValueError("CLEARCOTE_PROXY must be a URL such as http://user:pass@host:port.")
        options["proxy"] = proxy
        options["geoip"] = True  # timezone, locale and geolocation follow the proxy's exit IP

    platform = _setting("CLEARCOTE_PLATFORM").lower()
    if platform:
        if platform not in _PLATFORMS:
            raise ValueError("CLEARCOTE_PLATFORM must be windows, macos or linux.")
        options["platform"] = platform

    if _needs_no_sandbox():
        options["args"] = ["--no-sandbox"]

    profile_dir = _setting("CLEARCOTE_PROFILE_DIR")
    if profile_dir:
        options["user_data_dir"] = profile_dir
    return options


def _redact(text: str, options: dict[str, Any]) -> str:
    """Strip the licence key and proxy credentials from an SDK error before Hermes shows or logs it."""
    for value in (options.get("license_key"), options.get("proxy")):
        if value:
            text = text.replace(value, "[REDACTED]")
    proxy = options.get("proxy") or ""
    if "@" in proxy:  # the SDK may print the proxy in another form; drop any user:pass it carried
        creds = proxy.split("://", 1)[-1].rsplit("@", 1)[0]
        for part in {creds, *creds.split(":", 1)}:
            if len(part) >= 4:
                text = text.replace(part, "[REDACTED]")
    return text[:500]


def _stop(session_id: str) -> bool:
    with _lock:
        server = _servers.pop(session_id, None)
    if server is None:
        return False
    try:
        server.close()  # waits for the browser to exit and removes its temporary profile
        return True
    except Exception as exc:  # cleanup must never raise into Hermes's teardown loop
        logger.warning("Closing Clearcote session %s failed (%s)", session_id, type(exc).__name__)
        return False


class ClearcoteBrowserProvider(BrowserProvider):
    """Run Hermes browser sessions on local Clearcote browsers."""

    name = "clearcote"
    display_name = "Clearcote"

    def get_setup_schema(self) -> dict:
        return {
            "name": self.display_name,
            "badge": "free / pro",
            "tag": "Local stealth Chromium with fingerprint personas",
            "env_vars": [{
                "key": "CLEARCOTE_LICENSE_KEY",
                "prompt": "Clearcote Pro licence key (optional, leave empty for the free engine)",
                "url": "https://www.clearcotelabs.com",
            }],
        }

    def is_available(self) -> bool:
        try:
            import clearcote  # noqa: F401  (cheap: the binary is only fetched on the first launch)
        except ImportError:
            return False
        return True

    def create_session(self, task_id: str) -> Dict[str, object]:
        options = _launch_options()
        try:
            import clearcote
        except ImportError:
            raise RuntimeError("The clearcote package is not installed (pip install clearcote).") from None

        session_id = f"clearcote-{uuid.uuid4().hex[:12]}"
        logger.info("Starting Clearcote browser for %s (first run downloads the browser)", task_id)
        try:
            server = clearcote.serve(**options)
        except Exception as exc:
            if not sys.platform.startswith("linux") or "args" in options:
                raise RuntimeError(f"Clearcote failed to start: {_redact(str(exc), options)}") from None
            # A Linux host whose sandbox fails in a way the checks above missed: one retry without it.
            logger.warning("Clearcote did not start with Chromium's sandbox; retrying with --no-sandbox")
            options["args"] = ["--no-sandbox"]
            try:
                server = clearcote.serve(**options)
            except Exception as exc2:
                raise RuntimeError(f"Clearcote failed to start: {_redact(str(exc2), options)}") from None

        with _lock:
            _servers[session_id] = server
        logger.info("Started Clearcote session %s", session_id)
        return {
            "session_name": f"hermes_{task_id}_{session_id}",
            "bb_session_id": session_id,
            "cdp_url": server.ws_url,
            "features": {
                "clearcote": True,
                "pro": "license_key" in options,
                "proxy": "proxy" in options,
            },
        }

    def close_session(self, session_id: str) -> bool:
        return _stop(session_id)

    def emergency_cleanup(self, session_id: str) -> None:
        _stop(session_id)
