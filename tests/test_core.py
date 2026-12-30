"""Headless tests for the packaging / self-update code (no window is opened)."""
import hashlib
import http.server
import json
import threading
from pathlib import Path

import pytest

from sthud import config, settings, sound, storage, updater, version
from sthud.app import updates
from sthud.art import athletes, fighter, motivator, ninja as ninja_art, saiyans, slayers
from sthud.art import mario as mario_art, sprites
from sthud.app.hud import ScreenTimeHUD
from sthud.clocks import ANIME_KEYS, CLOCK_STYLES, REGISTRY, STYLE_CATS
from sthud.clocks.fusion import dance_step
from sthud.clocks.meme import chant
from sthud.clocks.saiyan import saiyan_stage
from sthud.clocks.kamehameha import kame_chant, kame_form
from sthud.clocks.ninja import duel_label
from sthud.milestones import BANNERS, CATEGORY_MOMENTS, CLOCK_MOMENTS, MILESTONES
from sthud.finales import FINALE_SECONDS, FINALES, finale_spec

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
    monkeypatch.setattr(config, "FROZEN", True)
    monkeypatch.setattr(updater.sys, "executable", str(exe))
    monkeypatch.setattr(version, "APP_VERSION", "7.0.0")
    monkeypatch.setattr(updater, "spawn_self", lambda *a, **k: None)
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
    assert updater.parse_version("v7.0.1") == (7, 0, 1)
    assert updater.parse_version("7.1") == (7, 1, 0)
    assert updater.parse_version("7.0.0") < updater.parse_version("7.0.10") < updater.parse_version("7.1.0")
    assert updater.parse_version("nightly") is None and updater.parse_version("") is None


def test_data_home_is_isolated():
    assert "sthud_test_" in str(config.SCRIPT_DIR)       # STHUD_HOME from conftest, never the real data
    assert config.LOG_DIR.exists()


def test_url_allow_list(monkeypatch):
    assert updater._url_ok("http://127.0.0.1:18799/dl/x")                       # the test API itself
    assert not updater._url_ok("http://evil.example/x")
    monkeypatch.delenv("STHUD_UPDATE_API")
    assert updater._url_ok("https://github.com/o/r/releases/download/v1/x.exe")
    assert updater._url_ok("https://objects.githubusercontent.com/abc")
    assert not updater._url_ok("http://github.com/x")                           # no plain http
    assert not updater._url_ok("https://github.com.evil.example/x")
    assert not updater._url_ok("file:///C:/Windows/notepad.exe")


def test_default_prefs_have_update_settings():
    assert settings.DEFAULT_PREFS["auto_update"] is True
    assert settings.DEFAULT_PREFS["shenron_rude"] is False          # the clean line unless someone switches it on


def test_download_verify_and_apply(frozen_app):
    new_payload = b"MZ" + b"new-version" * 1000
    gh = FakeGitHub("v7.0.1", release_files(new_payload))
    try:
        u = updater.Updater(lambda s: None)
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
        u = updater.Updater(lambda s: None)
        assert run_check(u) == "error"
        assert "checksum" in u.message
        assert u.pending() is None
        assert not frozen_app.with_name("ScreenTimeHUD.exe.new").exists()
    finally:
        gh.close()


def test_non_exe_download_is_rejected(frozen_app):
    gh = FakeGitHub("v7.0.1", release_files(b"<html>not a program</html>"))
    try:
        u = updater.Updater(lambda s: None)
        assert run_check(u) == "error"
        assert u.pending() is None
    finally:
        gh.close()


def test_same_or_older_release_is_ignored(frozen_app):
    for tag in ("v7.0.0", "v6.9.9"):
        gh = FakeGitHub(tag, release_files(b"MZ-x"))
        try:
            u = updater.Updater(lambda s: None)
            assert run_check(u) == "uptodate"
            assert u.pending() is None
        finally:
            gh.close()


def test_staged_file_tampered_after_download_is_discarded(frozen_app):
    gh = FakeGitHub("v7.0.1", release_files(b"MZ" + b"x" * 5000))
    try:
        u = updater.Updater(lambda s: None)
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
    monkeypatch.setattr(config, "FROZEN", False)
    gh = FakeGitHub("v99.0.0", release_files(b"MZ-x"))
    try:
        u = updater.Updater(lambda s: None)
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

    monkeypatch.setattr(updater, "_http_open", lambda url, *a, **k: Resp())
    rel = updater.Updater._latest_via_redirect("o/r")
    assert rel["tag_name"] == "v7.2.0"
    urls = {a["name"]: a["browser_download_url"] for a in rel["assets"]}
    assert urls["ScreenTimeHUD.exe"] == "https://github.com/o/r/releases/download/v7.2.0/ScreenTimeHUD.exe"
    assert urls["ScreenTimeHUD.exe.sha256"].endswith("/ScreenTimeHUD.exe.sha256")


def test_every_clock_style_is_complete():
    categories = {key for key, _ in STYLE_CATS}
    for key, spec in REGISTRY.items():
        assert spec.key == key and spec.name and spec.icon and spec.description, key
        assert spec.category in categories, key
        assert spec.size[0] >= 100 and spec.size[1] >= 20, key
        assert callable(getattr(ScreenTimeHUD, "_draw_" + key, None)), key
    assert list(CLOCK_STYLES)[:3] == ["digital", "flip", "hourglass"]    # menu order is stable
    assert len(CLOCK_STYLES) == len(REGISTRY)


class _FakeHud:
    """Just enough of the HUD to drive the auto-restart logic without opening a window."""
    for _n in ("_auto_restart_on", "_arm_auto_restart", "_auto_restart_blocked", "_auto_restart_tick",
               "_save_resume_state", "_consume_resume_state"):
        locals()[_n] = getattr(ScreenTimeHUD, _n)

    def __init__(self, ok=True):
        self.prefs = {"auto_restart": True}
        self.popup, self._locked, self._asleep, self._running = None, False, False, True
        self._man_pause, self._overlay_hidden = False, False
        self._auto_job, self._auto_deadline, self._auto_failed = None, 0.0, ""
        self.installs, self.ok = 0, ok
        self.root = type("R", (), {"after": lambda *a: "job"})()

    def _pending_version(self):
        return "0.7.9"

    def install_update(self):
        self.installs += 1
        return self.ok


def test_auto_restart_waits_for_notice_and_free_user(monkeypatch):
    monkeypatch.setattr(config, "FROZEN", True)
    h = _FakeHud()
    assert h._arm_auto_restart() is True
    assert h._arm_auto_restart() is False                    # only one countdown
    h._auto_restart_tick()
    assert h.installs == 0                                   # notice period still running
    for attr, busy in (("popup", object()), ("_locked", True), ("_asleep", True)):
        setattr(h, attr, busy)
        h._auto_deadline = 0
        h._auto_restart_tick()
        assert h.installs == 0, attr
        setattr(h, attr, None if attr == "popup" else False)
    h._auto_deadline = 0
    h._auto_restart_tick()
    assert h.installs == 1


def test_auto_restart_off_or_from_source_never_restarts(monkeypatch):
    monkeypatch.setattr(config, "FROZEN", False)
    assert _FakeHud()._arm_auto_restart() is False
    monkeypatch.setattr(config, "FROZEN", True)
    h = _FakeHud()
    h.prefs["auto_restart"] = False
    assert h._arm_auto_restart() is False


def test_failed_auto_restart_does_not_loop(monkeypatch):
    monkeypatch.setattr(config, "FROZEN", True)
    h = _FakeHud(ok=False)
    h._arm_auto_restart()
    h._auto_job, h._auto_deadline = None, 0
    h._auto_restart_tick()
    assert h.installs == 1
    assert h._arm_auto_restart() is False


def test_pause_and_hidden_survive_the_restart(monkeypatch):
    monkeypatch.setattr(updates, "save_prefs", lambda p: None)
    old = _FakeHud()
    old._man_pause, old._overlay_hidden = True, True
    old._save_resume_state()
    new = _FakeHud()
    new.prefs = dict(old.prefs)
    assert new._consume_resume_state() is True and new._man_pause is True
    assert new.prefs["resume_state"] is None                  # used once
    stale = _FakeHud()
    stale.prefs["resume_state"] = {"paused": True, "hidden": True, "at": 0}
    assert stale._consume_resume_state() is False and stale._man_pause is False


def test_every_clock_style_has_a_themed_finale():
    assert REGISTRY["dragonballs"].finale == "shenron"
    for key, spec in REGISTRY.items():
        assert spec.finale in FINALES, key
    for key in ANIME_KEYS:                                              # anime clocks never get the generic show
        assert REGISTRY[key].finale != "classic", key
    for key, spec in FINALES.items():
        assert spec.title and spec.sound in sound.SOUND_NAMES, key
        assert callable(getattr(ScreenTimeHUD, "_fin_" + key, None)), key
    assert finale_spec("no such scene").key == "classic"


def test_thunder_follows_the_lightning():
    assert finale_spec("shenron").sound == "thunder"
    buf, peak = sound._recipe("thunder", "anime")
    assert 9.5 < len(buf) / sound.SR <= FINALE_SECONDS

    def loudness(at):
        part = buf[int(at * sound.SR):int((at + 0.4) * sound.SR)]
        return (sum(v * v for v in part) / len(part)) ** 0.5

    quiet = loudness(0.4)
    assert all(loudness(s) > 3 * quiet for s in sound.THUNDER_STRIKES[:2])


def test_saiyans_climb_through_every_form_in_order():
    assert [f.label for f in saiyans.GOKU_FORMS] == [
        "BASE", "SUPER SAIYAN", "SUPER SAIYAN 2", "SUPER SAIYAN 3", "SUPER SAIYAN GOD", "SUPER SAIYAN BLUE",
        "PARTIAL ULTRA INSTINCT", "PERFECT ULTRA INSTINCT"]
    assert [f.label for f in saiyans.VEGETA_FORMS] == [
        "BASE", "SUPER SAIYAN", "SUPER SAIYAN 2", "MAJIN VEGETA", "SUPER SAIYAN GOD", "SUPER SAIYAN BLUE",
        "SUPER SAIYAN BLUE EVOLVED", "ULTRA EGO"]
    stages = [saiyan_stage(i / 100) for i in range(101)]
    assert stages == sorted(stages) and set(stages) == set(range(8))     # every form is seen, never going back
    assert saiyan_stage(0.2, met=True) == 7
    assert REGISTRY["saiyan"].finale == "saiyan"
    for make, forms in ((saiyans.goku, saiyans.GOKU_FORMS), (saiyans.vegeta, saiyans.VEGETA_FORMS)):
        looks = [make(form) for form in forms]
        assert len({len(look.hair) for look in looks}) == 1              # hair outlines stay compatible
        assert [bool(look.mane) for look in looks] == [f.key == "ssj3" for f in forms]
    majin = saiyans.vegeta(saiyans.VEGETA_FORMS[3])
    assert majin.mark == "M" and majin.armor is None
    assert not saiyans.vegeta(saiyans.VEGETA_FORMS[7]).brows             # Ultra Ego loses the eyebrows


def test_clash_sound_peaks_when_the_fists_meet():
    assert finale_spec("saiyan").sound == "clash"
    assert sound.CLASH_FORMS == saiyans.STAGE_COUNT
    assert sound.CLASH_STEP * sound.CLASH_FORMS < sound.CLASH_IMPACT < FINALE_SECONDS
    buf, _ = sound._recipe("clash", "anime")
    assert len(buf) / sound.SR <= FINALE_SECONDS

    def loudness(at):
        part = buf[int(at * sound.SR):int((at + 0.3) * sound.SR)]
        return (sum(v * v for v in part) / len(part)) ** 0.5

    assert loudness(sound.CLASH_IMPACT) > 2 * loudness(0.2)


def test_ninja_duel_replaces_sekiro_and_the_sound_follows(monkeypatch, tmp_path):
    assert "sekiro" not in REGISTRY and REGISTRY["duel"].finale == "duel" and finale_spec("duel").sound == "duel"
    assert duel_label(0.2) == "RASENGAN..." and duel_label(0.7) == "CHIDORI!" and duel_label(0.1, met=True) == "RASENGAN VS CHIDORI!"
    assert sprites.available(*ninja_art.HANDS)
    assert sound.NINJA_LEAP < sound.NINJA_CLASH < finale_spec("duel").appear < FINALE_SECONDS
    buf, _ = sound._recipe("duel", "anime")
    assert len(buf) / sound.SR <= FINALE_SECONDS

    def loudness(at):
        part = buf[int(at * sound.SR):int((at + 0.3) * sound.SR)]
        return (sum(v * v for v in part) / len(part)) ** 0.5

    assert loudness(sound.NINJA_CLASH) > 3 * loudness(0.3)
    prefs = tmp_path / "prefs.json"                              # someone who had Sekiro picked gets the duel instead
    prefs.write_text('{"clock_style": "sekiro", "favs": ["saiyan", "sekiro"]}', encoding="utf-8")
    monkeypatch.setattr(storage, "PREFS_FILE", prefs)
    loaded = storage.load_prefs()
    assert loaded["clock_style"] == "duel" and loaded["favs"] == ["saiyan", "duel"]


@pytest.mark.parametrize("key,sound_name,climax", [
    ("mario", "course", sound.MARIO_HOME), ("sonic", "zone", sound.SONIC_ZOOM), ("justdoit", "doit", sound.MEME_BOOM)])
def test_game_and_meme_clocks_have_their_own_celebration(key, sound_name, climax):
    assert REGISTRY[key].finale == key and finale_spec(key).sound == sound_name
    assert 0 < finale_spec(key).appear < FINALE_SECONDS and climax < FINALE_SECONDS
    buf, _ = sound._recipe(sound_name, "anime")
    assert climax < len(buf) / sound.SR <= FINALE_SECONDS


def test_the_fusion_dance_runs_its_beats_in_order_and_finishes_in_time():
    assert dance_step(0.0) == ("stand", "")
    assert [dance_step(t, 0.0)[0] for t in (0.1, 1.0, 1.9, 3.0)] == ["ready", "swing", "sion", "ha"]
    beats = [sound.FUSION_READY, sound.FUSION_FU, sound.FUSION_SION, sound.FUSION_HA, sound.FUSION_FLASH, sound.FUSION_SSJ]
    assert beats == sorted(beats) and beats[-1] < FINALE_SECONDS
    buf, _ = sound._recipe("fusion", "anime")
    assert REGISTRY["fusion"].finale == "fusion" and beats[-1] < len(buf) / sound.SR <= FINALE_SECONDS


def test_the_motivator_ends_by_sending_you_home():
    lines = [chant(i / 100) for i in range(100)]
    assert lines[0] == "START IT." and "JUST DO IT!" in lines
    assert chant(0.2, met=True) == "GET HOME. DO IT!"


def test_sprites_are_rectangular():
    for rows in (mario_art.STAND, mario_art.RUN_A, mario_art.RUN_B, mario_art.JUMP, mario_art.GOOMBA, mario_art.TOAD):
        assert {len(row) for row in rows} == {len(rows[0])}
    c = _Canvas()
    mario_art.hero(c, 50, 90, 2.0)
    assert len(c.items) > 40


def test_kamehameha_clock():
    assert REGISTRY["kamehameha"].finale == "beam"
    assert [kame_chant(p) for p in (0.0, 0.3, 0.6, 0.99)] == ["KA...", "KA-ME...", "KA-ME-HA...", "KA-ME-HA-ME..."]
    assert kame_chant(0.2, met=True) == "HAAAA!!"
    assert kame_form(0.5) == "ssj1" and kame_form(0.8) == "blue" and kame_form(0.1, met=True) == "blue"


def test_every_character_picture_a_scene_asks_for_exists():
    poses = ["stand", "tap", "point", "head", "run0", "run1", "run2", "run3", "spin0", "spin1", "spin2"]
    assert sprites.available(*(f"sonic_{p}" for p in poses))
    for form in saiyans.GOKU_FORMS:
        assert sprites.available(*(f"goku_{pose}_{form.key}" for pose in ("stance", "crouch", "back"))), form.key
    for form in saiyans.VEGETA_FORMS:
        assert sprites.available(f"vegeta_guard_{form.key}"), form.key
    assert sprites.available("fusion_gotenks", "fusion_gotenks_ssj", *(f"fusion_{b}_{p}" for b in ("goten", "trunks") for p in ("stand", "ready", "swing", "sion", "ha")))
    assert sprites.available(*(f"goku_kame_{p}_{f}" for p in ("charge", "fire") for f in ("ssj1", "blue")))


class _Canvas:
    """Records what is drawn, so figures can be checked without a window."""

    def __init__(self):
        self.items = []

    def __getattr__(self, name):
        if not name.startswith("create_"):
            raise AttributeError(name)

        def make(*coords, **opts):
            flat = []
            for v in coords:
                flat.extend(v if isinstance(v, (list, tuple)) else [v])
            assert len(flat) >= 2 and all(v == v for v in flat), (name, flat)      # no NaN
            self.items.append((name, flat, opts))
        return make


def test_every_character_can_be_drawn_in_every_pose():
    looks = [athletes.hoopster(), athletes.forward(), athletes.idol(), slayers.tanjiro(),
             motivator.motivator()]
    looks += [saiyans.goku(f) for f in saiyans.GOKU_FORMS] + [saiyans.vegeta(f) for f in saiyans.VEGETA_FORMS]
    poses = [fighter.STANCE, fighter.PUNCH, fighter.DASH, athletes.LEAP, athletes.KICK_THRU, slayers.SWORD_CUT[0]]
    for look in looks:
        for pose in poses:
            c = _Canvas()
            joints = fighter.draw_fighter(c, 100, 200, 1.0, pose, look, face=-1)
            assert len(c.items) > 40 and set(joints) == set(fighter.JOINTS)
    half = fighter.blend(fighter.STANCE, fighter.PUNCH, 0.5)
    assert half["ha_f"][0] == pytest.approx((fighter.STANCE["ha_f"][0] + fighter.PUNCH["ha_f"][0]) / 2)


class _FakeFinale:
    _finale, _finale_pending = None, False
    for _n in ("play_finale", "_play_pending_finale", "_finale_sound", "finale_scene"):
        locals()[_n] = getattr(ScreenTimeHUD, _n)

    def __init__(self):
        self.prefs = {"finale": True, "celebrate": True, "clock_style": "dragonballs"}
        self._locked, self._asleep, self._overlay_hidden = False, False, False
        self.sounds = []

    def _snd(self, name):
        self.sounds.append(name)


def test_finale_waits_for_unlock_and_respects_switches():
    h = _FakeFinale()
    h._locked = True
    assert h.play_finale() is False and h._finale_pending is True
    h._play_pending_finale()                                             # still locked: nothing happens
    assert h._finale_pending is True and h.sounds == []
    for key, value in (("prefs", {"finale": False}), ("_overlay_hidden", True)):
        other = _FakeFinale()
        setattr(other, key, value)
        assert other.play_finale() is False and other._finale_pending is False
    assert h._finale_sound(True) == "thunder" and h._finale_sound(False) == "win"


def test_a_second_copy_never_takes_over_the_startup_entry(monkeypatch, tmp_path):
    installed = tmp_path / "Installed.exe"
    installed.write_bytes(b"MZ")
    working, gone = f'"{installed}"', '"%s"' % (tmp_path / "moved" / "ScreenTimeHUD.exe")

    class Copy:
        prefs = {"legacy_startup_migrated": True}
        _first_run_tasks = ScreenTimeHUD._first_run_tasks

    for frozen, value, expected in ((False, working, []), (True, working, []), (False, gone, []),
                                    (False, None, []), (True, None, []), (True, gone, [True])):
        calls = []
        monkeypatch.setattr(config, "FROZEN", frozen)
        monkeypatch.setattr(updates, "autostart_value", lambda: value)
        monkeypatch.setattr(updates, "set_autostart", calls.append)
        Copy()._first_run_tasks()
        assert calls == expected, (frozen, value)


def test_month_folder_is_refreshed_with_the_daily_log(monkeypatch):
    class Hud:
        _running, _last_ckpt, prefs = True, float("inf"), {}
        root = type("Root", (), {"after": lambda *a: None})()
        _roll_day_if_needed = _check_target = lambda self: None
        _tick = ScreenTimeHUD._tick

        def __init__(self, last_export):
            self._last_export_t, self.calls = last_export, []

        def _persist(self, export=True):
            self.calls.append(("persist", export))

        def _export_daily_log(self):
            self.calls.append("daily_log")

    due, recent = Hud(0), Hud(float("inf"))
    due._tick()
    recent._tick()
    assert due.calls == [("persist", True), "daily_log"] and recent.calls == []


@pytest.fixture
def old_month(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "LOG_DIR", tmp_path)
    monkeypatch.setattr(storage, "ERROR_LOG", tmp_path / "error.log")
    return tmp_path / "january-2020.json"


@pytest.mark.parametrize("has_copy", [True, False])
def test_damaged_archive_is_kept_and_rebuilt_from_the_month_folder(old_month, has_copy):
    damaged = '{"2020-01-02": {"elapsed": 30000}, "2020-01-03"'
    old_month.write_text(damaged, encoding="utf-8")
    if has_copy:
        copy = old_month.parent / "january-2020" / "january-2020.json"
        copy.parent.mkdir()
        copy.write_text('{"2020-01-02": {"elapsed": 30000}}', encoding="utf-8")
    assert storage.archive_old_months({"2020-01-31": {"elapsed": 100}}) == {}
    baks = list(old_month.parent.glob("january-2020.corrupt-*.bak"))
    assert [p.read_text(encoding="utf-8") for p in baks] == [damaged]
    days = json.loads(old_month.read_text(encoding="utf-8"))
    assert sorted(days) == (["2020-01-02"] if has_copy else []) + ["2020-01-31"]


def test_unreadable_archive_is_left_alone_and_the_days_stay_live(old_month):
    old_month.mkdir()                                       # reading it raises an OSError, like a file in use
    data = {"2020-01-31": {"elapsed": 100}}
    assert storage.archive_old_months(dict(data)) == data and old_month.is_dir()


def test_every_clock_has_a_milestone_moment():
    for spec in REGISTRY.values():
        effect, lines = CLOCK_MOMENTS.get(spec.key) or CATEGORY_MOMENTS[spec.category]
        assert callable(getattr(ScreenTimeHUD, "_cel_" + effect)) and effect in BANNERS and len(lines) == len(MILESTONES), spec.key
        assert all(0 < len(line) <= 22 for line in lines), spec.key       # it has to fit a small clock
    assert set(CLOCK_MOMENTS) <= set(REGISTRY)


class _MilestoneHud:
    _check_target = ScreenTimeHUD._check_target
    _locked = _overlay_hidden = _celebrated = _finale_pending = _warned = False
    _milestone = _last_hour = _last_break = 0
    _mini_burst = _play_pending_finale = apply_theme = _celebrate = lambda self: None
    _snd = lambda self, name: None

    def __init__(self, **prefs):
        self.prefs, self.off, self.played, self.toasts = prefs, None, [], []

    def _state(self):
        return {"el": self.el, "met": self.el >= config.TARGET_SECONDS, "waiting": False, "active": True, "off": self.off}

    def _play_milestone(self, stage):
        self.played.append(stage)

    def toast(self, text, *a, **k):
        self.toasts.append(text)

    def at(self, progress):
        self.el = progress * config.TARGET_SECONDS
        self._check_target()
        return self.played


def test_milestones_play_once_each_and_stop_at_the_target():
    h = _MilestoneHud()
    assert h.at(0.24) == [] and h.at(0.25) == [1] and h.at(0.30) == [1]
    assert h.at(0.80) == [1, 3]                                 # a jump plays only the newest
    assert h.at(1.0) == [1, 3]
    late = _MilestoneHud()
    assert late.at(1.0) == []                                   # the target has its own celebration


def test_milestones_can_be_switched_off_and_skip_days_off_and_a_hidden_hud():
    off, day_off, hidden = _MilestoneHud(milestones=False), _MilestoneHud(), _MilestoneHud()
    day_off.off, hidden._overlay_hidden = "leave", True
    for h in (off, day_off, hidden):
        assert h.at(0.5) == [] and h._milestone == 2            # passed quietly, never played late
    off.prefs["milestones"] = True
    assert off.at(0.6) == [] and off.at(0.75) == [3]


def test_a_milestone_reached_while_locked_waits_for_the_unlock():
    h = _MilestoneHud()
    h._locked = True
    assert h.at(0.5) == []
    h._locked = False
    assert h.at(0.51) == [2]


def test_a_milestone_replaces_the_hour_banner(monkeypatch):
    monkeypatch.setattr(config, "TARGET_SECONDS", 8 * 3600)
    h = _MilestoneHud()
    assert h.at(0.25) == [1] and h.toasts == [] and h._last_hour == 2
    h.at(0.375)
    assert len(h.toasts) == 1                                   # 3 h is no milestone
