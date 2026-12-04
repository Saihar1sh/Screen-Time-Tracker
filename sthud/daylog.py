"""The daily logbook: summaries and the txt / xlsx / csv writers."""
import csv
import ctypes
import json
import os
import re
import types
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import IST
from .storage import today_key
from .util import hms


TS_FMT = "%Y-%m-%d %H:%M:%S IST"
MIN_AWAY_S = 30            # lock blips shorter than this are hidden from reports

KIND_LABEL = {
    "lock": "Locked", "sleep": "Sleep", "logoff": "Signed out",
    "off": "PC off", "paused": "Paused", "away": "Away",
}
LOCKISH = ("lock", "sleep", "logoff", "away")     # counted as "locked / away"

# why-codes of the old (v5) segment log -> away kind of the gap that follows
_LEGACY_KIND = {
    "lock/logoff": "lock", "lock": "lock", "logoff": "logoff", "sleep": "sleep",
    "shutdown": "off", "manual_pause": "paused", "idle_auto_pause": "paused",
    "quit": "off", "app_quit": "off", "exit": "off", "recovered": "off", "power_loss_recovered": "off",
    # not a real gap: the work segment was just split here
    "month_archive": None, "midnight": None, "reset": None,
    "manual_entry_adjustment": None, "manual_entry_backfill": None,
}


# ── Time helpers ─────────────────────────────────────────────────────────────

def parse_ts(s):
    """'2026-11-24 09:00:06 IST' -> naive datetime (IST wall-clock), or None."""
    if not s:
        return None
    try:
        return datetime.strptime(s, TS_FMT)
    except (ValueError, TypeError):
        return None


def fmt_ts(dt):
    return dt.strftime(TS_FMT)


def dur_text(secs):
    """39m 7s / 1h 05m / 45s - compact and human."""
    secs = max(0, int(round(secs or 0)))
    h, r = divmod(secs, 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s" if s else f"{m}m"
    return f"{s}s"


def clock(dt, day=None):
    """HH:MM:SS, with ' (+1d)' when dt falls on a later date than `day`."""
    if dt is None:
        return "-"
    out = dt.strftime("%H:%M:%S")
    if day is not None and dt.date() > day:
        out += f" (+{(dt.date() - day).days}d)"
    return out


def session_logon_time_ist():
    """Real Windows logon time of the current session (aware IST datetime) or None."""
    try:
        class WTSINFOW(ctypes.Structure):
            _fields_ = [
                ("State", ctypes.c_int), ("SessionId", wintypes.DWORD),
                ("IncomingBytes", wintypes.DWORD), ("OutgoingBytes", wintypes.DWORD),
                ("IncomingFrames", wintypes.DWORD), ("OutgoingFrames", wintypes.DWORD),
                ("IncomingCompressedBytes", wintypes.DWORD), ("OutgoingCompressedBytes", wintypes.DWORD),
                ("WinStationName", ctypes.c_wchar * 32), ("Domain", ctypes.c_wchar * 17),
                ("UserName", ctypes.c_wchar * 21),
                ("ConnectTime", ctypes.c_int64), ("DisconnectTime", ctypes.c_int64),
                ("LastInputTime", ctypes.c_int64), ("LogonTime", ctypes.c_int64),
                ("CurrentTime", ctypes.c_int64),
            ]
        wts = ctypes.windll.wtsapi32
        buf = ctypes.c_void_p()
        n = wintypes.DWORD()
        # 0xFFFFFFFF = WTS_CURRENT_SESSION, 24 = WTSSessionInfo
        if not wts.WTSQuerySessionInformationW(None, 0xFFFFFFFF, 24, ctypes.byref(buf), ctypes.byref(n)):
            return None
        try:
            info = ctypes.cast(buf, ctypes.POINTER(WTSINFOW)).contents
            ft = info.LogonTime
        finally:
            wts.WTSFreeMemory(buf)
        if not ft:
            return None
        utc = datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=ft // 10)
        return utc.astimezone(IST)
    except Exception:
        return None


# ── Deriving lock periods for days logged by the old version ─────────────────

def derive_away_from_segments(segs):
    """Old data has no lock log: infer it from the gaps between work segments."""
    out = []
    ordered = sorted((s for s in segs if parse_ts(s.get("from")) and parse_ts(s.get("to"))),
                     key=lambda s: parse_ts(s["from"]))
    for a, b in zip(ordered, ordered[1:]):
        t0, t1 = parse_ts(a["to"]), parse_ts(b["from"])
        gap = (t1 - t0).total_seconds()
        if gap < MIN_AWAY_S:
            continue
        kind = _LEGACY_KIND.get(a.get("why"), "away")
        if kind is None:
            continue
        out.append({"kind": kind, "from": fmt_ts(t0), "to": fmt_ts(t1),
                    "duration_s": round(gap, 1), "derived": True})
    return out


def away_from_events(entry):
    """v5.2 days keep lock_events / sleep_events (written on unlock / wake): turn them into away periods."""
    out = []
    for e in entry.get("lock_events") or []:
        if parse_ts(e.get("lock_start")) and parse_ts(e.get("lock_end")):
            rec = {"kind": "lock", "from": e["lock_start"], "to": e["lock_end"],
                   "duration_s": e.get("duration_s", 0), "ended_by": "unlock"}
            if e.get("counted"):
                rec["counted"] = True
            out.append(rec)
    for e in entry.get("sleep_events") or []:
        if parse_ts(e.get("sleep_start")) and parse_ts(e.get("sleep_end")):
            out.append({"kind": "sleep", "from": e["sleep_start"], "to": e["sleep_end"],
                        "duration_s": e.get("duration_s", 0), "ended_by": "wake"})
    return out


def legacy_away(entry):
    """Lock periods of a day that has no 'away' list: recorded events first, else inferred from gaps."""
    return away_from_events(entry) or derive_away_from_segments(
        [s for s in entry.get("segments", []) if isinstance(s, dict)])


# ── Per-day summary ──────────────────────────────────────────────────────────

def summarize_day(key, entry, target_s, live=False, now=None, live_elapsed=None):
    """
    Normalise one day entry into a flat dict used by every report.

    live=True  -> this is today's running entry (end of day is 'now', the open
                  lock period, if any, counts up to `now`).
    """
    try:
        date = datetime.strptime(key, "%Y-%m-%d")
    except ValueError:
        date = None
    now = now or datetime.now(IST).replace(tzinfo=None)
    segs = [s for s in entry.get("segments", []) if isinstance(s, dict)]
    seg_dt = sorted((parse_ts(s.get("from")), parse_ts(s.get("to"))) for s in segs
                    if parse_ts(s.get("from")) and parse_ts(s.get("to")))
    notes = []

    work_s = float(live_elapsed if live_elapsed is not None else entry.get("elapsed", 0.0) or 0.0)
    work_s += float(entry.get("carried_elapsed", 0) or 0)       # worked before an end-of-day reset

    # first login
    first = parse_ts(entry.get("first_login_ist"))
    first_src = entry.get("first_login_src", "")
    if first is None and seg_dt:
        first, first_src = seg_dt[0][0], "estimated: first work segment"

    # lock / away periods
    raw = entry.get("away")
    if raw is None:
        raw = away_from_events(entry)
        if not raw:
            raw = derive_away_from_segments(segs)
            if raw:
                notes.append("lock periods inferred from gaps (older data)")
    away = []
    for a in raw:
        t0, t1 = parse_ts(a.get("from")), parse_ts(a.get("to"))
        if t0 is None or t1 is None:
            continue
        away.append({"kind": a.get("kind", "away"), "from": t0, "to": t1,
                     "secs": max(0.0, (t1 - t0).total_seconds()), "open": False,
                     "ended_by": a.get("ended_by", ""), "counted": bool(a.get("counted"))})
    oa = entry.get("open_away")
    if live and oa and parse_ts(oa.get("from")):
        t0 = parse_ts(oa["from"])
        away.append({"kind": oa.get("kind", "lock"), "from": t0, "to": now,
                     "secs": max(0.0, (now - t0).total_seconds()), "open": True, "ended_by": "",
                     "counted": bool(oa.get("counted"))})
    away.sort(key=lambda a: a["from"])
    shown = [a for a in away if a["secs"] >= MIN_AWAY_S or a["open"]]

    locked_s = sum(a["secs"] for a in shown if a["kind"] in LOCKISH)
    off_s = sum(a["secs"] for a in shown if a["kind"] == "off")
    lock_list = [a for a in shown if a["kind"] in LOCKISH]

    # day end
    end, end_kind = None, "unknown"
    if live:
        if oa:
            end, end_kind = parse_ts(oa.get("from")), "locked"
        else:
            end, end_kind = now, "active"
    else:
        # the day ended at the LATEST of: PC shut down / last time it was in use
        off = parse_ts(entry.get("last_off_ist")) or parse_ts(entry.get("last_shutdown_ist"))
        active = parse_ts(entry.get("last_active_ist"))
        seg_end = max((t1 for _, t1 in seg_dt), default=None)
        if off and (active is None or off >= active):
            end, end_kind = off, ("power loss" if entry.get("ended_by") == "power_loss" else "shutdown")
        elif active:
            end, end_kind = active, "last active"
        elif seg_end:
            end, end_kind = seg_end, "last segment"
    if end is not None and first is not None and end < first:
        end = None

    reason = entry.get("reset_reason")
    if reason:
        notes.append(reason)
    rec = entry.get("recovered")
    if rec == "hud_killed":
        notes.append("HUD was stopped unexpectedly (PC stayed on)")
    elif rec:
        notes.append("recovered after unexpected power-off")
    if any(s.get("why") == "manual_entry_backfill" for s in segs):
        notes.append("arrival time set manually")

    span_s = (end - first).total_seconds() if (end and first) else 0.0
    return {
        "key": key, "date": date.date() if date else None,
        "weekday": date.strftime("%a") if date else "",
        "first_login": first, "first_login_src": first_src,
        "day_end": end, "day_end_kind": end_kind,
        "work_s": work_s, "target_s": target_s,
        "pct": (work_s / target_s) if target_s else 0.0,
        "met": work_s >= target_s, "remaining_s": max(0.0, target_s - work_s),
        "away": shown, "lock_list": lock_list,
        "locked_s": locked_s, "off_s": off_s, "lock_count": len(lock_list),
        "longest_lock_s": max((a["secs"] for a in lock_list), default=0.0),
        "span_s": max(0.0, span_s), "live": live, "notes": notes,
    }


def lock_periods_text(s, sep="\n"):
    parts = []
    for a in s["lock_list"]:
        end = "now" if a["open"] else clock(a["to"], s["date"])
        label = "" if a["kind"] == "lock" else f" {KIND_LABEL.get(a['kind'], a['kind']).lower()}"
        parts.append(f"{a['from'].strftime('%H:%M:%S')} - {end} ({dur_text(a['secs'])}){label}")
    return sep.join(parts)


def status_text(s):
    if s["live"]:
        return "In progress" if s["day_end_kind"] == "active" else "In progress (locked)"
    return "Target met" if s["met"] else "Missed"


def day_end_text(s):
    if s["live"]:
        if s["day_end_kind"] == "locked" and s["day_end"]:
            return f"locked since {s['day_end'].strftime('%H:%M:%S')}"
        return "still on"
    if s["day_end"] is None:
        return "-"
    return f"{clock(s['day_end'], s['date'])} ({s['day_end_kind']})"


# ── Loading everything ───────────────────────────────────────────────────────

_ARCHIVE_RE = re.compile(r"^[a-z]+-\d{4}\.json$")


def load_all_days(log_dir, live_data, session_name="session_data.json"):
    """Merge monthly archives with the live data (live wins). -> {date_key: entry}."""
    days = {}
    for f in sorted(Path(log_dir).glob("*.json")):
        if f.name == session_name or not _ARCHIVE_RE.match(f.name):
            continue
        try:
            arch = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for k, v in arch.items():
            if isinstance(v, dict):
                days[k] = v
    for k, v in (live_data or {}).items():
        if isinstance(v, dict):
            days[k] = v
    return days


def build_summaries(days, target_s, today_key=None, now=None, live_elapsed=None):
    out = []
    for k in sorted(days, reverse=True):
        live = (k == today_key)
        s = summarize_day(k, days[k], target_s, live=live, now=now,
                          live_elapsed=live_elapsed if live else None)
        if s["date"] is None:
            continue
        # hide empty placeholder days (no work, no events)
        if not live and s["work_s"] < 1 and not s["first_login"] and not s["lock_list"]:
            continue
        out.append(s)
    return out


# ── Plain-text report ────────────────────────────────────────────────────────

_SRC_SHORT = {
    "windows logon": "", "app start": "(HUD start)", "unlock": "(first unlock)", "wake": "(woke up)",
    "set manually": "(manual)", "session continued past midnight": "(from previous day)",
    "estimated: first work segment": "(estimated)",
}


def format_day_text(s):
    """Compact multi-line report for one day (text log + the HUD's detail pane)."""
    d = s["date"]
    lines = [d.strftime("%a %d %b %Y") + ("   [today - in progress]" if s["live"] else "")]
    src = _SRC_SHORT.get(s["first_login_src"], f"({s['first_login_src']})" if s["first_login_src"] else "")
    lines.append(f"  Logged on : {clock(s['first_login'], d)} {src}".rstrip())
    if s["lock_list"]:
        lines.append(f"  Locked    : {s['lock_count']}x, {dur_text(s['locked_s'])} total")
        for a in s["lock_list"]:
            end = "now" if a["open"] else clock(a["to"], d)
            kind = KIND_LABEL.get(a["kind"], a["kind"]).lower()
            if a.get("counted"):
                kind += ", counted as work"
            lines.append(f"     {a['from'].strftime('%H:%M:%S')} -> {end}  ({dur_text(a['secs'])}, {kind})")
    else:
        lines.append("  Locked    : never")
    for a in (x for x in s["away"] if x["kind"] == "off"):
        lines.append(f"  PC off    : {a['from'].strftime('%H:%M:%S')} -> {clock(a['to'], d)}  ({dur_text(a['secs'])})")
    lines.append(f"  Day end   : {day_end_text(s)}")
    lines.append(f"  WORK TIME : {hms(s['work_s'])}  ({int(s['pct'] * 100)}% of {dur_text(s['target_s'])})")
    lines.append(f"              {status_text(s)}")
    for n in s["notes"]:
        lines.append(f"  note      : {n}")
    return "\n".join(lines)


def write_text_log(path, summaries, limit=90):
    head = ("SCREEN TIME HUD - DAILY LOG\n"
            "Work screen time = counted floor time (unlocked, awake, after the daily start hour).\n"
            f"Generated {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')} IST\n"
            + "=" * 66 + "\n\n")
    body = "\n\n".join(format_day_text(s) for s in summaries[:limit])
    _atomic_write_text(path, head + body + "\n")


# ── CSV / XLSX ───────────────────────────────────────────────────────────────

DAILY_HEADERS = ["Date", "Logged On", "Day Ended", "Work Screen Time", "% of Target", "Status",
                 "Remaining", "Locked / Away", "Locks", "Longest Lock", "Lock Periods", "Day Span", "Notes"]


def _row(s):
    return [f"{s['date'].isoformat()} ({s['weekday']})", clock(s["first_login"], s["date"]),
            day_end_text(s), s["work_s"], s["pct"], status_text(s), s["remaining_s"],
            s["locked_s"], s["lock_count"], s["longest_lock_s"], lock_periods_text(s),
            s["span_s"], "; ".join(s["notes"])]


def write_csv(path, summaries):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(DAILY_HEADERS)
        for s in summaries:
            r = _row(s)
            r[3], r[4], r[6], r[7], r[9], r[11] = (hms(r[3]), f"{r[4]:.0%}", hms(r[6]),
                                                    hms(r[7]), hms(r[9]), hms(r[11]))
            r[10] = r[10].replace("\n", " | ")
            w.writerow(r)
    os.replace(tmp, path)


def _group(summaries, keyfn):
    groups = {}
    for s in summaries:
        if s["work_s"] >= 60:
            groups.setdefault(keyfn(s["date"]), []).append(s)
    return sorted(groups.items(), reverse=True)


def write_xlsx(path, summaries):
    """Raises ImportError (no openpyxl) or PermissionError (file open in Excel)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    head_fill = PatternFill("solid", fgColor="1F2D44")
    head_font = Font(bold=True, color="FFFFFF")
    good = PatternFill("solid", fgColor="D9F2E0")
    bad = PatternFill("solid", fgColor="FBE0DC")
    live_fill = PatternFill("solid", fgColor="E3F0FF")
    thin = Side(style="thin", color="D0D7E2")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)
    DUR = "[h]:mm:ss"

    def style_header(ws, ncols):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill, cell.font = head_fill, head_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.freeze_panes = "B2"
        ws.row_dimensions[1].height = 30

    def widths(ws, ws_widths):
        for i, wd in enumerate(ws_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = wd

    wb = Workbook()

    # ── Daily Log
    ws = wb.active
    ws.title = "Daily Log"
    ws.append(DAILY_HEADERS)
    style_header(ws, len(DAILY_HEADERS))
    for s in summaries:
        r = _row(s)
        for i in (3, 6, 7, 9, 11):                       # durations -> Excel day fractions
            r[i] = r[i] / 86400.0
        ws.append(r)
        row = ws.max_row
        for c in range(1, len(DAILY_HEADERS) + 1):
            cell = ws.cell(row=row, column=c)
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=(c in (3, 11, 13)))
        for c in (4, 7, 8, 10, 12):
            ws.cell(row=row, column=c).number_format = DUR
        ws.cell(row=row, column=5).number_format = "0%"
        ws.cell(row=row, column=4).font = Font(bold=True)
        ws.cell(row=row, column=6).fill = live_fill if s["live"] else (good if s["met"] else bad)
    widths(ws, [18, 12, 24, 17, 11, 20, 12, 14, 7, 13, 34, 12, 38])

    # ── Lock Log
    ws2 = wb.create_sheet("Lock Log")
    heads = ["Date", "Type", "From", "To", "Duration", "Ended By"]
    ws2.append(heads)
    style_header(ws2, len(heads))
    for s in summaries:
        for a in s["away"]:
            ws2.append([f"{s['date'].isoformat()} ({s['weekday']})", KIND_LABEL.get(a["kind"], a["kind"]),
                        a["from"].strftime("%H:%M:%S"), "now" if a["open"] else clock(a["to"], s["date"]),
                        a["secs"] / 86400.0, a["ended_by"]])
            ws2.cell(row=ws2.max_row, column=5).number_format = DUR
    widths(ws2, [18, 12, 12, 16, 12, 16])

    # ── Weekly / Monthly
    def summary_sheet(title, label, keyfn):
        w = wb.create_sheet(title)
        hs = [label, "Days Tracked", "Total Work Screen Time", "Days Target Met", "Avg Daily Work Time",
              "Avg Logged-On Time", "Avg Locked / Day"]
        w.append(hs)
        style_header(w, len(hs))
        for k, items in _group(summaries, keyfn):
            total = sum(i["work_s"] for i in items)
            logons = [i["first_login"].hour * 3600 + i["first_login"].minute * 60 + i["first_login"].second
                      for i in items if i["first_login"]]
            avg_logon = (sum(logons) / len(logons) / 86400.0) if logons else None
            w.append([k, len(items), total / 86400.0, f"{sum(1 for i in items if i['met'])}/{len(items)}",
                      total / len(items) / 86400.0, avg_logon,
                      sum(i["locked_s"] for i in items) / len(items) / 86400.0])
            r = w.max_row
            for c in (3, 5, 7):
                w.cell(row=r, column=c).number_format = DUR
            w.cell(row=r, column=6).number_format = "hh:mm"
        widths(w, [14, 13, 22, 16, 20, 18, 17])

    summary_sheet("Weekly Summary", "Week", lambda d: f"{d.isocalendar()[0]}-W{d.isocalendar()[1]:02d}")
    summary_sheet("Monthly Summary", "Month", lambda d: d.strftime("%Y-%m"))

    tmp = Path(str(path) + ".tmp")
    wb.save(tmp)
    try:
        os.replace(tmp, path)        # PermissionError here => the workbook is open in Excel
    except PermissionError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _atomic_write_text(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def export_all(log_dir, live_data, target_s, today_key=None, now=None, live_elapsed=None):
    """Rebuild every daily-log file. Returns {'txt': status, 'xlsx': status, 'count': n}."""
    log_dir = Path(log_dir)
    days = load_all_days(log_dir, live_data)
    summaries = build_summaries(days, target_s, today_key, now, live_elapsed)
    res = {"count": len(summaries), "txt": "ok", "xlsx": "ok"}
    try:
        write_text_log(log_dir / "daily_log.txt", summaries)
    except Exception as e:
        res["txt"] = f"error: {e}"
    try:
        write_xlsx(log_dir / "daily_log.xlsx", summaries)
    except ImportError:
        res["xlsx"] = "openpyxl missing (wrote CSV instead)"
        try:
            write_csv(log_dir / "daily_log.csv", summaries)
        except Exception as e:
            res["xlsx"] += f"; csv error: {e}"
    except PermissionError:
        res["xlsx"] = "locked (close it in Excel; will retry)"
    except Exception as e:
        res["xlsx"] = f"error: {e}"
    return res


# Handy namespace: the HUD code calls  daily_log.parse_ts(...)  etc.
daily_log = types.SimpleNamespace(
    parse_ts=parse_ts, fmt_ts=fmt_ts, MIN_AWAY_S=MIN_AWAY_S, legacy_away=legacy_away,
    derive_away_from_segments=derive_away_from_segments, session_logon_time_ist=session_logon_time_ist,
    summarize_day=summarize_day, load_all_days=load_all_days, build_summaries=build_summaries,
    format_day_text=format_day_text, export_all=export_all, write_csv=write_csv,
)
