"""Colour themes, fonts and the Studio palette."""


PINKS = ["#ffb7d5", "#ff8fc0", "#ffd6e8", "#ff9ecb"]

# ── Themes (fg → fg2 forms the gradient used by rings, bars, flips, etc.) ───
THEMES = {
    "green":   {"name": "Cyber Emerald", "fg": "#00ff88", "fg2": "#00e5ff", "slider_color": "#00e5ff",
                "bg": "#0a0f0d", "border": "#1b2e24", "accent": "#00e676", "bar_track": "#14241c"},
    "blue":    {"name": "Neon Cyan",     "fg": "#00e5ff", "fg2": "#7c4dff", "slider_color": "#ffb703",
                "bg": "#060d17", "border": "#1b3552", "accent": "#00b0ff", "bar_track": "#0f2338"},
    "amber":   {"name": "Sunset Amber",  "fg": "#ffb703", "fg2": "#ff5e3a", "slider_color": "#00ff88",
                "bg": "#120d04", "border": "#38290f", "accent": "#fb8500", "bar_track": "#291c0a"},
    "purple":  {"name": "Violet Glow",   "fg": "#e056fd", "fg2": "#6c5ce7", "slider_color": "#00e5ff",
                "bg": "#100817", "border": "#351e4d", "accent": "#be2edd", "bar_track": "#251438"},
    "white":   {"name": "Minimal Slate", "fg": "#ffffff", "fg2": "#7dd3fc", "slider_color": "#38bdf8",
                "bg": "#0f172a", "border": "#334155", "accent": "#94a3b8", "bar_track": "#1e293b"},
    "crimson": {"name": "Crimson Dusk",  "fg": "#ff4d6d", "fg2": "#ff9e00", "slider_color": "#ffd166",
                "bg": "#140508", "border": "#42141e", "accent": "#ff0054", "bar_track": "#2b0d14"},
    "lime":    {"name": "Electric Lime", "fg": "#c6ff00", "fg2": "#00ff9d", "slider_color": "#00ff9d",
                "bg": "#0b0f02", "border": "#2f4205", "accent": "#aeea00", "bar_track": "#172106"},
    "magenta": {"name": "Hot Magenta",   "fg": "#ff00c8", "fg2": "#ff7a00", "slider_color": "#ff7a00",
                "bg": "#14000f", "border": "#4a0a3a", "accent": "#ff2bd6", "bar_track": "#2b0522"},
    "aurora":  {"name": "Aurora",        "fg": "#5cffb1", "fg2": "#b46bff", "slider_color": "#38d9ff",
                "bg": "#050b14", "border": "#12304a", "accent": "#5cffb1", "bar_track": "#0b1c2e"},
    "ocean":   {"name": "Deep Ocean",    "fg": "#4fc3ff", "fg2": "#00ffd5", "slider_color": "#00ffd5",
                "bg": "#02101c", "border": "#0b3552", "accent": "#00b8ff", "bar_track": "#062235"},
    "sunset":  {"name": "Miami Sunset",  "fg": "#ff9e3d", "fg2": "#ff2e93", "slider_color": "#ff2e93",
                "bg": "#170810", "border": "#4d1a2e", "accent": "#ff6a3d", "bar_track": "#2d1020"},
    "vapor":   {"name": "Vaporwave",     "fg": "#ff71ce", "fg2": "#01cdfe", "slider_color": "#05ffa1",
                "bg": "#12082a", "border": "#3a1f6b", "accent": "#b967ff", "bar_track": "#231150"},
    "tokyo":   {"name": "Neon Tokyo",    "fg": "#ff3860", "fg2": "#00f0ff", "slider_color": "#fff200",
                "bg": "#07070f", "border": "#2a1f4a", "accent": "#ff3860", "bar_track": "#14142a"},
    "lava":    {"name": "Molten Lava",   "fg": "#ff5a1f", "fg2": "#ffd400", "slider_color": "#ffd400",
                "bg": "#160604", "border": "#4a1a0a", "accent": "#ff3d00", "bar_track": "#2c0f08"},
    "mint":    {"name": "Ice Mint",      "fg": "#7dffe0", "fg2": "#9ad7ff", "slider_color": "#ffffff",
                "bg": "#061412", "border": "#134a42", "accent": "#3dffc8", "bar_track": "#0c2924"},
    "gold":    {"name": "Royal Gold",    "fg": "#ffd86b", "fg2": "#ff9d00", "slider_color": "#fff3b0",
                "bg": "#0f0b02", "border": "#4a3a0a", "accent": "#ffc400", "bar_track": "#231a05"},
    "matrix":  {"name": "Matrix",        "fg": "#39ff14", "fg2": "#0f9d0f", "slider_color": "#b6ff9e",
                "bg": "#000a00", "border": "#0a3a0a", "accent": "#00ff41", "bar_track": "#021a02"},
    "candy":   {"name": "Cotton Candy",  "fg": "#ff9ff3", "fg2": "#54a0ff", "slider_color": "#feca57",
                "bg": "#14102a", "border": "#3b3470", "accent": "#ff6bcb", "bar_track": "#231d4d"},
    # ── v5 anime themes ─────────────────────────────────────────────────────
    "sakura":  {"name": "Sakura Blossom", "fg": "#ff9ccf", "fg2": "#ffd1e6", "slider_color": "#ff6fb1",
                "bg": "#160a12", "border": "#4a2038", "accent": "#ff7fbf", "bar_track": "#2b1423"},
    "moonlit": {"name": "Midnight Moon",  "fg": "#dbe7ff", "fg2": "#8aa4ff", "slider_color": "#b8c9ff",
                "bg": "#070b1c", "border": "#1f2a5a", "accent": "#9db4ff", "bar_track": "#10173a"},
    "kitsune": {"name": "Kitsune Fire",   "fg": "#ff8a3d", "fg2": "#ff3d71", "slider_color": "#ffd166",
                "bg": "#130806", "border": "#4d1f12", "accent": "#ff6a2b", "bar_track": "#2a120c"},
    "mecha":   {"name": "Mecha Unit",     "fg": "#a66bff", "fg2": "#7dff6b", "slider_color": "#ff9d2e",
                "bg": "#0c0716", "border": "#32205a", "accent": "#ff9d2e", "bar_track": "#1b1130"},
    "spirit":  {"name": "Forest Spirit",  "fg": "#8dffb0", "fg2": "#e6ff9a", "slider_color": "#c6ffd8",
                "bg": "#04110a", "border": "#154a2c", "accent": "#5cff98", "bar_track": "#0a2415"},
    "samurai": {"name": "Samurai Ink",    "fg": "#f5f5f5", "fg2": "#e63946", "slider_color": "#e63946",
                "bg": "#0a0a0a", "border": "#3a1015", "accent": "#e63946", "bar_track": "#1c1c1c"},
    "idol":    {"name": "Cyber Idol",     "fg": "#35f2ff", "fg2": "#ff4fd8", "slider_color": "#fff25c",
                "bg": "#0a0720", "border": "#2f1a6b", "accent": "#ff4fd8", "bar_track": "#171046"},
    "starlit": {"name": "Starlight Magic", "fg": "#ffe27a", "fg2": "#c58bff", "slider_color": "#7be0ff",
                "bg": "#0d0a22", "border": "#3a2d73", "accent": "#ffd23d", "bar_track": "#1b1546"},
}
PAUSED_FG     = "#94a3b8"
TARGET_MET_FG = "#ffd700"
TARGET_MET_FG2 = "#ff9d00"
WAIT_TEXT     = "WAIT 9AM"

BAR_COLORS = [
    "#00ff88", "#00e5ff", "#38bdf8", "#7c4dff", "#e056fd", "#ff2a85",
    "#ff4d6d", "#ff6b6b", "#ff9e00", "#ffd400", "#c6ff00", "#ffffff",
]

FONTS = [
    "Consolas", "Cascadia Mono", "Bahnschrift", "Segoe UI",
    "Impact", "Lucida Console", "Courier New", "Arial Black",
]

FONT_LABELS = {"Cascadia Mono": "Cascadia", "Lucida Console": "Lucida", "Courier New": "Courier",
               "Arial Black": "Arial Blk", "Bahnschrift": "Bahn"}

TEXTURES = ["none", "grid", "scan", "dots"]

FLIP_ANIM_SECS   = 0.22    # duration of a single flip-card transition

# ── Studio (settings) palette ───────────────────────────────────────────────
UI = {
    "panel": "#0b1120", "card": "#151f33", "line": "#2a3a55",
    "text": "#f1f5f9", "muted": "#8b9bb4", "accent": "#38bdf8",
    "btn": "#1f2d44", "btn_hi": "#2c3e5d", "good": "#22c55e",
    "warn": "#f59e0b", "bad": "#dc2626",
}
POP_W, POP_BODY_H = 388, 428
