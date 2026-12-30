"""Preferences, days off, session data and monthly archives."""
import calendar
import csv
import json
import traceback
from datetime import datetime
from pathlib import Path

from . import config
from .config import DATA_FILE, ERROR_LOG, IST, LOG_DIR, PREFS_FILE
from .settings import DEFAULT_PREFS
from .util import hms_label


# ── Helpers ─────────────────────────────────────────────────────────────────

def ist_now():
    return datetime.now(IST)

def today_key():
    return ist_now().strftime("%Y-%m-%d")

def ist_str(dt=None):
    return (dt or ist_now()).strftime("%Y-%m-%d %H:%M:%S IST")

def log_error(text):
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat()}] {text}\n")
    except Exception:
        pass

# ── Prefs I/O ───────────────────────────────────────────────────────────────

RENAMED_STYLES = {"sekiro": "duel"}        # Sekiro Duel was replaced by Ninja Duel in 0.7.5


def load_prefs():
    merged = dict(DEFAULT_PREFS)
    try:
        if PREFS_FILE.exists():
            merged.update(json.loads(PREFS_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    for old, new in RENAMED_STYLES.items():                     # clocks that were replaced keep their spot
        if merged.get("clock_style") == old:
            merged["clock_style"] = new
        if old in merged.get("favs", []):
            merged["favs"] = [new if k == old else k for k in merged["favs"]]
    return merged

def save_prefs(p):
    try:
        PREFS_FILE.write_text(json.dumps(p, indent=2), encoding="utf-8")
    except Exception:
        log_error("save_prefs:\n" + traceback.format_exc())


# ── Days off (leave / holiday / weekend) ────────────────────────────────────
# Stored separately from the session data so marks survive month archiving and
# can be set for future dates.  A day off always wins: the timer never starts
# by itself, there is no target, no celebration and it never breaks a streak.

DAYS_OFF_FILE = LOG_DIR / "days_off.json"
DAY_TYPES = {                       # key: (label, short, colour)
    "leave":   ("Leave",   "L", "#f82617"),
    "holiday": ("Holiday", "H", "#72f478"),
    "weekend": ("Weekend", "W", "#450cf0"),
}
_DAYS_OFF     = {}                  # {"YYYY-MM-DD": "leave" | "holiday" | "weekend" | "work"}
_AUTO_WEEKEND = False               # treat every Sat/Sun as a weekend day off

def load_days_off():
    _DAYS_OFF.clear()
    try:
        if DAYS_OFF_FILE.exists():
            raw = json.loads(DAYS_OFF_FILE.read_text(encoding="utf-8"))
            for k, t in raw.items():
                if t in DAY_TYPES or t == "work":
                    _DAYS_OFF[k] = t
    except Exception:
        log_error("load_days_off:\n" + traceback.format_exc())

def save_days_off():
    try:
        tmp = DAYS_OFF_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(dict(sorted(_DAYS_OFF.items())), indent=2), encoding="utf-8")
        tmp.replace(DAYS_OFF_FILE)
    except Exception:
        log_error("save_days_off:\n" + traceback.format_exc())

def set_auto_weekend(on):
    global _AUTO_WEEKEND
    _AUTO_WEEKEND = bool(on)

def _is_weekend_key(key):
    try:
        return datetime(int(key[0:4]), int(key[5:7]), int(key[8:10])).weekday() >= 5
    except ValueError:
        return False

def day_type(key):
    """'leave' | 'holiday' | 'weekend' for a day off, None for a normal working day."""
    t = _DAYS_OFF.get(key)
    if t in DAY_TYPES:
        return t
    if t == "work":                  # explicitly a working day (overrides the auto weekend)
        return None
    return "weekend" if _AUTO_WEEKEND and _is_weekend_key(key) else None

def set_day_type(key, t):
    """Mark a day as leave/holiday/weekend, or (t = None) make it a normal working day."""
    if t in DAY_TYPES:
        _DAYS_OFF[key] = t
    elif _AUTO_WEEKEND and _is_weekend_key(key):
        _DAYS_OFF[key] = "work"      # keep it working even though weekends are automatic
    else:
        _DAYS_OFF.pop(key, None)

# ── Session data I/O ────────────────────────────────────────────────────────

def write_json_atomic(path, obj):
    """Write JSON via a temp file + replace, so a crash can never leave half a file."""
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    tmp.replace(path)

def _set_aside(path):
    """Keep an unreadable file as <name>.corrupt-<time>.bak (call from an except block)."""
    bad = path.with_name(f"{path.stem}.corrupt-{datetime.now():%Y%m%d-%H%M%S}.bak")
    path.replace(bad)
    log_error(f"{path.name} was unreadable - kept as {bad.name}\n" + traceback.format_exc())

def load_data():
    """Load the live data file.  A corrupt file is moved aside (never silently reset)."""
    try:
        if DATA_FILE.exists():
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        try:
            _set_aside(DATA_FILE)
        except Exception:
            log_error("load_data (starting empty!):\n" + traceback.format_exc())
    return {}

def save_data(data, export=True):
    """Enrich with elapsed_hms, then atomically write (and refresh the month folder when export=True)."""
    try:
        for entry in data.values():
            if isinstance(entry, dict) and "elapsed" in entry:
                entry["elapsed_hms"] = hms_label(entry["elapsed"])
        write_json_atomic(DATA_FILE, data)
    except Exception:
        log_error("save_data:\n" + traceback.format_exc())
    if not export:
        return
    # Keep the current month's folder (json + csv + detailed summary) fresh
    try:
        now = ist_now()
        prefix = f"{now.year}-{now.month:02d}-"
        month_days = {k: v for k, v in data.items()
                      if k.startswith(prefix) and isinstance(v, dict)}
        if month_days:
            export_month_folder(now.year, now.month, month_days)
    except Exception:
        log_error("export_month_folder:\n" + traceback.format_exc())

# ── Month-end archive ───────────────────────────────────────────────────────

def month_name(year, month):
    return f"{calendar.month_name[month].lower()}-{year}"

def archive_old_months(data: dict) -> dict:
    """
    Move any day entries not belonging to the current IST month into a
    separate  logs/<month-name>-<year>.json  archive file.
    Returns the cleaned (current-month-only) data dict.
    """
    now    = ist_now()
    cur_ym = (now.year, now.month)

    past_months = set()
    for k in data:
        try:
            d  = datetime.strptime(k, "%Y-%m-%d")
            ym = (d.year, d.month)
            if ym != cur_ym:
                past_months.add(ym)
        except ValueError:
            pass

    for (yr, mo) in past_months:
        keys = [k for k in data if k.startswith(f"{yr}-{mo:02d}-")]
        name = month_name(yr, mo)
        archive_path = LOG_DIR / f"{name}.json"

        existing = {}
        if archive_path.exists():
            try:
                existing = json.loads(archive_path.read_text(encoding="utf-8"))
            except ValueError:                       # damaged: keep it, carry on from the month folder's copy
                try:
                    _set_aside(archive_path)
                except OSError:
                    log_error("archive_old_months:\n" + traceback.format_exc())
                    continue
                try:
                    existing = json.loads((LOG_DIR / name / f"{name}.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    log_error("archive_old_months (no usable copy):\n" + traceback.format_exc())
            except OSError:                          # in use: the days stay in session_data.json until next time
                log_error("archive_old_months:\n" + traceback.format_exc())
                continue

        for k in keys:
            if k in existing:
                if data[k].get("elapsed", 0) > existing[k].get("elapsed", 0):
                    existing[k] = data[k]
            else:
                existing[k] = data[k]

        write_json_atomic(archive_path, existing)
        try:
            export_month_folder(yr, mo, existing)   # final export for the finished month
        except Exception:
            log_error("export_month_folder (archive):\n" + traceback.format_exc())
        for k in keys:
            del data[k]

    return data

# ── Monthly export folder (json + csv + detailed summary csv) ───────────────

def _write_csv_atomic(path, rows):
    """Write rows to CSV (UTF-8 with BOM so Excel opens it correctly)."""
    tmp = path.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    try:
        tmp.replace(path)
    except PermissionError:
        # File is probably open in Excel - skip quietly, next save will retry.
        try: tmp.unlink()
        except Exception: pass

def _parse_ist(txt):
    try:
        return datetime.strptime(txt, "%Y-%m-%d %H:%M:%S IST")
    except Exception:
        return None

def export_month_folder(year, month, days):
    """
    Create/refresh  logs/<month-name>-<year>/  containing:
      <month>.json                   raw day data for the month
      <month>.csv                    one row per day (simple)
      <month>_detailed_summary.csv   per-day details + month totals
    Days marked as leave / holiday / weekend are included even if nothing was tracked.
    """
    name   = month_name(year, month)
    folder = LOG_DIR / name
    folder.mkdir(exist_ok=True)

    prefix    = f"{year}-{month:02d}-"
    data_keys = {k for k in days if isinstance(days[k], dict)}
    marked    = {k for k, t in _DAYS_OFF.items() if k.startswith(prefix) and t in DAY_TYPES}
    keys      = sorted(data_keys | marked)

    # 1) JSON
    tmp = folder / f"{name}.json.tmp"
    tmp.write_text(json.dumps({k: days[k] for k in sorted(data_keys)}, indent=2), encoding="utf-8")
    try:
        tmp.replace(folder / f"{name}.json")
    except PermissionError:
        pass

    def weekday(k):
        try:
            return datetime.strptime(k, "%Y-%m-%d").strftime("%a")
        except ValueError:
            return ""

    def type_label(k):
        t = day_type(k)
        return DAY_TYPES[t][0] if t else "Working"

    # 2) Simple CSV - one row per day
    simple = [["Date", "Day", "Day Type", "Floor Time", "Floor Time (hours)"]]
    for k in keys:
        el = float((days.get(k) or {}).get("elapsed", 0) or 0)
        simple.append([k, weekday(k), type_label(k), hms_label(el), round(el / 3600, 2)])
    _write_csv_atomic(folder / f"{name}.csv", simple)

    # 3) Detailed summary CSV
    target = config.TARGET_SECONDS
    rows = [["Date", "Day", "Day Type", "First Start", "Last End", "Floor Time", "Floor Seconds",
             "Target", "Target Met", "Over/Under Target", "% of Target",
             "PC Lock (Win+L) Count", "PC Lock Time", "Lock Time Counted",
             "Sleep Count", "Sleep Time", "Segments", "Manual Entries"]]
    tot_el = tot_lock = tot_lock_counted = tot_sleep = 0.0
    tot_lock_n = tot_sleep_n = hit = work_days = 0
    off_counts = {t: 0 for t in DAY_TYPES}
    worked, best_key, best_el = [], None, -1.0

    for k in keys:
        d    = days.get(k) or {}
        el   = float(d.get("elapsed", 0) or 0)
        segs = d.get("segments", []) or []
        froms = [t for t in (_parse_ist(x.get("from", "")) for x in segs) if t]
        tos   = [t for t in (_parse_ist(x.get("to", ""))   for x in segs) if t]
        first = min(froms).strftime("%H:%M:%S") if froms else ""
        last  = ""
        if tos:
            lt   = max(tos)
            last = lt.strftime("%H:%M:%S") if lt.strftime("%Y-%m-%d") == k else lt.strftime("%m-%d %H:%M:%S")
        manual = sum(1 for x in segs if str(x.get("why", "")).startswith("manual_entry"))

        locks    = d.get("lock_events", []) or []
        lock_s   = sum(e.get("duration_s", 0) for e in locks)
        counted  = sum(e.get("duration_s", 0) for e in locks if e.get("counted"))
        sleeps   = d.get("sleep_events", []) or []
        sleep_s  = sum(e.get("duration_s", 0) for e in sleeps)

        dtp  = day_type(k)                      # leave / holiday / weekend / None
        met  = dtp is None and el >= target
        diff = el - target
        if dtp:
            off_counts[dtp] += 1
            target_met, over_under, pct = "Day off", "", ""
        else:
            work_days += 1
            target_met = "Yes" if met else "No"
            over_under = ("+" if diff >= 0 else "-") + hms_label(abs(diff))
            pct        = f"{el / target * 100:.0f}%" if target else ""

        rows.append([k, weekday(k), type_label(k), first, last, hms_label(el), int(el),
                     hms_label(target), target_met, over_under, pct,
                     len(locks), hms_label(lock_s), hms_label(counted),
                     len(sleeps), hms_label(sleep_s), len(segs), manual])

        tot_el += el; tot_lock += lock_s; tot_lock_counted += counted; tot_sleep += sleep_s
        tot_lock_n += len(locks); tot_sleep_n += len(sleeps)
        hit += 1 if met else 0
        if el > 60:
            worked.append(el)
        if el > best_el:
            best_el, best_key = el, k

    rows += [[], ["MONTH SUMMARY", name],
             ["Days listed", len(keys)],
             ["Working days", work_days],
             ["Leave days", off_counts["leave"]],
             ["Holidays", off_counts["holiday"]],
             ["Weekend days", off_counts["weekend"]],
             ["Total floor time", hms_label(tot_el)],
             ["Total floor hours", round(tot_el / 3600, 2)],
             ["Average per day worked", hms_label(sum(worked) / len(worked)) if worked else "0s"],
             ["Best day", f"{best_key} ({hms_label(best_el)})" if best_key and best_el > 0 else ""],
             ["Daily target", hms_label(target)],
             ["Working days target met", f"{hit} of {work_days}"],
             ["Total PC lock (Win+L) time", hms_label(tot_lock)],
             ["PC lock count", tot_lock_n],
             ["Lock time counted as floor time", hms_label(tot_lock_counted)],
             ["Total sleep time", hms_label(tot_sleep)],
             ["Sleep count", tot_sleep_n],
             ["Last updated", ist_str()]]
    _write_csv_atomic(folder / f"{name}_detailed_summary.csv", rows)
