"""The HUD application object."""
import queue
import threading
import time
import tkinter as tk

from .. import config
from .daysoff import DaysOffMixin
from .drawing import DrawingMixin
from .events import EventsMixin
from .interaction import InteractionMixin
from .layout import LayoutMixin
from .prefs import PrefsMixin
from .progress import ProgressMixin
from .state import StateMixin
from .studio.tab_app import AppTabMixin
from .studio.tab_clock import ClockTabMixin
from .studio.tab_colors import ColorsTabMixin
from .studio.tab_days import DaysTabMixin
from .studio.tab_fx import FxTabMixin
from .studio.tab_goal import GoalTabMixin
from .studio.tab_layout import LayoutTabMixin
from .studio.tab_logs import LogsTabMixin
from .studio.tab_stats import StatsTabMixin
from .studio.widgets import StudioWidgetsMixin
from .studio.window import StudioWindowMixin
from .ticks import TicksMixin
from .tracking import TrackingMixin
from .tray import TrayMixin
from .updates import UpdatesMixin
from .windows import WindowsMixin
from ..clocks import ClockSkins
from ..config import IST, SFX_DIR, _set_target
from ..daylog import daily_log
from ..finales import FinaleMixin
from ..fx import FxMixin
from ..optional import HAS_TRAY
from ..sound import Sfx
from ..milestones import milestone_stage
from ..storage import (
    archive_old_months, ist_now, load_data, load_days_off, load_prefs, save_prefs, set_auto_weekend, today_key,
)
from ..updater import Updater
from ..watcher import SessionWatcher


class ScreenTimeHUD(
        ClockSkins, FxMixin, FinaleMixin,
        StateMixin,
        LayoutMixin,
        PrefsMixin,
        ProgressMixin,
        DaysOffMixin,
        TrayMixin,
        UpdatesMixin,
        AppTabMixin,
        WindowsMixin,
        TrackingMixin,
        EventsMixin,
        DrawingMixin,
        InteractionMixin,
        StudioWidgetsMixin,
        StudioWindowMixin,
        ClockTabMixin,
        ColorsTabMixin,
        LayoutTabMixin,
        FxTabMixin,
        GoalTabMixin,
        DaysTabMixin,
        StatsTabMixin,
        LogsTabMixin,
        TicksMixin):
    """The application: every feature lives in one of the mixins above."""

    def __init__(self):
        self.prefs      = load_prefs()
        _set_target(self.prefs.get("target_minutes", 510))
        load_days_off()
        set_auto_weekend(self.prefs.get("auto_weekend", False))
        self._lock      = threading.RLock()
        self._running   = True
        self._man_pause = False
        self._seg_start = None      # UTC datetime; None = not running
        self._sleep_dt  = None      # UTC datetime when sleep began
        self._lock_dt   = None      # UTC datetime when Win+L lock began
        self._lock_counted = False  # is the current lock counted as floor time?
        self._locked    = False     # screen is locked (Win+L / sign-out)
        self._asleep    = False     # PC is asleep
        self._away      = None      # the open lock / sleep period {"kind", "from"}
        self._clean_exit    = False
        self._export_busy   = False
        self._export_warned = False
        self._last_export_t = 0.0
        self._last_ckpt = 0.0       # time of the last heartbeat write
        self._cal_ym    = None      # (year, month) shown in the Days tab
        self._day_brush = "leave"   # what tapping a calendar day does

        # ── Load + archive ──────────────────────────────────────────────────
        self._data = load_data()
        self._data = archive_old_months(self._data)
        self._recover_unclean_exit()          # old 30 s checkpoints (v5)
        self._recover_unclean()               # heartbeat of a power cut / crash
        self._apply_eod_rule()

        key = today_key()
        if not isinstance(self._data.get(key), dict):
            self._data[key] = {"elapsed": 0.0, "segments": []}
        self._key = key
        self._day = self._data[key]
        self._init_day_fields(self._day)
        self._ensure_voyage()                 # One Piece voyage for today (picked at first login)
        self._ensure_hq_match()               # today's Haikyuu fixture (teams / tournament / winner)
        self._note_session_start()            # Windows logon time, PC-off gap, HUD start
        _sod = self._pick_daily_style()       # optional: a new clock style every day
        if _sod:
            self.prefs["clock_style"] = _sod
            save_prefs(self.prefs)
        self._persist()

        # "PC on today" counts from the moment you logged on
        n = ist_now()
        _fl = daily_log.parse_ts(self._day.get("first_login_ist"))
        self._day_start = _fl.replace(tzinfo=IST) if _fl and _fl <= n.replace(tzinfo=None) else n

        # ── Visual state ────────────────────────────────────────────────────
        self.popup        = None
        self._popup_tab   = "clock"
        self._drag_offset = (0, 0)
        self._dragged     = False
        self._anim_state  = {}      # per-style animation state (flip cards, gauge needle, ...)
        self._fx_init()             # particles, ambient layers, toasts, shake, glitch
        self._flash_until = 0.0
        self._scroll_pos  = {}      # per-tab scroll position inside HUD Studio
        self._last_cycle  = time.time()
        self.snd          = Sfx(SFX_DIR, lambda: self.prefs)
        self.snd.pregen()
        self._font_cache  = {}
        self._fit_cache   = {}
        self._arch_cache  = {}
        self._last        = {}      # change-detection cache for widget updates
        self._mon_cache   = None    # (timestamp, monitor list)
        self._region_sig  = None    # last applied window-shape region
        self._last_bar_t  = 0.0
        self._alpha_cur   = float(self.prefs.get("opacity", 0.92))
        self._celebrated  = self._elapsed() >= config.TARGET_SECONDS
        _el0              = self._elapsed()
        self._last_hour   = int(_el0 // 3600)
        _bm               = int(self.prefs.get("break_minutes", 0)) * 60
        self._last_break  = int(_el0 // _bm) if _bm else 0
        self._warned      = _el0 >= 0.9 * config.TARGET_SECONDS
        self._milestone   = milestone_stage(_el0 / config.TARGET_SECONDS)     # a restart never replays one

        # ── Build HUD UI ────────────────────────────────────────────────────
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = self._on_tk_error

        # Tray-only: borderless, and flagged as a tool window BEFORE it is first
        # shown so Windows never creates a taskbar button / Alt+Tab entry.
        self.root.overrideredirect(True)
        self.root.update_idletasks()
        self._hide_from_taskbar(self.root)
        self.root.deiconify()
        self._hide_from_taskbar(self.root)
        self.root.attributes("-topmost", True)
        self.root.bind("<Map>", lambda e: self._hide_from_taskbar(self.root) if e.widget is self.root else None, add="+")
        self.root.after(3000, self._taskbar_guard)

        # Outer card (root bg doubles as the glowing border)
        self._outer_frame = tk.Frame(self.root, bd=0)
        self._outer_frame.pack(fill="both", expand=True)

        self._inner_frame = tk.Frame(self._outer_frame, padx=3, pady=2)
        self._inner_frame.pack(fill="both", expand=True)

        # 1. Timer row: clock-style canvas + status dot
        self._timer_row = tk.Frame(self._inner_frame)
        self.style_canvas = tk.Canvas(self._timer_row, bd=0, highlightthickness=0)
        self.status_dot = tk.Label(self._timer_row, text="●", font=("Segoe UI", 7, "bold"))

        # 2. Progress bar
        self.progress_canvas = tk.Canvas(self._inner_frame, height=4, bd=0, highlightthickness=0)

        # 3. Sub-row: remaining + percent
        self._sub_row = tk.Frame(self._inner_frame)
        self.rem_lbl = tk.Label(self._sub_row, text="Left: 08:30:00", font=("Segoe UI", 7))
        self.pct_lbl = tk.Label(self._sub_row, text="0%", font=("Segoe UI", 7, "bold"))

        all_widgets = [
            self.root, self._outer_frame, self._inner_frame,
            self._timer_row, self.style_canvas, self.status_dot,
            self.progress_canvas, self._sub_row, self.rem_lbl, self.pct_lbl,
        ]
        for w in all_widgets:
            w.bind("<Button-3>",        self._show_popup)
            w.bind("<ButtonPress-1>",   self._drag_start)
            w.bind("<B1-Motion>",       self._drag_move)
            w.bind("<ButtonRelease-1>", self._drag_end)
            w.bind("<MouseWheel>",      self._on_wheel)
            w.bind("<ButtonPress-2>",   self._on_middle_click)
            w.bind("<Double-Button-1>", self._on_double)

        self._layout_widgets()
        self.apply_theme()
        self.apply_geometry()
        self.root.bind("<Configure>", self._on_root_configure, add="+")

        # ── Background threads ──────────────────────────────────────────────
        SessionWatcher(
            on_lock     = self._on_lock,
            on_unlock   = self._on_unlock,
            on_sleep    = self._on_sleep,
            on_wake     = self._on_wake,
            on_shutdown = self._shutdown,
        ).start()

        self.tray = None
        self._overlay_hidden = False                 # hidden from the tray menu (timer keeps running)
        self._tray_q = queue.Queue()                 # tray callbacks run on the Tk thread via this queue
        self._auto_job, self._auto_deadline, self._auto_failed = None, 0.0, ""     # automatic update restart
        restore_hidden = self._consume_resume_state()
        # the tray menu asks the updater for pending versions, so it has to exist before the tray thread starts
        self.updater = Updater(lambda kind: self._tray_post(lambda: self._on_update_event(kind)))
        threads = [self._hour_loop]
        if HAS_TRAY:
            threads.append(self._tray_loop)

        for fn in threads:
            threading.Thread(target=fn, daemon=True).start()

        import atexit
        atexit.register(lambda: self._shutdown("exit"))

        # Start counting immediately if past 9 AM (and today is not a day off / locked)
        self._resume_if_allowed()
        self._export_daily_log()              # refresh logs/daily_log.* at startup

        self._tick()
        self.root.after(0, self._anim_tick)
        self.root.after(200, self._drain_tray)
        self.root.after(25_000, self._upd_tick)                  # first update check shortly after start
        self.root.after(120_000, self.updater.cleanup_old)       # the previous exe is no longer needed
        self.root.after(1500, self._first_run_tasks)
        if restore_hidden:
            self.root.after(800, self._restore_hidden)
        self.root.after(700, self._welcome)
