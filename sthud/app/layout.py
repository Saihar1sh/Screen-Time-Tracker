"""Layout, geometry, theming, monitors and window shape."""
import ctypes
import sys
import time
import tkinter as tk
import traceback

from ..clocks.registry import STYLE_DIMS
from ..settings import MARGIN
from ..shapes import SHAPE_KEYS, fit_shape, shape_poly
from ..storage import log_error, save_prefs
from ..win32 import apply_region, clamp_to_desktop, get_monitors, monitor_for_point


class LayoutMixin:
    # ── Layout, geometry & theming ──────────────────────────────────────────

    def _layout_widgets(self):
        """(Re)pack optional widgets according to prefs, preserving order."""
        p = self.prefs
        for w in (self._timer_row, self.progress_canvas, self._sub_row):
            w.pack_forget()
        for w in (self.style_canvas, self.status_dot, self.rem_lbl, self.pct_lbl):
            w.pack_forget()

        self._timer_row.pack(fill="x", pady=(0, 1))
        self.style_canvas.pack(side="left", expand=True, fill="both")
        if p.get("show_dot", True):
            self.status_dot.pack(side="right", padx=(2, 0))

        if p.get("show_slider", True):
            self.progress_canvas.pack(fill="x", pady=(2, 1))
        show_rem, show_pct = p.get("show_remaining", True), p.get("show_percent", True)
        if show_rem or show_pct:
            self._sub_row.pack(fill="x")
            if show_rem:
                self.rem_lbl.pack(side="left")
            if show_pct:
                self.pct_lbl.pack(side="right")

    def _round_corners(self, rounded=True):
        """Ask Windows 11 for rounded corners on the borderless window (off for custom shapes)."""
        if sys.platform != "win32":
            return
        try:
            self.root.update_idletasks()
            wid  = self.root.winfo_id()
            hwnd = ctypes.windll.user32.GetParent(wid) or wid
            pref = ctypes.c_int(2 if rounded else 1)   # DWMWCP_ROUND / DWMWCP_DONOTROUND
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
        except Exception:
            pass

    def apply_geometry(self):
        scale = self.prefs["scale"]
        style = self.prefs.get("clock_style", "digital")
        dim_w, dim_h = STYLE_DIMS.get(style, STYLE_DIMS["digital"])
        canvas_w = int(dim_w * scale)
        canvas_h = int(dim_h * scale)
        bw       = int(self.prefs.get("border_width", 1))

        self._outer_frame.pack_configure(padx=bw, pady=bw)
        self.style_canvas.config(width=canvas_w, height=canvas_h)
        self.progress_canvas.config(height=max(3, int(4 * scale)),
                                    width=canvas_w)
        font_sub = max(6, int(7.5 * scale))
        self.status_dot.config(font=("Segoe UI", max(5, int(7 * scale)), "bold"))
        self.rem_lbl.config(font=("Segoe UI", font_sub))
        self.pct_lbl.config(font=("Segoe UI", font_sub, "bold"))

        # shape: measure the clock, then reserve room around it so it sits inside the silhouette
        shape = self.prefs.get("shape", "rect")
        if shape not in SHAPE_KEYS:
            shape = "rect"
        self._inner_frame.pack_configure(padx=0, pady=0)
        self.root.geometry("")
        self.root.update_idletasks()
        if shape != "rect":
            cw = self._inner_frame.winfo_reqwidth() + 2 * bw
            ch = self._inner_frame.winfo_reqheight() + 2 * bw
            _W, _H, (pl, pt, pr, pb) = fit_shape(shape, cw, ch)
            self._inner_frame.pack_configure(padx=(pl, pr), pady=(pt, pb))
            self.root.update_idletasks()
        width, height = self.root.winfo_reqwidth(), self.root.winfo_reqheight()

        # placement - works across every monitor (virtual-desktop coordinates, negatives are fine)
        mons = self._monitors(refresh=True)
        mon  = self._hud_monitor()
        ml, mt = mon["l"], mon["t"]
        sw, sh = mon["r"] - ml, mon["b"] - mt
        pos = self.prefs["position"]
        if pos == "custom" and self.prefs.get("custom_x") is not None:
            x, y = int(self.prefs["custom_x"]), int(self.prefs["custom_y"])
        elif pos == "top-left":
            x, y = ml + MARGIN, mt + MARGIN
        elif pos == "bottom-left":
            x, y = ml + MARGIN, mt + sh - height - MARGIN
        elif pos == "bottom-right":
            x, y = ml + sw - width - MARGIN, mt + sh - height - MARGIN
        elif pos == "top-center":
            x, y = ml + (sw - width) // 2, mt + MARGIN
        elif pos == "bottom-center":
            x, y = ml + (sw - width) // 2, mt + sh - height - MARGIN
        else:
            x, y = ml + sw - width - MARGIN, mt + MARGIN
        x, y = clamp_to_desktop(mons, x, y, width, height)

        if shape == "rect":
            self.root.geometry(f"+{x}+{y}")
        else:
            self.root.geometry(f"{width}x{height}+{x}+{y}")   # fixed size so the clipped shape never drifts
        self._apply_shape()
        self._round_corners(shape == "rect")
        self.root.after(80, self._apply_shape)               # once more after Tk has settled
        try:
            self.root.attributes("-alpha", self._alpha_cur)
        except tk.TclError:
            pass
        self.root.after(10, self._render_style)
        self.root.after(15, self._draw_progress_bar)

    def apply_theme(self):
        S = self._state()
        P = self._palette(S)
        bg = P["bg"]
        self.root.configure(bg=self._border_color(P, S))
        self._outer_frame.configure(bg=bg)
        self._inner_frame.configure(bg=bg)
        self._timer_row.configure(bg=bg)
        self._sub_row.configure(bg=bg)
        self.style_canvas.configure(bg=bg)
        self.progress_canvas.configure(bg=P["track"])
        self.status_dot.configure(bg=bg)
        self.rem_lbl.configure(bg=bg)
        self.pct_lbl.configure(bg=bg)
        self._last.pop("dot", None)
        self._last.pop("rem", None)
        self._last.pop("pct", None)
        self._render_style()
        self._draw_progress_bar()

    # ── Monitors & window shape ─────────────────────────────────────────────

    def _monitors(self, refresh=False):
        """All connected monitors in virtual-desktop coordinates (primary first). Cached for 1.5 s."""
        now = time.time()
        c = self._mon_cache
        if refresh or c is None or now - c[0] > 1.5:
            try:
                fb = {"l": 0, "t": 0, "r": self.root.winfo_screenwidth(), "b": self.root.winfo_screenheight()}
            except tk.TclError:
                fb = None
            c = self._mon_cache = (now, get_monitors(fb))
        return c[1]

    def _hud_monitor(self):
        mons = self._monitors()
        try:
            i = int(self.prefs.get("monitor", 0) or 0)
        except (TypeError, ValueError):
            i = 0
        return mons[i] if 0 <= i < len(mons) else mons[0]

    def _monitor_index_at(self, x, y):
        mons = self._monitors()
        m = monitor_for_point(mons, x, y)
        return mons.index(m)

    def _apply_shape(self):
        """Clip the HUD window (and its inner card, so the border follows the outline) to the chosen shape."""
        try:
            shape = self.prefs.get("shape", "rect")
            self.root.update_idletasks()
            W, H = self.root.winfo_width(), self.root.winfo_height()
            if W < 8 or H < 8:
                W, H = self.root.winfo_reqwidth(), self.root.winfo_reqheight()
            bw = int(self.prefs.get("border_width", 1))
            wid = self.root.winfo_id()
            hwnd = ctypes.windll.user32.GetParent(wid) if sys.platform == "win32" else 0
            hwnd = hwnd or wid
            poly = shape_poly(shape, W, H) if shape in SHAPE_KEYS else None
            apply_region(hwnd, poly)
            inner = shape_poly(shape, W - 2 * bw, H - 2 * bw) if (poly and bw > 0) else None
            apply_region(self._outer_frame.winfo_id(), inner)
            self._region_sig = (shape, W, H, bw)
        except tk.TclError:
            pass
        except Exception:
            log_error("apply_shape:\n" + traceback.format_exc())

    def _on_root_configure(self, e):
        if e.widget is not self.root:
            return
        sig = self._region_sig
        if sig is not None and (e.width, e.height) != (sig[1], sig[2]):
            self.root.after_idle(self._apply_shape)

    def set_shape(self, key):
        if key not in SHAPE_KEYS:
            return
        self.prefs["shape"] = key
        save_prefs(self.prefs)
        self.apply_geometry()
        self.apply_theme()
        self._render_tab()
        self._snd("style")
        self.root.after(30, self.fx_transition)

    def set_monitor(self, idx):
        """Move the HUD to another screen (keeps the current preset corner, or top-right)."""
        self.prefs["monitor"] = int(idx)
        if self.prefs.get("position") == "custom":
            self.prefs["position"] = "top-right"
        save_prefs(self.prefs)
        self.apply_geometry()
        self._render_tab()
