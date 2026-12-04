"""Procedural sound effects (no audio files needed)."""
import math
import os
import random
import struct
import threading
import time
import wave
from pathlib import Path

from .optional import winsound


SR = 22050
PACKS = {"anime": "Anime", "retro": "Retro", "soft": "Soft", "scifi": "Sci-Fi"}

SOUND_NAMES = ["click", "tab", "ripple", "style", "theme", "pause", "resume", "dice",
               "hour", "notify", "warn", "win", "boot", "error", "thunder", "clash"]
# seconds at which lightning strikes in the Shenron finale (the "thunder" sound follows them)
THUNDER_STRIKES = (1.15, 1.9, 2.55, 3.05, 4.4, 5.9, 7.3, 8.1, 9.4)
# the Saiyan Clash finale: one power-up every CLASH_STEP seconds, then the fists meet
CLASH_STEP, CLASH_FORMS, CLASH_IMPACT = 0.8, 8, 7.2
UI_SOUNDS = {"click", "tab", "ripple"}
PRIORITY = {"thunder": 3, "clash": 3, "win": 3, "hour": 2, "notify": 2, "warn": 2, "boot": 1}

N = {"C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99, "A5": 880.0, "B5": 987.77,
     "C6": 1046.5, "D6": 1174.66, "E6": 1318.5, "G6": 1568.0, "A6": 1760.0, "C7": 2093.0,
     "E7": 2637.0, "G4": 392.0, "A4": 440.0, "E4": 329.63}

_sin = math.sin
_exp = math.exp
_tau = math.tau


def _voice(pack, f, dur, vol=1.0):
    n = int(SR * dur)
    out = [0.0] * n
    if pack == "retro":                                   # chiptune square
        k = 6.0 / dur
        for i in range(n):
            t = i / SR
            ph = (f * t) % 1.0
            out[i] = vol * (1.0 if ph < 0.5 else -1.0) * 0.45 * _exp(-t * k) * min(1.0, t * 400)
    elif pack == "soft":                                  # round sine pop
        k = 4.5 / dur
        for i in range(n):
            t = i / SR
            out[i] = vol * (_sin(_tau * f * t) + 0.25 * _sin(_tau * 2 * f * t)) * 0.6 \
                * _exp(-t * k) * min(1.0, t * 120)
    elif pack == "scifi":                                 # FM blips
        k = 5.0 / dur
        for i in range(n):
            t = i / SR
            mod = 2.2 * _exp(-t * 9) * _sin(_tau * f * 2.01 * t)
            out[i] = vol * 0.6 * _sin(_tau * f * t + mod) * _exp(-t * k) * min(1.0, t * 300)
    else:                                                 # "anime": glassy bell
        parts = ((1.0, 1.0, 1.0), (2.756, 0.38, 1.7), (5.404, 0.16, 2.6), (8.93, 0.07, 3.6))
        k = 6.0 / dur
        for i in range(n):
            t = i / SR
            s = 0.0
            for r, a, dm in parts:
                s += a * _sin(_tau * f * r * t) * _exp(-t * k * dm)
            out[i] = vol * 0.5 * s * min(1.0, t * 400)
    return out


def _sweep(pack, f0, f1, dur, vol=1.0):
    n = int(SR * dur)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        u = i / max(1, n - 1)
        f = f0 + (f1 - f0) * u
        ph += f / SR
        env = _sin(math.pi * u) ** 0.8
        if pack == "retro":
            w = 1.0 if (ph % 1.0) < 0.5 else -1.0
        else:
            w = _sin(_tau * ph)
        out[i] = vol * 0.4 * w * env
    return out


def _noise(dur, vol, rng, lo=0.05, hi=0.5):
    n = int(SR * dur)
    out = [0.0] * n
    y = 0.0
    for i in range(n):
        u = i / max(1, n - 1)
        a = lo + (hi - lo) * u
        y += a * (rng.uniform(-1, 1) - y)
        out[i] = vol * y * 1.6 * _sin(math.pi * u)
    return out


def _add(buf, start, samples):
    s = int(start * SR)
    need = s + len(samples)
    if len(buf) < need:
        buf.extend([0.0] * (need - len(buf)))
    for i, v in enumerate(samples):
        buf[s + i] += v


def _rumble(dur, vol, rng, smooth, decay, attack=200.0):
    """Two-pole filtered noise with a fast attack and an exponential tail."""
    n = int(SR * dur)
    out = [0.0] * n
    y = z = 0.0
    for i in range(n):
        t = i / SR
        y += smooth * (rng.uniform(-1, 1) - y)
        z += smooth * (y - z)
        out[i] = vol * z * _exp(-t * decay) * min(1.0, t * attack, (dur - t) * 8)
    return out


def _recipe(name, pack):
    rng = random.Random(name + pack)
    buf = []

    def note(t, f, d, v=1.0):
        _add(buf, t, _voice(pack, f, d, v))

    if name == "click":
        note(0, 1200 if pack != "retro" else 880, 0.05, 0.6)
    elif name == "tab":
        note(0, 880, 0.05, 0.5); note(0.04, 1320, 0.07, 0.5)
    elif name == "ripple":
        note(0, N["A6"], 0.09, 0.35)
    elif name == "style":
        _add(buf, 0, _noise(0.26, 0.5, rng)); _add(buf, 0, _sweep(pack, 300, 1500, 0.24, 0.8))
        note(0.2, N["G6"], 0.16, 0.6)
    elif name == "theme":
        for i in range(5):
            note(i * 0.045, rng.choice([N["E6"], N["G6"], N["A6"], N["C7"], N["E7"]]), 0.25, 0.45)
    elif name == "pause":
        note(0, 660, 0.09); note(0.08, 440, 0.15)
    elif name == "resume":
        note(0, 440, 0.09); note(0.08, 660, 0.15)
    elif name == "dice":
        for i in range(6):
            _add(buf, i * 0.05, _noise(0.03, 0.7, rng, 0.3, 0.9))
        note(0.34, N["C7"], 0.3, 0.5); note(0.40, N["E6"], 0.35, 0.5)
    elif name == "hour":
        note(0, N["E5"], 0.9, 0.9); note(0.26, N["A5"], 1.0, 0.9); note(0.5, N["C6"], 1.1, 0.6)
    elif name == "notify":
        note(0, N["B5"], 0.18, 0.7); note(0.12, N["E6"], 0.3, 0.7)
    elif name == "warn":
        for i in range(3):
            note(i * 0.14, 1400 + i * 120, 0.12, 0.7)
    elif name == "win":
        for i, f in enumerate((N["C5"], N["E5"], N["G5"], N["C6"])):
            note(i * 0.11, f, 0.5, 0.8)
        for f in (N["C6"], N["E6"], N["G6"]):
            note(0.5, f, 1.1, 0.7)
        for i in range(8):
            note(0.65 + i * 0.07, rng.choice([N["E7"], N["C7"], N["A6"], N["G6"]]), 0.3, 0.3)
    elif name == "boot":
        for i, f in enumerate((N["G4"], N["C5"], N["E5"], N["G5"])):
            note(i * 0.09, f, 0.35, 0.7)
    elif name == "error":
        note(0, 220, 0.2); note(0.12, 165, 0.3)
    elif name == "thunder":                               # the same storm for every sound pack
        _add(buf, 0, _rumble(10.2, 0.9, rng, 0.015, 0.05, 1.0))                  # distant roll underneath
        for i, at in enumerate(THUNDER_STRIKES):
            big = 1.0 if i in (0, 3, 4, 5) else 0.65
            _add(buf, at, _rumble(0.22, 2.2 * big, rng, 0.62, 18.0, 900.0))      # crack
            _add(buf, at + 0.03, _rumble(0.55, 3.2 * big, rng, 0.14, 6.0, 120.0))
            _add(buf, at + 0.08, _rumble(min(1.7, 10.2 - at - 0.08), 7.0 * big, rng, 0.028, 2.4, 25.0))
        _add(buf, 2.0, _sweep("anime", 45, 130, 3.2, 0.55))                       # the dragon rising
        for f, v in ((130.81, 0.34), (196.0, 0.28), (261.63, 0.22), (392.0, 0.14)):
            _add(buf, 5.2, _voice("soft", f, 3.8, v))
    elif name == "clash":
        for i in range(1, CLASH_FORMS):                                           # each new form, a step higher
            at = i * CLASH_STEP
            _add(buf, at - 0.22, _sweep("anime", 110 + 45 * i, 320 + 120 * i, 0.30, 0.55 + 0.04 * i))
            _add(buf, at, _rumble(0.5, 1.6 + 0.22 * i, rng, 0.09, 7.0, 150.0))
            _add(buf, at, _voice("anime", 392.0 * 2 ** (i / 8), 0.45, 0.35))
        _add(buf, 6.4, _noise(0.8, 1.1, rng, 0.04, 0.7))                          # the dash
        _add(buf, CLASH_IMPACT, _rumble(0.3, 3.5, rng, 0.6, 14.0, 900.0))         # fists meet
        _add(buf, CLASH_IMPACT + 0.02, _rumble(2.9, 8.5, rng, 0.03, 1.5, 60.0))
        _add(buf, CLASH_IMPACT, _voice("soft", 49.0, 2.2, 1.2))
        for f, v in ((130.81, 0.32), (196.0, 0.28), (261.63, 0.24), (329.63, 0.18), (523.25, 0.12)):
            _add(buf, CLASH_IMPACT + 0.3, _voice("soft", f, 3.0, v))
    peak = max((abs(v) for v in buf), default=1.0) or 1.0
    return buf, peak


def _write_wav(path, buf, peak, level):
    gain = min(0.95, 0.15 + 0.80 * level) / max(peak, 0.9)
    data = struct.pack("<%dh" % len(buf),
                       *[max(-32767, min(32767, int(v * gain * 32767))) for v in buf])
    tmp = str(path) + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data)
    os.replace(tmp, path)


class Sfx:
    def __init__(self, folder, get_prefs):
        self.dir = Path(folder)
        self.get = get_prefs
        self._lock = threading.Lock()
        self._busy_until = 0.0
        self._busy_prio = 0
        try:
            self.dir.mkdir(exist_ok=True)
        except Exception:
            pass

    def _key(self):
        p = self.get()
        pack = p.get("sfx_pack", "anime")
        if pack not in PACKS:
            pack = "anime"
        level = max(1, min(10, int(round(float(p.get("sfx_volume", 0.6)) * 10))))
        return pack, level

    def _path(self, name, pack, level):
        return self.dir / f"{pack}_{name}_{level}.wav"

    def ensure(self, name):
        pack, level = self._key()
        path = self._path(name, pack, level)
        if not path.exists():
            with self._lock:
                if not path.exists():
                    buf, peak = _recipe(name, pack)
                    _write_wav(path, buf, peak, level / 10.0)
        return path

    def pregen(self):
        """Generate every effect for the current pack/volume in the background."""
        def run():
            try:
                pack, level = self._key()
                for f in self.dir.glob("*.wav"):          # drop stale volume/pack files
                    if not f.name.startswith(f"{pack}_") or not f.name.endswith(f"_{level}.wav"):
                        try: f.unlink()
                        except Exception: pass
                for n in SOUND_NAMES:
                    self.ensure(n)
            except Exception:
                pass
        threading.Thread(target=run, daemon=True).start()

    def play(self, name):
        p = self.get()
        if winsound is None or not p.get("sfx", True):
            return
        if name in UI_SOUNDS and not p.get("sfx_ui", True):
            return
        threading.Thread(target=self._play, args=(name,), daemon=True).start()

    def _play(self, name):
        try:
            path = self.ensure(name)
            prio = PRIORITY.get(name, 0)
            now = time.time()
            with self._lock:
                if now < self._busy_until and prio < self._busy_prio:
                    return
                with wave.open(str(path), "rb") as w:
                    dur = w.getnframes() / float(w.getframerate())
                self._busy_until, self._busy_prio = now + dur, prio
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception:
            pass
