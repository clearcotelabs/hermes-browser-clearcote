"""Lifecycle tests for the Clearcote provider, with the SDK replaced by a stub (no browser starts)."""

import sys
import types

import pytest

from agent.secret_scope import reset_secret_scope, set_secret_scope
import provider as provider_mod
from provider import ClearcoteBrowserProvider

_KEYS = ("CLEARCOTE_LICENSE_KEY", "CLEARCOTE_PROXY", "CLEARCOTE_PLATFORM", "CLEARCOTE_HEADED",
         "CLEARCOTE_PROFILE_DIR")


class _Server:
    def __init__(self, n):
        self.ws_url = f"ws://127.0.0.1:{9000 + n}/devtools/browser/abc{n}"
        self.closed = False

    def close(self):
        self.closed = True


@pytest.fixture
def sdk(monkeypatch):
    for key in _KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(provider_mod, "_needs_no_sandbox", lambda: False)
    calls = []

    def serve(**options):
        calls.append(dict(options))
        if options.get("proxy", "").endswith("sandbox") and "args" not in options:
            raise RuntimeError("CDP endpoint did not come up")
        if options.get("proxy", "").endswith("fail"):
            raise RuntimeError(f"proxy {options['proxy']} refused; licence {options.get('license_key')}")
        server = _Server(len(calls))
        calls[-1]["server"] = server
        return server

    monkeypatch.setitem(sys.modules, "clearcote", types.SimpleNamespace(serve=serve))
    return calls


def test_free_session_lifecycle(sdk):
    provider = ClearcoteBrowserProvider()
    assert provider.is_available()
    assert provider.name == "clearcote"
    assert provider.get_setup_schema()["env_vars"][0]["key"] == "CLEARCOTE_LICENSE_KEY"

    session = provider.create_session("task1")
    assert sdk[0] == {"headless": True, "quiet": True, "inherit_env": False, "license_fallback": False,
                      "server": sdk[0]["server"]}
    assert session["cdp_url"] == "ws://127.0.0.1:9001/devtools/browser/abc1"
    assert session["bb_session_id"].startswith("clearcote-")
    assert session["features"] == {"clearcote": True, "pro": False, "proxy": False}

    assert provider.close_session(session["bb_session_id"])
    assert sdk[0]["server"].closed
    assert not provider.close_session(session["bb_session_id"])  # already closed
    provider.emergency_cleanup(session["bb_session_id"])  # must not raise


def test_settings_reach_the_sdk(sdk, monkeypatch):
    monkeypatch.setenv("CLEARCOTE_LICENSE_KEY", "cc_live_secret")
    monkeypatch.setenv("CLEARCOTE_PROXY", "http://user:pw1234@proxy.example:8080")
    monkeypatch.setenv("CLEARCOTE_PLATFORM", "Windows")
    monkeypatch.setenv("CLEARCOTE_HEADED", "1")
    monkeypatch.setenv("CLEARCOTE_PROFILE_DIR", "/tmp/cc-profile")
    session = ClearcoteBrowserProvider().create_session("t")
    opts = sdk[0]
    assert opts["license_key"] == "cc_live_secret"
    assert opts["proxy"] == "http://user:pw1234@proxy.example:8080" and opts["geoip"] is True
    assert opts["platform"] == "windows" and opts["headless"] is False
    assert opts["user_data_dir"] == "/tmp/cc-profile"
    assert session["features"] == {"clearcote": True, "pro": True, "proxy": True}


def test_no_licence_in_the_profile_means_the_free_engine(sdk):
    # No key from the profile: the SDK is told not to look for one elsewhere (environment, ~/.clearcote).
    session = ClearcoteBrowserProvider().create_session("t")
    assert "license_key" not in sdk[0] and sdk[0]["license_fallback"] is False
    assert session["features"]["pro"] is False


def test_the_browser_never_inherits_the_environment(sdk, monkeypatch):
    monkeypatch.setenv("CLEARCOTE_PROXY", "http://user:pw1234@proxy.example:8080")
    ClearcoteBrowserProvider().create_session("t")
    assert sdk[0]["inherit_env"] is False


def test_profile_scope_wins(sdk, monkeypatch):
    monkeypatch.setenv("CLEARCOTE_PLATFORM", "linux")
    token = set_secret_scope({"CLEARCOTE_PLATFORM": "macos"})
    try:
        ClearcoteBrowserProvider().create_session("t")
    finally:
        reset_secret_scope(token)
    assert sdk[0]["platform"] == "macos"


@pytest.mark.parametrize("key,value", [("CLEARCOTE_PLATFORM", "android"), ("CLEARCOTE_PROXY", "host:8080")])
def test_bad_settings_raise_value_error(sdk, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError):
        ClearcoteBrowserProvider().create_session("t")
    assert sdk == []


def test_launch_error_hides_secrets(sdk, monkeypatch):
    monkeypatch.setenv("CLEARCOTE_LICENSE_KEY", "cc_live_secret")
    monkeypatch.setenv("CLEARCOTE_PROXY", "http://user:pw1234@proxy.example:fail")
    with pytest.raises(RuntimeError) as err:
        ClearcoteBrowserProvider().create_session("t")
    text = str(err.value)
    assert "cc_live_secret" not in text and "pw1234" not in text and "[REDACTED]" in text


def test_sandbox_flag_where_needed(sdk, monkeypatch):
    monkeypatch.setattr(provider_mod, "_needs_no_sandbox", lambda: True)
    ClearcoteBrowserProvider().create_session("t")
    assert sdk[0]["args"] == ["--no-sandbox"]


def test_linux_retries_once_without_sandbox(sdk, monkeypatch):
    monkeypatch.setattr(provider_mod.sys, "platform", "linux")
    monkeypatch.setenv("CLEARCOTE_PROXY", "http://proxy.example:sandbox")
    session = ClearcoteBrowserProvider().create_session("t")
    assert len(sdk) == 2 and "args" not in sdk[0] and sdk[1]["args"] == ["--no-sandbox"]
    assert session["cdp_url"].endswith("abc2")


def test_other_os_does_not_retry(sdk, monkeypatch):
    monkeypatch.setattr(provider_mod.sys, "platform", "win32")
    monkeypatch.setenv("CLEARCOTE_PROXY", "http://proxy.example:sandbox")
    with pytest.raises(RuntimeError):
        ClearcoteBrowserProvider().create_session("t")
    assert len(sdk) == 1


def test_unavailable_without_sdk(monkeypatch):
    monkeypatch.setitem(sys.modules, "clearcote", None)  # import now raises ImportError
    assert not ClearcoteBrowserProvider().is_available()
