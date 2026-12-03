"""Headless tests for the packaging / self-update code (no window is opened)."""
import hashlib
import http.server
import json
import threading
from pathlib import Path

import pytest

import screen_time_hud as app

PORT = 18799


# ── helpers ────────────────────────────────────────────────────────────────
class FakeGitHub:
    """Serves one 'latest release' whose files are given as {name: bytes}."""

    def __init__(self, tag, files):
        self.tag, self.files = tag, files
        outer = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path == "/repos/test/repo/releases/latest":
                    body = json.dumps({
                        "tag_name": outer.tag, "html_url": "https://github.com/test/repo/releases", "body": "notes",
                        "assets": [{"name": n, "size": len(b), "browser_download_url": f"http://127.0.0.1:{PORT}/dl/{n}"}
                                   for n, b in outer.files.items()]}).encode()
                elif self.path.startswith("/dl/") and self.path[4:] in outer.files:
                    body = outer.files[self.path[4:]]
                else:
                    self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers()
                    return
                self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
                self.wfile.write(body)

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


def release_files(payload, good=True):
    sha = hashlib.sha256(payload).hexdigest() if good else "0" * 64
    return {"ScreenTimeHUD.exe": payload, "ScreenTimeHUD.exe.sha256": f"{sha}  ScreenTimeHUD.exe\n".encode()}


@pytest.fixture
def frozen_app(tmp_path, monkeypatch):
    """Pretend to be a packaged exe living in tmp_path."""
    exe = tmp_path / "ScreenTimeHUD.exe"
    exe.write_bytes(b"MZ-old-version")
    monkeypatch.setattr(app, "FROZEN", True)
    monkeypatch.setattr(app.sys, "executable", str(exe))
    monkeypatch.setattr(app, "APP_VERSION", "7.0.0")
    monkeypatch.setattr(app, "spawn_self", lambda *a, **k: None)
    return exe


def run_check(updater):
    updater.check(download=True)
    for _ in range(200):
        if not updater.busy:
            break
        threading.Event().wait(0.05)
    return updater.status


# ── tests ──────────────────────────────────────────────────────────────────
def test_parse_version():
    assert app.parse_version("v7.0.1") == (7, 0, 1)
    assert app.parse_version("7.1") == (7, 1, 0)
    assert app.parse_version("7.0.0") < app.parse_version("7.0.10") < app.parse_version("7.1.0")
    assert app.parse_version("nightly") is None and app.parse_version("") is None


def test_data_home_is_isolated():
    assert "sthud_test_" in str(app.SCRIPT_DIR)          # STHUD_HOME from conftest, never the real data
    assert app.LOG_DIR.exists()


def test_url_allow_list(monkeypatch):
    assert app._url_ok("http://127.0.0.1:18799/dl/x")                       # the test API itself
    assert not app._url_ok("http://evil.example/x")
    monkeypatch.delenv("STHUD_UPDATE_API")
    assert app._url_ok("https://github.com/o/r/releases/download/v1/x.exe")
    assert app._url_ok("https://objects.githubusercontent.com/abc")
    assert not app._url_ok("http://github.com/x")                           # no plain http
    assert not app._url_ok("https://github.com.evil.example/x")
    assert not app._url_ok("file:///C:/Windows/notepad.exe")


def test_default_prefs_have_update_settings():
    assert app.DEFAULT_PREFS["auto_update"] is True


def test_download_verify_and_apply(frozen_app):
    new_payload = b"MZ" + b"new-version" * 1000
    gh = FakeGitHub("v7.0.1", release_files(new_payload))
    try:
        u = app.Updater(lambda s: None)
        assert run_check(u) == "ready", u.message
        assert u.latest["version"] == "7.0.1"
        assert u.pending()["version"] == "7.0.1"
        assert frozen_app.read_bytes() == b"MZ-old-version"                 # not touched until installed
        assert u.apply() is True
        assert frozen_app.read_bytes() == new_payload
        assert frozen_app.with_name("ScreenTimeHUD.exe.old").read_bytes() == b"MZ-old-version"
        assert u.pending() is None
    finally:
        gh.close()


def test_bad_checksum_is_rejected(frozen_app):
    gh = FakeGitHub("v7.0.1", release_files(b"MZ-tampered", good=False))
    try:
        u = app.Updater(lambda s: None)
        assert run_check(u) == "error"
        assert "checksum" in u.message
        assert u.pending() is None
        assert not frozen_app.with_name("ScreenTimeHUD.exe.new").exists()
    finally:
        gh.close()


def test_non_exe_download_is_rejected(frozen_app):
    gh = FakeGitHub("v7.0.1", release_files(b"<html>not a program</html>"))
    try:
        u = app.Updater(lambda s: None)
        assert run_check(u) == "error"
        assert u.pending() is None
    finally:
        gh.close()


def test_same_or_older_release_is_ignored(frozen_app):
    for tag in ("v7.0.0", "v6.9.9"):
        gh = FakeGitHub(tag, release_files(b"MZ-x"))
        try:
            u = app.Updater(lambda s: None)
            assert run_check(u) == "uptodate"
            assert u.pending() is None
        finally:
            gh.close()


def test_staged_file_tampered_after_download_is_discarded(frozen_app):
    gh = FakeGitHub("v7.0.1", release_files(b"MZ" + b"x" * 5000))
    try:
        u = app.Updater(lambda s: None)
        assert run_check(u) == "ready"
        new = frozen_app.with_name("ScreenTimeHUD.exe.new")
        data = bytearray(new.read_bytes())
        data[100] ^= 0xFF                                                   # same size, different content
        new.write_bytes(bytes(data))
        assert u.apply() is False
        assert frozen_app.read_bytes() == b"MZ-old-version"
    finally:
        gh.close()


def test_running_from_source_never_downloads(monkeypatch):
    monkeypatch.setattr(app, "FROZEN", False)
    gh = FakeGitHub("v99.0.0", release_files(b"MZ-x"))
    try:
        u = app.Updater(lambda s: None)
        assert run_check(u) == "available"
        assert u.pending() is None
    finally:
        gh.close()


def test_rate_limit_fallback_uses_plain_web_urls(monkeypatch):
    class Resp:
        def geturl(self):
            return "https://github.com/o/r/releases/tag/v7.2.0"

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(app, "_http_open", lambda url, *a, **k: Resp())
    rel = app.Updater._latest_via_redirect("o/r")
    assert rel["tag_name"] == "v7.2.0"
    urls = {a["name"]: a["browser_download_url"] for a in rel["assets"]}
    assert urls["ScreenTimeHUD.exe"] == "https://github.com/o/r/releases/download/v7.2.0/ScreenTimeHUD.exe"
    assert urls["ScreenTimeHUD.exe.sha256"].endswith("/ScreenTimeHUD.exe.sha256")


def test_every_clock_style_is_complete():
    cats = {k for k, _ in app.STYLE_CATS}
    for key in app.CLOCK_STYLES:
        assert key in app.STYLE_DIMS, key
        assert key in app.STYLE_DESC, key
        assert app.STYLE_CAT.get(key) in cats, key
        assert callable(getattr(app.ScreenTimeHUD, "_draw_" + key, None)), key
