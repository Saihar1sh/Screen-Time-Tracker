"""
Screen Time HUD - "Anime Edition + Logbook"   (self-updating)
=============================================================================
An always-on-top floor-time tracker with dozens of clock skins, 28 window
shapes, 4 sound packs and particle effects. It lives in the system tray only: no
taskbar button and no Alt+Tab entry.

HOW IT TRACKS
  - Counting starts at 09:00 IST and pauses on lock (Win+L), logoff and sleep.
  - EOD rule: a PC shutdown at or after 18:00 resets a same-day reboot. Quitting the
    HUD yourself (tray > Quit, or re-running the .bat) always resumes where you left off.
  - Crash-safe: the open segment is checkpointed every 30 s and recovered on next start.
  - Thread-safe segments; data is saved to disk on every segment stop.
  - Stats tab shows floor time, remaining, PC-on time and PC lock (Win+L) time.
  - DAILY LOGBOOK: every day records when you logged on to Windows, every lock / sleep /
    sign-out / power-off period (from - till), when the day ended, and your WORK SCREEN
    TIME. Open it from HUD Studio > Log, or read logs/daily_log.txt / daily_log.xlsx
    (rebuilt on every lock, unlock, shutdown and every 5 minutes). Power cuts are safe:
    a 30 s heartbeat lets the next start close the day at the last moment it was alive.
  - ONE PIECE VOYAGE clock: at your first login a random island from the manga's canon
    route is picked, plus a destination 2-4 islands further on. The ship sails the route
    as your work time fills the target and docks (LAND HO!) when the day is done.
  - Single-instance guard: a second launch exits silently; "--restart" (used by
    run_screen_time_hud.bat) asks the running HUD to save and quit, then takes over.
  - DAYS OFF: mark any day as Leave / Holiday / Weekend (HUD Studio > Days, or tray >
    Mark Today). A day off always takes priority: the timer never starts by itself,
    there is no target, no celebration, and it never breaks your streak.
  - LOCK SCREEN: Goal tab > "Count lock-screen time as floor time" keeps the timer
    running through Win+L. Every lock is logged either way.

TIPS
  Right-click the HUD ........ open HUD Studio (settings)
  Mouse wheel ................ resize        Ctrl + wheel ... cycle clock style
  Middle-click ............... next style    Double-click ... cheer + sparkle burst
  Drag ....................... move (snaps to screen edges, any monitor)
  Days tab > right-click a date .. quick menu: Leave / Holiday / Weekend / Working

FILES (in the data folder: next to the script, or %APPDATA%/ScreenTimeHUD for the packaged .exe)
  prefs.json                              settings (position, theme, scale, ...)
  logs/session_data.json                  live data for the current month
  logs/days_off.json                      days marked as leave / holiday / weekend
  logs/<month-year>.json                  auto-archived past months
  logs/<month-year>/                      per-month folder, refreshed on every save:
      <month-year>.json                   raw day data
      <month-year>.csv                    one row per day
      <month-year>_detailed_summary.csv   full per-day + month summary
  logs/daily_log.txt                      daily logbook, newest day first (always written)
  logs/daily_log.xlsx                     Excel logbook: Daily, Lock log, Weekly, Monthly sheets
  logs/error.log                          runtime errors
  logs/quit.signal                        short-lived restart request (--restart)
  logs/updater.log                        update checks / downloads
  sfx/                                    generated sound effects

CODE LAYOUT  (package sthud/, see docs/ARCHITECTURE.md)
"""
from sthud.main import main

if __name__ == "__main__":
    main()
