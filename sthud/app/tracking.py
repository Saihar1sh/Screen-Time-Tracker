"""Day bookkeeping, persistence and time segments."""
import copy
import threading
import time
import traceback
from datetime import datetime, timezone

from .. import config
from ..config import IST, IST_EOD_HOUR, LOG_DIR, MAX_EVENTS
from ..daylog import TS_FMT, daily_log
from ..storage import archive_old_months, ist_now, ist_str, log_error, save_data, today_key
from ..util import hms_label


class TrackingMixin:
    # ── EOD rule ────────────────────────────────────────────────────────────

    def _apply_eod_rule(self):
        """If the PC was shut down at/after 18:00 and is booted again the same day, start fresh.
        Quitting the HUD yourself (tray > Quit / the .bat restart), a lock, a crash or a pause
        never resets: the HUD simply resumes where it left off."""
        entry = self._data.get(today_key())
        if not entry:
            return
        if entry.get("last_stop_why") != "shutdown":
            return
        last = entry.get("last_shutdown_ist")
        if not last:
            return
        try:
            dt = datetime.strptime(last, "%Y-%m-%d %H:%M:%S IST")
            if dt.hour >= IST_EOD_HOUR:
                # the timer starts again from zero, but the logbook keeps the earlier work time
                carried = float(entry.get("carried_elapsed", 0) or 0) + float(entry.get("elapsed", 0) or 0)
                fresh = {k: v for k, v in entry.items()
                         if k not in ("elapsed", "elapsed_hms", "segments", "last_stop_why",
                                      "last_shutdown_ist", "reset_reason")}
                fresh.update({
                    "elapsed": 0.0,
                    "segments": [],
                    "carried_elapsed": carried,
                    "reset_reason": f"EOD rule - last shutdown {last}; {hms_label(carried)} worked "
                                    f"before it is kept in the log",
                })
                self._data[today_key()] = fresh
        except ValueError:
            pass

    def _recover_unclean_exit(self):
        """The HUD was killed / crashed while counting: keep the time up to its last checkpoint."""
        fmt = "%Y-%m-%d %H:%M:%S IST"
        for entry in self._data.values():
            cp = entry.get("checkpoint") if isinstance(entry, dict) else None
            if not cp:
                continue
            try:
                a = datetime.strptime(cp["from"], fmt)
                b = datetime.strptime(cp["at"], fmt)
                entry["elapsed"] = float(entry.get("elapsed", 0)) + max(0.0, (b - a).total_seconds())
                entry.setdefault("segments", []).append({"from": cp["from"], "to": cp["at"], "why": "recovered"})
                entry["last_shutdown_ist"] = cp["at"]
                entry["last_stop_why"] = "recovered"
            except Exception:
                log_error("recover_unclean_exit:\n" + traceback.format_exc())
            entry.pop("checkpoint", None)

    # ── Day-log bookkeeping ─────────────────────────────────────────────────
    #
    # Every day entry in session_data.json carries, besides "elapsed"/"segments":
    #   first_login_ist / first_login_src   when the PC was first in use that day
    #   away[]        closed lock / sleep / sign-out / PC-off periods (from, to, secs)
    #   events[]      compact audit trail (logon, lock, unlock, sleep, wake, ...)
    #   last_active_ist, last_off_ist       when the day ended
    #   heartbeat_ist, session_open         crash detection (see _recover_unclean)
    #   voyage        today's One Piece route (see "ONE PIECE VOYAGE DATA")
    #   carried_elapsed                     work time kept from before an EOD reset

    def _init_day_fields(self, day):
        """Give a day entry every field the daily log needs (also seeds older days)."""
        day.setdefault("elapsed", 0.0)
        day.setdefault("segments", [])
        if "away" not in day:
            day["away"] = daily_log.legacy_away(day)
        day.setdefault("events", [])
        if not day.get("first_login_ist"):
            firsts = [daily_log.parse_ts(s.get("from")) for s in day["segments"]]
            firsts = [f for f in firsts if f]
            if firsts:
                day["first_login_ist"] = daily_log.fmt_ts(min(firsts))
                day["first_login_src"] = "estimated: first work segment"

    def _log_event(self, event, note="", when=None):
        with self._lock:
            ev = {"t": ist_str(when), "e": event}
            if note:
                ev["note"] = note
            evs = self._day.setdefault("events", [])
            evs.append(ev)
            if len(evs) > MAX_EVENTS:                      # keep the start of the day + the newest
                del evs[40:len(evs) - (MAX_EVENTS - 40)]

    def _mark_active(self, when, src):
        """The first moment the PC is in use each day becomes the 'logged on' time."""
        with self._lock:
            if not self._day.get("first_login_ist"):
                self._day["first_login_ist"] = ist_str(when)
                self._day["first_login_src"] = src

    def _recover_unclean(self):
        """
        Previous run ended without a clean shutdown (power cut, crash, task kill):
        close whatever was open at the last heartbeat so the log stays whole.
        """
        for k, e in self._data.items():
            if not isinstance(e, dict) or not e.get("session_open"):
                continue
            hb = e.get("heartbeat_ist")
            if not daily_log.parse_ts(hb):
                segs = e.get("segments") or []
                hb = segs[-1].get("to") if segs else None
            seg, away = e.pop("open_segment", None), e.pop("open_away", None)
            e.setdefault("segments", [])
            e.setdefault("away", [])
            e.setdefault("events", [])
            if hb:
                if seg and seg.get("from"):               # elapsed already includes it (snapshot)
                    e["segments"].append({"from": seg["from"], "to": hb, "why": "power_loss_recovered"})
                if away and daily_log.parse_ts(away.get("from")):
                    secs = (daily_log.parse_ts(hb) - daily_log.parse_ts(away["from"])).total_seconds()
                    rec = {"kind": away.get("kind", "lock"), "from": away["from"], "to": hb,
                           "duration_s": round(max(0.0, secs), 1), "ended_by": "power_loss"}
                    if away.get("counted"):
                        rec["counted"] = True
                    e["away"].append(rec)
                else:
                    e["last_active_ist"] = hb
                e["events"].append({"t": hb, "e": "unclean_exit",
                                    "note": "HUD/PC stopped without a clean shutdown; closed at last heartbeat"})
                e["last_off_ist"] = e["off_since_ist"] = hb
                e["ended_by"] = "power_loss"
                e["recovered"] = "power_loss"
                if k == today_key():
                    e["_recovered_hb"] = hb         # lets _note_session_start tell "PC off" from "HUD killed"
            e["session_open"] = False

    def _note_session_start(self):
        """HUD (re)started: record the Windows logon, close any 'PC off' gap, note the start."""
        now = ist_now()
        logon = daily_log.session_logon_time_ist()
        with self._lock:
            day = self._day
            first_run_of_logbook = not day["events"]
            on_today = logon is not None and logon.date() == now.date()
            on_at = logon if on_today else now

            # HUD was killed but the PC stayed on?  Then it was NOT a power loss.
            hb = daily_log.parse_ts(day.pop("_recovered_hb", None))
            if hb is not None and logon is not None and logon.replace(tzinfo=None) < hb:
                for f in ("last_off_ist", "off_since_ist", "ended_by"):
                    day.pop(f, None)
                day["recovered"] = "hud_killed"
                day["events"][-1:] = [{"t": daily_log.fmt_ts(hb), "e": "hud_stopped",
                                       "note": "HUD stopped unexpectedly; PC stayed on"}]

            off_from = daily_log.parse_ts(day.pop("off_since_ist", None))
            if off_from is None and first_run_of_logbook:
                off_from = daily_log.parse_ts(day.get("last_shutdown_ist"))    # pre-logbook data
            if off_from is not None:
                gap = (on_at.replace(tzinfo=None) - off_from).total_seconds()
                if gap >= daily_log.MIN_AWAY_S:
                    day["away"].append({"kind": "off", "from": daily_log.fmt_ts(off_from),
                                        "to": ist_str(on_at), "duration_s": round(gap, 1),
                                        "ended_by": "boot"})
            if on_today:
                ts = ist_str(logon)
                if not any(ev.get("e") == "logon" and ev.get("t") == ts for ev in day["events"]):
                    self._log_event("logon", "Windows session logon", when=logon)
                self._mark_active(logon, "windows logon")
            else:
                self._mark_active(now, "app start")
            self._log_event("hud_start", when=now)

    def _away_begin(self, kind, when=None, counted=False):
        """A lock / sleep / sign-out period starts."""
        when = when or ist_now()
        with self._lock:
            if self._away is not None:
                return
            prev = self._day["away"][-1] if self._day["away"] else None
            if prev and prev.get("ended_by") == "wake":     # lock screen showing up right after resume
                t1 = daily_log.parse_ts(prev.get("to"))
                if t1 and 0 <= (when.replace(tzinfo=None) - t1).total_seconds() <= 20:
                    self._day["away"].pop()
                    self._away = {"kind": prev["kind"], "from": prev["from"]}
                    return
            self._away = {"kind": kind, "from": ist_str(when)}
            if counted:
                self._away["counted"] = True
            self._day["last_active_ist"] = ist_str(when)

    def _away_end(self, ended_by, when=None):
        """The open lock / sleep period ends - store it."""
        when = when or ist_now()
        with self._lock:
            a = self._away
            if a is None:
                return
            t0 = daily_log.parse_ts(a["from"])
            secs = max(0.0, (when.replace(tzinfo=None) - t0).total_seconds()) if t0 else 0.0
            rec = {"kind": a["kind"], "from": a["from"], "to": ist_str(when),
                   "duration_s": round(secs, 1), "ended_by": ended_by}
            if a.get("counted"):
                rec["counted"] = True
            self._day["away"].append(rec)
            self._away = None

    # ── Persistence (one place that writes the live file) ───────────────────

    def _snapshot(self):
        """The data as it is RIGHT NOW: running segment + open lock period included."""
        with self._lock:
            now = datetime.now(timezone.utc)
            snap_day = dict(self._day)
            if self._seg_start is not None:
                snap_day["elapsed"] = self._day["elapsed"] + (now - self._seg_start).total_seconds()
                snap_day["open_segment"] = {"from": ist_str(self._seg_start.astimezone(IST))}
            if self._away is not None:
                snap_day["open_away"] = dict(self._away)
            snap = dict(self._data)
            snap[self._key] = snap_day
            return snap

    def _persist(self, export=True):
        """Write session_data.json (export=False: the cheap 30 s crash-safe heartbeat)."""
        try:
            with self._lock:
                now_s = ist_str()
                self._day["heartbeat_ist"] = now_s
                self._day["session_open"] = not self._clean_exit
                if self._away is None and not self._clean_exit:
                    self._day["last_active_ist"] = now_s
                save_data(self._snapshot(), export=export)
        except Exception:
            log_error("persist:\n" + traceback.format_exc())

    def _export_daily_log(self, wait=False):
        """Rebuild logs/daily_log.txt / .xlsx in the background (never blocks the HUD)."""
        if self._export_busy:
            return
        self._export_busy = True
        self._last_export_t = time.time()

        def work():
            try:
                with self._lock:
                    snap = copy.deepcopy(self._snapshot())
                    key = self._key
                res = daily_log.export_all(LOG_DIR, snap, config.TARGET_SECONDS, today_key=key,
                                           now=ist_now().replace(tzinfo=None),
                                           live_elapsed=snap[key].get("elapsed", 0.0))
                bad = {k: v for k, v in res.items() if k in ("txt", "xlsx") and v != "ok" and "locked" not in v}
                if bad and not self._export_warned:
                    self._export_warned = True
                    log_error(f"daily log export: {bad}")
            except Exception:
                log_error("daily log export:\n" + traceback.format_exc())
            finally:
                self._export_busy = False

        t = threading.Thread(target=work, daemon=True)
        t.start()
        if wait:
            t.join(4.0)

    # ── Segment helpers ─────────────────────────────────────────────────────

    def _can_run(self):
        """May floor time be counted right now?  (past 09:00, not paused, not a day off,
        awake, and not locked - unless lock time is set to count as floor time)"""
        return (self._running and not self._asleep and (not self._locked or self._lock_counted)
                and self._may_autostart())

    def _resume_if_allowed(self):
        if self._can_run():
            self._start_seg()

    def _start_seg(self):
        with self._lock:
            self._roll_day_if_needed()
            if self._seg_start is None:
                self._seg_start = datetime.now(timezone.utc)

    def _stop_seg(self, reason="pause"):
        """Flush the current open segment to disk immediately."""
        with self._lock:
            self._roll_day_if_needed()
            if self._seg_start is None:
                return
            now_utc = datetime.now(timezone.utc)
            now_ist = now_utc.astimezone(IST)
            delta   = (now_utc - self._seg_start).total_seconds()

            self._day["elapsed"] += delta
            self._day["segments"].append({
                "from": self._seg_start.astimezone(IST).strftime(TS_FMT),
                "to":   now_ist.strftime(TS_FMT),
                "why":  reason,
            })
            self._day["last_shutdown_ist"] = now_ist.strftime(TS_FMT)     # read by the EOD rule
            self._day["last_stop_why"] = reason
            self._seg_start = None
            self._persist()                  # immediate disk write

    def _elapsed(self) -> float:
        with self._lock:
            base = self._day["elapsed"]
            if self._seg_start is not None:
                base += (datetime.now(timezone.utc) - self._seg_start).total_seconds()
        return base

    def _active(self) -> bool:
        with self._lock:
            return self._seg_start is not None

    # ── Midnight roll-over ──────────────────────────────────────────────────

    def _roll_day_if_needed(self):
        if today_key() != self._key:
            self._roll_day()

    def _roll_day(self):
        """The date changed: close yesterday exactly at midnight, open today (also archives a month)."""
        with self._lock:
            new_key = today_key()
            if new_key == self._key:
                return
            now_i    = ist_now()
            midnight = now_i.replace(hour=0, minute=0, second=0, microsecond=0)
            mid_utc  = midnight.astimezone(timezone.utc)
            mid_s    = ist_str(midnight)
            mid_n    = midnight.replace(tzinfo=None)
            old      = self._day

            # yesterday gets the work segment up to midnight
            if self._seg_start is not None:
                if self._seg_start < mid_utc:
                    old["elapsed"] += (mid_utc - self._seg_start).total_seconds()
                    old["segments"].append({"from": ist_str(self._seg_start.astimezone(IST)),
                                            "to": mid_s, "why": "midnight"})
                self._seg_start = None

            # a lock that spans midnight is split between the two days
            carry_away = None
            if self._away is not None:
                a, t0 = self._away, daily_log.parse_ts(self._away["from"])
                if t0 and t0 < mid_n:
                    rec = {"kind": a["kind"], "from": a["from"], "to": mid_s,
                           "duration_s": round((mid_n - t0).total_seconds(), 1), "ended_by": "midnight"}
                    if a.get("counted"):
                        rec["counted"] = True
                    old["away"].append(rec)
                    carry_away = {"kind": a["kind"], "from": mid_s}
                    if a.get("counted"):
                        carry_away["counted"] = True
                else:
                    carry_away = a
                self._away = None
            else:
                old["last_active_ist"] = mid_s
            old["session_open"] = False
            self._log_event("day_end_midnight", when=midnight)

            self._data = archive_old_months(self._data)       # archives a finished month
            nd = self._data.get(new_key)                      # never overwrite an existing day
            if not isinstance(nd, dict):                      # (e.g. the PC clock was set back)
                nd = self._data[new_key] = {"elapsed": 0.0, "segments": []}
            self._key, self._day = new_key, nd
            self._init_day_fields(nd)
            self._ensure_voyage()                             # new day -> new voyage
            self._ensure_hq_match()                           # ... and a new Haikyuu fixture
            _sod = self._pick_daily_style()                   # ... and, optionally, a new clock style
            if _sod:
                self.root.after(0, lambda k=_sod: self.set_clock_style(k, quiet=True))
            self._away = carry_away
            if carry_away is None:
                self._mark_active(midnight, "session continued past midnight")
                self._day_start = midnight
            self._log_event("new_day", when=midnight)
            self._arch_cache.clear()
            self._celebrated = False
            self._last_hour, self._last_break, self._warned, self._milestone = 0, 0, False, 0
            self._persist()
        self._resume_if_allowed()
        self._export_daily_log()
        try:
            self.root.after(0, self.apply_theme)
        except Exception:
            pass
