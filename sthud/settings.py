"""Default preferences."""


# ── Preferences ─────────────────────────────────────────────────────────────
DEFAULT_PREFS = {
    # placement / size
    "position":       "top-right",
    "custom_x":       None,
    "custom_y":       None,
    "scale":          1.0,
    "opacity":        0.92,
    "shape":          "rect",        # window silhouette (see hud_window.SHAPE_DEFS)
    "monitor":        0,             # which screen the preset corners refer to (0 = primary)
    # look
    "theme":          "green",
    "clock_style":    "digital",
    "font":           "Consolas",
    "glow":           True,
    "texture":        "none",        # none | grid | scan | dots
    "rainbow":        False,
    "rainbow_speed":  0.08,
    "gradient_bar":   True,
    "border_width":   1,
    "border_pulse":   True,
    "custom_fg":      None,
    "custom_accent":  None,
    "custom_bg":      None,
    "custom_border":  None,
    "slider_color":   None,
    # content
    "show_slider":    True,
    "show_remaining": True,
    "show_percent":   True,
    "show_dot":       True,
    "hour_ticks":     True,
    "display_mode":   "elapsed",     # elapsed | remaining
    "time_format":    "hms",         # hms | hm | label
    # goal & fun
    "target_minutes": 510,
    "celebrate":      True,
    "shenron_rude":   False,         # Shenron's order is "Go home, bitch!" instead of "Go home!"
    # behaviour
    "idle_fade":      False,
    "idle_opacity":   0.30,
    # v5: VFX
    "ambient":        "sparkles",    # none | sparkles | sakura | snow | embers | bubbles | fireflies | matrix | focus
    "celebrate_style": "random",     # random | confetti | fireworks | sakura | burst
    "finale": True,                  # big themed scene (matching the clock) when the target is met
    "glitch":         True,
    "ripple":         True,
    "shake":          True,
    "toasts":         True,
    # v5: SFX
    "sfx":            True,
    "sfx_ui":         True,
    "sfx_pack":       "anime",       # anime | retro | soft | scifi
    "sfx_volume":     0.6,
    # v5: automation
    "hour_chime":     True,
    "almost_alert":   True,
    "milestones":     True,          # a themed moment on the clock at 25, 50 and 75% of the target
    "break_minutes":  0,             # eye-rest reminder every N tracked minutes (0 = off)
    "auto_cycle_min": 0,             # auto-rotate clock style every N minutes (0 = off)
    # v5.2: days off & lock screen
    "auto_weekend":   False,         # treat every Sat/Sun as a weekend day off
    "count_lock_time": False,        # keep counting floor time while the PC is locked (Win+L)
    "auto_update":    True,          # check GitHub Releases and download new versions automatically
    "auto_restart":   True,          # restart by itself to install a downloaded update (packaged app)
    "resume_state":   None,          # (internal) paused / hidden state carried across that restart
    "update_last_check": 0,          # (internal) epoch seconds of the last update check
    "legacy_startup_migrated": False,  # (internal) replaced the old Startup-folder shortcut once
    "popup_pos":      None,          # where you last dropped the Studio window (None = next to the HUD)
    "hq_last":        {},            # yesterday's Haikyuu match (so today's differs)
    "caption_mode":   "eta",         # line under the time: eta | of | left
    "style_cat":      "all",         # Studio > Clock: which category is listed
    "favs":           [],            # favourite clock styles (right-click a style, or the ☆ button)
    "cycle_favs_only": False,        # rotate / cycle only through the favourites
    "daily_style":    "off",         # new clock style every day: off | random | favs
    "anim_fps":       15,            # animation smoothness: 15 smooth | 10 balanced | 5 eco
}

MARGIN         = 12
SNAP_PX        = 14
