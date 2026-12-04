"""Self-update from GitHub Releases."""
import hashlib
import json
import os
import re
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path

from . import config
from . import version
from .config import LOG_DIR
from .storage import log_error
from .system import spawn_self
from .version import APP_NAME


# ── Self-update from GitHub Releases ────────────────────────────────────────
#  A release contains ScreenTimeHUD.exe + ScreenTimeHUD.exe.sha256 (built by .github/workflows/release.yml).
#  The app checks the latest release, downloads the exe next to itself as ScreenTimeHUD.exe.new, verifies
#  the SHA-256, and swaps it in on request ("Install update") or the next time it starts.
UPDATE_API = os.environ.get("STHUD_UPDATE_API", "https://api.github.com").rstrip("/")
EXE_ASSET = APP_NAME + ".exe"
UPDATE_CHECK_EVERY_S = 6 * 3600
AUTO_RESTART_DELAY_S = 30          # notice given before the app restarts itself to install an update
RESUME_STATE_MAX_AGE_S = 180       # carried-over paused/hidden state is ignored if the restart took longer
UPDATE_LOG = LOG_DIR / "updater.log"
_DL_HOSTS = {"github.com", "api.github.com", "objects.githubusercontent.com",
             "release-assets.githubusercontent.com", "github-releases.githubusercontent.com"}


def upd_log(msg):
    try:
        if UPDATE_LOG.exists() and UPDATE_LOG.stat().st_size > 200_000:
            UPDATE_LOG.write_text("", encoding="utf-8")
        with open(UPDATE_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat(timespec='seconds')}] {msg}\n")
    except Exception:
        pass


def parse_version(v):
    m = re.match(r"^\s*v?(\d+)\.(\d+)(?:\.(\d+))?\s*$", str(v or ""))
    return tuple(int(x or 0) for x in m.groups()) if m else None


def update_repo():
    return os.environ.get("STHUD_REPO") or version.UPDATE_REPO


def _url_ok(url):
    """Only talk to GitHub (or the local test server named by STHUD_UPDATE_API)."""
    from urllib.parse import urlparse
    u, api = urlparse(url), urlparse(UPDATE_API)
    host = (u.hostname or "").lower()
    if os.environ.get("STHUD_UPDATE_API") and host == (api.hostname or "").lower():
        return u.scheme in ("http", "https")
    return u.scheme == "https" and host in _DL_HOSTS


def _http_open(url, accept="*/*", timeout=25):
    import urllib.request
    if not _url_ok(url):
        raise ValueError(f"refusing to contact {url}")
    req = urllib.request.Request(url, headers={"User-Agent": f"{APP_NAME}/{version.APP_VERSION}", "Accept": accept})
    resp = urllib.request.urlopen(req, timeout=timeout)
    if not _url_ok(resp.geturl()):                        # a redirect must not leave GitHub either
        resp.close()
        raise ValueError(f"unexpected redirect to {resp.geturl()}")
    return resp


class Updater:
    """Checks / downloads / installs updates.  notify(status) is called from the worker thread."""

    def __init__(self, notify):
        self.notify = notify
        self.status, self.message = "idle", ""        # idle | checking | uptodate | available | downloading | ready | error | disabled
        self.latest = None                           # {"version", "notes", "url"}
        self.progress = 0.0
        self.busy = False

    # -- the staged download -------------------------------------------------
    @staticmethod
    def _paths():
        exe = Path(sys.executable).resolve()
        return exe, exe.with_name(exe.name + ".new"), exe.with_name(exe.name + ".new.json"), exe.with_name(exe.name + ".old")

    def pending(self):
        """Info about a downloaded, newer update waiting next to the exe (or None)."""
        if not config.FROZEN:
            return None
        try:
            _, new, js, _ = self._paths()
            info = json.loads(js.read_text(encoding="utf-8"))
            v, cur = parse_version(info.get("version")), parse_version(version.APP_VERSION)
            if not new.exists() or not v or v <= cur or new.stat().st_size != info.get("size"):
                return None
            return info
        except Exception:
            return None

    def _set(self, status, message):
        self.status, self.message = status, message
        upd_log(f"{status}: {message}")
        try:
            self.notify(status)
        except Exception:
            pass

    # -- check / download ----------------------------------------------------
    def check(self, download=True):
        if self.busy:
            return False
        self.busy = True
        threading.Thread(target=self._worker, args=(download,), daemon=True).start()
        return True

    def _latest_release(self, repo):
        import urllib.error
        if not re.match(r"^[\w.-]+/[\w.-]+$", repo):
            raise ValueError(f"bad repository name {repo!r}")
        try:
            with _http_open(f"{UPDATE_API}/repos/{repo}/releases/latest", "application/vnd.github+json") as r:
                return json.loads(r.read(2_000_000).decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (403, 429):                       # API rate limit (60/h per IP, no login): use the plain web URLs
                return self._latest_via_redirect(repo)
            raise

    @staticmethod
    def _latest_via_redirect(repo):
        """No API, no login: github.com/<repo>/releases/latest redirects to .../releases/tag/<tag>."""
        base = f"https://github.com/{repo}/releases"
        with _http_open(base + "/latest", "text/html") as r:
            final = r.geturl()
        m = re.search(r"/releases/tag/([^/?#]+)$", final)
        if not m:
            return None
        tag = m.group(1)
        dl = f"{base}/download/{tag}/"
        return {"tag_name": tag, "html_url": final, "body": "",
                "assets": [{"name": n, "size": 0, "browser_download_url": dl + n} for n in (EXE_ASSET, EXE_ASSET + ".sha256")]}

    def _worker(self, download):
        try:
            repo = update_repo()
            if not repo:
                self._set("disabled", "This build has no update repository configured.")
                return
            self._set("checking", "Checking for updates...")
            rel = self._latest_release(repo)
            if not rel:
                self._set("uptodate", f"No releases published yet (you have v{version.APP_VERSION}).")
                return
            ver, cur = parse_version(rel.get("tag_name")), parse_version(version.APP_VERSION)
            if not ver:
                raise ValueError(f"unreadable release tag {rel.get('tag_name')!r}")
            vtxt = ".".join(str(x) for x in ver)
            if ver <= cur:
                self.latest = None
                self._set("uptodate", f"You are on the latest version (v{version.APP_VERSION}).")
                return
            self.latest = {"version": vtxt, "notes": (rel.get("body") or "").strip(), "url": rel.get("html_url") or ""}
            if not config.FROZEN:
                self._set("available", f"v{vtxt} is available. You are running from source - pull the repo to update.")
                return
            assets = {a.get("name", "").lower(): a for a in rel.get("assets", [])}
            exe_a, sha_a = assets.get(EXE_ASSET.lower()), assets.get(EXE_ASSET.lower() + ".sha256")
            if not exe_a or not sha_a:
                raise ValueError(f"release v{vtxt} has no {EXE_ASSET} + .sha256 files")
            pend = self.pending()
            if pend and parse_version(pend["version"]) == ver:
                self._set("ready", f"v{vtxt} is downloaded and ready to install.")
                return
            if not download:
                self._set("available", f"v{vtxt} is available.")
                return
            self._download(vtxt, exe_a, sha_a)
            self._set("ready", f"v{vtxt} is downloaded and ready to install.")
        except Exception as e:
            self._set("error", f"Update check failed: {e}")
        finally:
            self.busy = False

    def _download(self, vtxt, exe_a, sha_a):
        _, new, js, _ = self._paths()
        part = new.with_name(new.name + ".part")
        with _http_open(sha_a["browser_download_url"]) as r:
            m = re.search(r"\b[0-9a-fA-F]{64}\b", r.read(4096).decode("utf-8", "replace"))
        if not m:
            raise ValueError("checksum file is unreadable")
        want = m.group(0).lower()
        h, got, last = hashlib.sha256(), 0, 0
        self.progress = 0.0
        with _http_open(exe_a["browser_download_url"], "application/octet-stream", 60) as r, open(part, "wb") as f:
            total = int(r.headers.get("Content-Length") or exe_a.get("size") or 0)
            first = True
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                if first and chunk[:2] != b"MZ":
                    raise ValueError("downloaded file is not a Windows program")
                first = False
                got += len(chunk)
                if got > 300_000_000:
                    raise ValueError("download is unexpectedly large")
                h.update(chunk)
                f.write(chunk)
                if total:
                    self.progress = got / total
                    if self.progress - last >= 0.05:
                        last = self.progress
                        self._set("downloading", f"Downloading v{vtxt}... {int(self.progress * 100)}%")
        if h.hexdigest().lower() != want:
            part.unlink(missing_ok=True)
            raise ValueError("checksum mismatch - the download was discarded")
        os.replace(part, new)
        js.write_text(json.dumps({"version": vtxt, "sha256": want, "size": got}), encoding="utf-8")

    # -- install ---------------------------------------------------------------
    def apply(self):
        """Swap the downloaded exe in (a running exe can be renamed but not overwritten) and start it. True = started."""
        info = self.pending()
        if not info:
            return False
        exe, new, js, old = self._paths()
        h = hashlib.sha256()
        with open(new, "rb") as f:                         # the staged file must still be what we downloaded
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest().lower() != info.get("sha256"):
            upd_log("staged update failed verification - discarded")
            new.unlink(missing_ok=True)
            js.unlink(missing_ok=True)
            return False
        try:
            old.unlink(missing_ok=True)
        except OSError:
            pass
        os.replace(exe, old)
        try:
            os.replace(new, exe)
        except Exception:
            os.replace(old, exe)                           # put the old version back
            raise
        js.unlink(missing_ok=True)
        upd_log(f"installed v{info['version']} (was v{version.APP_VERSION}); starting it")
        spawn_self()
        return True

    def startup_apply(self):
        """At launch: finish an update that was downloaded earlier.  True = a new copy was started, exit now."""
        try:
            return self.apply()
        except Exception:
            log_error("startup_apply:\n" + traceback.format_exc())
            return False

    def cleanup_old(self):
        try:
            if config.FROZEN:
                self._paths()[3].unlink(missing_ok=True)
        except Exception:
            pass
