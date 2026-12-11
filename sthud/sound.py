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
               "hour", "notify", "warn", "win", "boot", "error", "thunder", "clash", "deathblow", "course", "zone", "doit", "fusion"]
# seconds at which lightning strikes in the Shenron finale (the "thunder" sound follows them)
THUNDER_STRIKES = (1.15, 1.9, 2.55, 3.05, 4.4, 5.9, 7.3, 8.1, 9.4)
# the Saiyan Clash finale: one power-up every CLASH_STEP seconds, then the fists meet
CLASH_STEP, CLASH_FORMS, CLASH_IMPACT = 0.8, 8, 7.2
# the Sekiro finale: deflects, armour thrown off, lightning called down, hurled, caught (and held in slow
# motion), thrown back, the deathblow
SEKIRO_CLASHES = (1.0, 1.75, 2.35, 2.85, 3.3)
SEKIRO_UNARMOUR, SEKIRO_BOLT, SEKIRO_HURL, SEKIRO_CATCH = 3.85, 4.45, 5.3, 5.6
SEKIRO_REVERSAL, SEKIRO_DEATHBLOW = 6.8, 8.35
# the Mario finale: grab the flag, reach its foot, Toad appears, speaks twice, "go home"
MARIO_GRAB, MARIO_DOWN, MARIO_TOAD, MARIO_HOME = 1.8, 3.1, 4.8, 7.9
MARIO_LINES = (5.0, 5.95)
# the Sonic finale: round the loop, the sign spins, act clear, "gotta go... home", spin dash away
SONIC_LOOP = (0.8, 1.7)
SONIC_SIGN, SONIC_CLEAR, SONIC_GOTTA, SONIC_HOME, SONIC_ZOOM = 2.3, 4.2, 7.2, 8.15, 9.2
# the Just Do It finale: four lines, then the shout
MEME_LINES = (0.5, 2.2, 4.1, 6.0)
MEME_BOOM = 7.4
# the fusion finale: the dance beats, the flash that makes Gotenks, then Super Saiyan
FUSION_READY, FUSION_FU, FUSION_SION, FUSION_HA, FUSION_FLASH, FUSION_SSJ = 1.1, 2.3, 3.5, 4.7, 5.8, 8.2
UI_SOUNDS = {"click", "tab", "ripple"}
PRIORITY = {"thunder": 3, "clash": 3, "deathblow": 3, "course": 3, "zone": 3, "doit": 3, "fusion": 3, "win": 3, "hour": 2, "notify": 2, "warn": 2, "boot": 1}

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
    elif name == "deathblow":
        _add(buf, 0, _noise(4.6, 0.16, rng, 0.01, 0.05))                          # wind in the grass
        for i, at in enumerate(SEKIRO_CLASHES):                                   # steel on steel
            _add(buf, at, _rumble(0.09, 2.2, rng, 0.8, 40.0, 900.0))
            _add(buf, at, _voice("anime", 1320 + 70 * i, 0.45, 0.8))
            _add(buf, at, _voice("anime", 1975 + 55 * i, 0.28, 0.45))
        _add(buf, SEKIRO_UNARMOUR, _rumble(0.5, 2.6, rng, 0.12, 7.0, 150.0))
        _add(buf, SEKIRO_HURL - 0.25, _sweep("anime", 180, 700, 0.25, 0.5))       # the leap
        held = SEKIRO_REVERSAL - SEKIRO_CATCH
        _add(buf, SEKIRO_CATCH, _noise(held, 0.9, rng, 0.9, 0.6))                  # caught, crackling
        _add(buf, SEKIRO_CATCH, _sweep("anime", 130, 55, held, 0.55))             # time slows
        for at, big in ((SEKIRO_BOLT, 0.8), (SEKIRO_HURL, 0.6), (SEKIRO_REVERSAL, 1.0)):   # called, hurled, thrown back
            _add(buf, at, _rumble(0.22, 2.4 * big, rng, 0.62, 18.0, 900.0))
            _add(buf, at + 0.03, _rumble(0.9, 4.5 * big, rng, 0.06, 3.5, 80.0))
        _add(buf, SEKIRO_DEATHBLOW - 0.45, _noise(0.5, 1.0, rng, 0.05, 0.8))       # the rush
        _add(buf, SEKIRO_DEATHBLOW, _voice("anime", 2093.0, 0.7, 0.9))
        _add(buf, SEKIRO_DEATHBLOW, _rumble(0.3, 3.4, rng, 0.6, 14.0, 900.0))
        _add(buf, SEKIRO_DEATHBLOW + 0.02, _rumble(2.6, 8.0, rng, 0.028, 1.7, 60.0))
        for at in (SEKIRO_DEATHBLOW + 0.55, SEKIRO_DEATHBLOW + 1.15):              # temple drum
            _add(buf, at, _voice("soft", 62.0, 0.9, 1.3))
        for f, v in ((110.0, 0.30), (164.81, 0.24), (220.0, 0.20), (261.63, 0.13)):
            _add(buf, SEKIRO_DEATHBLOW + 0.55, _voice("soft", f, 2.05, v))
    elif name == "course":                                # an 8-bit flag-and-fanfare of our own
        def chip(at, f, d, v=0.8):
            _add(buf, at, _voice("retro", f, d, v))

        for i in range(8):                                                        # running up
            chip(0.1 + i * 0.1, 196.0 * 2 ** (i / 12), 0.07, 0.35)
        _add(buf, 0.9, _sweep("retro", 260, 820, 0.35, 0.6))                      # the leap
        _add(buf, MARIO_GRAB, _sweep("retro", 1250, 240, MARIO_DOWN - MARIO_GRAB, 0.7))
        for i, f in enumerate((N["G4"], N["C5"], N["E5"], N["G5"], N["E5"], N["A5"], N["C6"])):
            chip(MARIO_DOWN + 0.1 + i * 0.13, f, 0.16)
        _add(buf, MARIO_TOAD, _sweep("retro", 300, 900, 0.2, 0.6))
        for at, letters in ((MARIO_LINES[0], 10), (MARIO_LINES[1], 16)):          # Toad talking
            for i in range(letters):
                chip(at + i * 0.055, 620 + (i * 97) % 260, 0.035, 0.3)
        for i, f in enumerate((N["C5"], N["G5"], N["E5"], N["C6"])):              # go home!
            chip(MARIO_HOME + i * 0.11, f, 0.2, 1.0)
        for f in (N["C5"], N["E5"], N["G5"], N["C6"]):
            chip(MARIO_HOME + 0.5, f, 1.3, 0.7)
        for i in range(12):
            chip(MARIO_HOME + 0.8 + i * 0.14, 330.0 - i * 8, 0.06, 0.35)           # footsteps fading off
    elif name == "zone":
        for i in range(9):                                                        # rings
            at = 0.15 + i * 0.22
            _add(buf, at, _voice("anime", N["E6"], 0.16, 0.5)); _add(buf, at + 0.04, _voice("anime", N["C7"], 0.3, 0.45))
        _add(buf, SONIC_LOOP[0], _sweep("scifi", 220, 900, SONIC_LOOP[1] - SONIC_LOOP[0], 0.7))
        for i in range(16):                                                       # the sign spinning down
            at = SONIC_SIGN + (SONIC_CLEAR - SONIC_SIGN) * (i / 16) ** 1.7
            _add(buf, at, _voice("scifi", 520 + 26 * i, 0.08, 0.55))
        for i, f in enumerate((N["E5"], N["G5"], N["B5"], N["E6"], N["D6"], N["E6"])):
            _add(buf, SONIC_CLEAR + i * 0.12, _voice("anime", f, 0.5, 0.9))
        for i in range(22):                                                       # the tally
            _add(buf, SONIC_CLEAR + 0.9 + i * 0.065, _voice("retro", 990.0, 0.03, 0.25))
        _add(buf, SONIC_GOTTA, _voice("scifi", N["A5"], 0.35, 0.8))
        _add(buf, SONIC_HOME, _voice("anime", N["C6"], 0.8, 1.0)); _add(buf, SONIC_HOME, _voice("anime", N["G5"], 0.8, 0.8))
        _add(buf, SONIC_ZOOM - 0.5, _sweep("scifi", 160, 1400, 0.5, 0.9))          # spin dash
        _add(buf, SONIC_ZOOM, _rumble(1.2, 5.5, rng, 0.2, 3.0, 120.0))
        _add(buf, SONIC_ZOOM, _noise(0.9, 1.4, rng, 0.5, 0.05))
    elif name == "doit":
        for i, at in enumerate(MEME_LINES):                                       # each line lands on a hit
            _add(buf, at, _rumble(0.45, 2.0 + 0.5 * i, rng, 0.08, 9.0, 300.0))
            _add(buf, at, _voice("soft", 98.0 * 2 ** (i / 12), 0.5, 0.8))
        _add(buf, MEME_LINES[3], _sweep("anime", 90, 620, MEME_BOOM - MEME_LINES[3], 0.9))   # the wind-up
        _add(buf, MEME_BOOM, _rumble(0.35, 3.6, rng, 0.55, 12.0, 900.0))
        _add(buf, MEME_BOOM + 0.02, _rumble(2.6, 8.0, rng, 0.035, 1.7, 60.0))
        for f, v in ((130.81, 0.34), (196.0, 0.30), (261.63, 0.26), (329.63, 0.2), (392.0, 0.14)):
            _add(buf, MEME_BOOM, _voice("soft", f, 3.2, v))
    elif name == "fusion":
        for at, f in ((FUSION_READY, N["E5"]), (FUSION_FU, N["G5"]), (FUSION_SION, N["C6"]), (FUSION_HA, N["E6"])):
            _add(buf, at, _sweep("anime", f * 0.5, f, 0.22, 0.6))                  # each step of the dance
            _add(buf, at + 0.18, _voice("anime", f, 0.5, 0.9))
        _add(buf, FUSION_HA, _sweep("scifi", 200, 1500, FUSION_FLASH - FUSION_HA, 0.8))
        _add(buf, FUSION_FLASH, _rumble(1.8, 6.0, rng, 0.06, 2.4, 160.0))
        for f, v in ((N["C5"], 0.7), (N["E5"], 0.6), (N["G5"], 0.6), (N["C6"], 0.5)):
            _add(buf, FUSION_FLASH, _voice("anime", f, 1.8, v))
        _add(buf, FUSION_SSJ - 0.5, _sweep("scifi", 90, 700, 0.5, 0.9))
        _add(buf, FUSION_SSJ, _rumble(2.4, 7.0, rng, 0.04, 1.6, 90.0))
        _add(buf, FUSION_SSJ + 0.8, _voice("anime", N["G5"], 0.7, 0.9)); _add(buf, FUSION_SSJ + 0.8, _voice("anime", N["C6"], 0.9, 0.9))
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
