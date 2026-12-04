"""Preference setters, favourites and style rotation."""
import random
import time
import tkinter as tk
from tkinter import colorchooser

from .. import config
from ..clocks.registry import CLOCK_STYLES
from ..config import _set_target
from ..storage import save_prefs
from ..themes import FONTS, TEXTURES, THEMES


class PrefsMixin:
    # ── Preference setters ──────────────────────────────────────────────────

    def _pref(self, key, val, geo=False, layout=False, tab=True):
        """Set a pref, persist it, refresh what's needed."""
        self.prefs[key] = val
        save_prefs(self.prefs)
        if layout:
            self._layout_widgets()
        if geo or layout:
            self.apply_geometry()
        self.apply_theme()
        if tab:
            self._render_tab()

    def set_scale(self, val):
        self.prefs["scale"] = round(float(val), 2)
        save_prefs(self.prefs)
        self.apply_geometry()

    def set_opacity(self, val):
        self.prefs["opacity"] = round(float(val), 2)
        save_prefs(self.prefs)
        self._alpha_cur = self.prefs["opacity"]
        try:
            self.root.attributes("-alpha", self._alpha_cur)
        except tk.TclError:
            pass

    def set_theme(self, key):
        self._snd("theme")
        self.prefs["theme"] = key
        for k in ("slider_color", "custom_fg", "custom_accent", "custom_bg", "custom_border"):
            self.prefs[k] = None            # a fresh theme starts from its own palette
        self.prefs["rainbow"] = False
        save_prefs(self.prefs)
        self.apply_theme()
        self._render_tab()

    def set_slider_color(self, color_hex):
        self._pref("slider_color", color_hex)

    def set_clock_style(self, key, quiet=False):
        self.prefs["clock_style"] = key
        self._anim_state = {}
        self._last_cycle = time.time()
        save_prefs(self.prefs)
        self.apply_geometry()
        self.apply_theme()
        self._render_tab()
        if not quiet:
            self._snd("style")
        self.root.after(30, self.fx_transition)

    def set_target_minutes(self, minutes):
        minutes = max(1, min(int(minutes), 24 * 60))
        _set_target(minutes)
        self.prefs["target_minutes"] = minutes
        save_prefs(self.prefs)
        self._celebrated = self._elapsed() >= config.TARGET_SECONDS   # no surprise confetti
        self.apply_theme()
        self._render_tab()

    def _favs(self):
        return [k for k in self.prefs.get("favs", []) if k in CLOCK_STYLES]

    def _toggle_fav(self, key):
        favs = self._favs()
        if key in favs:
            favs.remove(key)
        else:
            favs.append(key)
        self.prefs["favs"] = favs
        save_prefs(self.prefs)
        self._render_tab()

    def _cycle_pool(self):
        """Styles that next / auto-rotate may land on (the favourites, if that is switched on)."""
        if self.prefs.get("cycle_favs_only"):
            favs = self._favs()
            if len(favs) >= 2:
                return favs
        return list(CLOCK_STYLES)

    def next_clock_style(self, step=1, quiet=False):
        keys = self._cycle_pool()
        cur  = self.prefs.get("clock_style", "digital")
        self.set_clock_style(keys[(keys.index(cur) + step) % len(keys)] if cur in keys else keys[0], quiet=quiet)

    def random_clock_style(self):
        pool = [k for k in self._cycle_pool() if k != self.prefs.get("clock_style")] or list(CLOCK_STYLES)
        self.set_clock_style(random.choice(pool))

    def _pick_daily_style(self):
        """'New style every day': choose one the first time each day is opened (None = keep the current one)."""
        mode = self.prefs.get("daily_style", "off")
        if mode == "off" or self._day.get("style_of_day"):
            return None
        pool = self._favs() if mode == "favs" and self._favs() else list(CLOCK_STYLES)
        pool = [k for k in pool if k != self.prefs.get("clock_style")] or pool
        key = random.choice(pool)
        self._day["style_of_day"] = key
        return key

    def surprise_me(self):
        """Random clock style + theme (+ sometimes rainbow / texture)."""
        self.prefs["clock_style"] = random.choice(list(CLOCK_STYLES))
        self.prefs["theme"]       = random.choice(list(THEMES))
        for k in ("slider_color", "custom_fg", "custom_accent", "custom_bg", "custom_border"):
            self.prefs[k] = None
        self.prefs["rainbow"] = random.random() < 0.18
        self.prefs["texture"] = random.choice(TEXTURES)
        self.prefs["font"]    = random.choice(FONTS)
        self._anim_state = {}
        save_prefs(self.prefs)
        self.apply_geometry()
        self.apply_theme()
        self._render_tab()
        self._snd("dice")
        self.root.after(30, self.fx_transition)

    def _pick_color(self, key, title):
        """Open the system colour chooser and store the result in prefs[key]."""
        P = self._palette(self._state())
        fallback = {"custom_fg": P["fg"], "custom_accent": P["fg2"], "custom_bg": P["bg"],
                    "custom_border": P["border"], "slider_color": P["bar"]}.get(key, "#ffffff")
        cur = self.prefs.get(key) or fallback
        pops = [w for w in (self.popup, self.root) if w is not None]
        self._no_top = True
        try:
            for w in pops:
                w.attributes("-topmost", False)
            res = colorchooser.askcolor(color=cur, title=title, parent=self.popup or self.root)
        finally:
            self._no_top = False
            for w in pops:
                try:
                    w.attributes("-topmost", True)
                except tk.TclError:
                    pass
        if res and res[1]:
            self._pref(key, res[1])
