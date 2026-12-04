"""HUD Studio: window and tabs."""
import tkinter as tk
import traceback

from ...storage import log_error, save_prefs
from ...themes import POP_BODY_H, POP_W, UI
from ...win32 import clamp_to_desktop, monitor_for_point


class StudioWindowMixin:
    # ── HUD Studio: window & tabs ───────────────────────────────────────────

    def _show_popup(self, event=None):
        if self.popup is not None:
            self._close_popup()
            return "break"

        p = tk.Toplevel(self.root)
        p.overrideredirect(True)
        p.attributes("-topmost", True)
        p.update_idletasks()
        self._hide_from_taskbar(p)
        self.popup = p
        p.configure(bg=UI["line"], padx=1, pady=1)

        box = tk.Frame(p, bg=UI["panel"], padx=12, pady=10)
        box.pack(fill="both", expand=True)

        hdr = tk.Frame(box, bg=UI["panel"], cursor="fleur")
        hdr.pack(fill="x", pady=(0, 8))
        ttl = tk.Label(hdr, text="✦  HUD Studio", fg=UI["text"], bg=UI["panel"], cursor="fleur",
                       font=("Segoe UI", 11, "bold"))
        ttl.pack(side="left")
        grip = tk.Label(hdr, text="⠿  drag", fg=UI["muted"], bg=UI["panel"], cursor="fleur", font=("Segoe UI", 7))
        grip.pack(side="left", padx=(8, 0))
        for wdg in (p, box, hdr, ttl, grip):               # drag the window by its title area or its frame
            wdg.bind("<ButtonPress-1>", self._pop_drag_start, add="+")
            wdg.bind("<B1-Motion>", self._pop_drag_move, add="+")
            wdg.bind("<ButtonRelease-1>", self._pop_drag_end, add="+")
        for wdg in (hdr, ttl, grip):
            wdg.bind("<Double-Button-1>", self._pop_reset_pos, add="+")
        tk.Button(hdr, text="✕", command=self._close_popup, bg=UI["card"], fg=UI["muted"], bd=0,
                  activebackground=UI["bad"], activeforeground="#ffffff",
                  font=("Segoe UI", 9, "bold"), cursor="hand2", padx=7, pady=1).pack(side="right")
        tk.Button(hdr, text="🎲 Surprise me", command=self.surprise_me, bg=UI["card"], fg="#f0abfc", bd=0,
                  activebackground=UI["btn_hi"], activeforeground="#f0abfc",
                  font=("Segoe UI", 8, "bold"), cursor="hand2", padx=8, pady=1).pack(side="right", padx=6)

        tabs = tk.Frame(box, bg=UI["panel"])
        tabs.pack(fill="x", pady=(0, 8))
        self._tab_btns = {}
        for key, label in self.TABS:
            b = tk.Button(tabs, text=label, command=lambda k=key: self._switch_tab(k), bd=0, relief="flat",
                          font=("Segoe UI", 7, "bold"), cursor="hand2", pady=4, padx=0,
                          activebackground=UI["btn_hi"])
            b.pack(side="left", expand=True, fill="x", padx=1)
            self._tab_btns[key] = b

        self._tab_body = tk.Frame(box, bg=UI["panel"], width=POP_W - 26,
                                  height=min(POP_BODY_H, max(240, self.root.winfo_screenheight() - 330)))
        self._tab_body.pack_propagate(False)
        self._tab_body.pack(fill="x")

        r1 = tk.Frame(box, bg=UI["panel"])
        r1.pack(fill="x", pady=(8, 3))
        self._btn(r1, "🕒 Set Arrival Time…", self._set_manual_entry_time, fg=UI["accent"],
                  font=("Segoe UI", 8)).pack(side="left", fill="x", expand=True, padx=(0, 2))
        self._btn(r1, "🔄 Reset Day", lambda: [self._reset_today(), self._close_popup()], fg="#fb923c",
                  font=("Segoe UI", 8)).pack(side="right", fill="x", expand=True, padx=(2, 0))

        r2 = tk.Frame(box, bg=UI["panel"])
        r2.pack(fill="x")
        self._btn_pause = tk.Button(
            r2, text="⏸ Pause Timer" if self._active() else "▶ Resume Timer",
            command=lambda: self._toggle_pause(p),
            bg="#0284c7" if not self._active() else "#334155", fg="#ffffff", bd=0,
            activebackground="#0369a1", font=("Segoe UI", 8, "bold"), cursor="hand2", pady=5)
        self._btn_pause.pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Button(r2, text="✖ Quit", command=self._quit, bg=UI["bad"], fg="#ffffff", bd=0,
                  activebackground="#b91c1c", font=("Segoe UI", 8, "bold"), cursor="hand2",
                  pady=5).pack(side="right", fill="x", expand=True, padx=(3, 0))

        self._render_tab()
        self._keep_on_top()            # become TOPMOST *before* placing: doing it afterwards snaps Tk's position to 0,0
        p.update_idletasks()
        self._place_popup(p, event)
        for ms in (40, 160):           # belt and braces: re-place once the window is really on screen
            p.after(ms, lambda: self._place_popup(p) if (self.popup is p and not getattr(self, "_pop_moved", False)) else None)
        p.bind_all("<MouseWheel>", self._popup_wheel)
        self._snd("tab")
        return "break"

    def _place_popup(self, p, event=None):
        p.update_idletasks()
        pw, ph = p.winfo_reqwidth(), p.winfo_reqheight()
        hx, hy = self.root.winfo_x(), self.root.winfo_y()
        hw, hh = self.root.winfo_width(), self.root.winfo_height()
        m = monitor_for_point(self._monitors(refresh=True), hx + hw / 2, hy + hh / 2)   # the HUD's own screen
        ml, mt, mr, mb = m["l"], m["t"], m["r"], m["b"]
        if hx - pw - 8 >= ml:
            x = hx - pw - 8                          # prefer the left of the HUD…
        elif hx + hw + 8 + pw <= mr:
            x = hx + hw + 8                          # …else the right…
        else:
            x = max(ml, min(hx, mr - pw))            # …else overlap it
        y = max(mt, min(hy, mb - ph - 40))
        sp = self.prefs.get("popup_pos")                       # where the user last dropped it
        if isinstance(sp, (list, tuple)) and len(sp) == 2:
            try:
                x, y = clamp_to_desktop(self._monitors(refresh=True), int(sp[0]), int(sp[1]), pw, ph)
            except Exception:
                pass
        p.geometry(f"+{x}+{y}")

    def _pop_drag_start(self, e):
        p = self.popup
        if p is None:
            return
        self._pop_off = (e.x_root - p.winfo_x(), e.y_root - p.winfo_y())
        self._pop_moved = False

    def _pop_drag_move(self, e):
        p = self.popup
        off = getattr(self, "_pop_off", None)
        if p is None or off is None:
            return
        x, y = e.x_root - off[0], e.y_root - off[1]
        if not self._pop_moved and abs(x - p.winfo_x()) + abs(y - p.winfo_y()) < 3:
            return
        self._pop_moved = True
        pw, ph = p.winfo_width(), p.winfo_height()
        x, y = clamp_to_desktop(self._monitors(), x, y, pw, ph)
        p.geometry(f"+{x}+{y}")

    def _pop_drag_end(self, e):
        p = self.popup
        if p is not None and getattr(self, "_pop_moved", False):
            self.prefs["popup_pos"] = [p.winfo_x(), p.winfo_y()]
            save_prefs(self.prefs)
        self._pop_off = None
        self._pop_moved = False

    def _pop_reset_pos(self, e=None):
        """Double-click the title: put the Studio back next to the HUD."""
        self.prefs["popup_pos"] = None
        save_prefs(self.prefs)
        if self.popup is not None:
            self._place_popup(self.popup)
        return "break"

    NO_SCROLL_TABS = {"days"}          # tabs that always fit: no scrollbar, no wheel scrolling

    def _popup_wheel(self, e):
        try:
            if self.popup is None or self._popup_tab in self.NO_SCROLL_TABS:
                return
            w = self.popup.winfo_containing(e.x_root, e.y_root)
            if w is None or not str(w).startswith(str(self.popup)):
                return
            cv = getattr(self, "_scroll_cv", None)
            if cv is not None and cv.winfo_exists():
                cv.yview_scroll(-1 if e.delta > 0 else 1, "units")
                self._scroll_pos[self._popup_tab] = cv.yview()[0]
        except tk.TclError:
            pass

    def _draw_scrollbar(self, a, b):
        bar = getattr(self, "_scroll_bar", None)
        try:
            if bar is None or not bar.winfo_exists():
                return
            bar.delete("all")
            hh = bar.winfo_height()
            a, b = float(a), float(b)
            if b - a < 0.999:
                bar.create_rectangle(0, hh * a, 4, hh * b, fill=UI["accent"], outline="")
        except tk.TclError:
            pass

    def _close_popup(self):
        if self.popup is not None:
            try:
                self.popup.unbind_all("<MouseWheel>")
            except Exception:
                pass
            try:
                self.popup.destroy()
            except Exception:
                pass
        self.popup = None

    def _switch_tab(self, key):
        self._snd("tab")
        self._popup_tab = key
        self._render_tab()

    def _render_tab(self):
        p = self.popup
        if p is None:
            return
        try:
            if not p.winfo_exists():
                self.popup = None
                return
            for k, b in self._tab_btns.items():
                sel = k == self._popup_tab
                b.config(bg=UI["accent"] if sel else UI["btn"], fg="#06121f" if sel else UI["text"])
            for ch in self._tab_body.winfo_children():
                ch.destroy()
            holder = tk.Frame(self._tab_body, bg=UI["panel"])
            holder.pack(fill="both", expand=True)
            bar = tk.Canvas(holder, width=4, bg=UI["panel"], highlightthickness=0, bd=0)
            bar.pack(side="right", fill="y", padx=(2, 0))
            cv = tk.Canvas(holder, bg=UI["panel"], highlightthickness=0, bd=0)
            cv.pack(side="left", fill="both", expand=True)
            inner = tk.Frame(cv, bg=UI["panel"])
            win = cv.create_window(0, 0, window=inner, anchor="nw")
            cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
            self._scroll_cv, self._scroll_bar = cv, bar
            cv.configure(yscrollcommand=self._draw_scrollbar)
            getattr(self, "_tab_" + self._popup_tab)(inner)
            inner.update_idletasks()
            if self._popup_tab in self.NO_SCROLL_TABS:
                bar.pack_forget()                                     # no scrollbar on this tab
                cv.configure(scrollregion=(0, 0, 1, 1))               # nothing to scroll
                return
            cv.configure(scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
            cv.yview_moveto(self._scroll_pos.get(self._popup_tab, 0.0))
            self._draw_scrollbar(*cv.yview())
        except tk.TclError:
            pass
        except Exception:
            log_error("render_tab:\n" + traceback.format_exc())
