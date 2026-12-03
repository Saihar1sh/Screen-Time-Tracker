# Screen Time HUD

*by **SHM Tools***

A small always-on-top overlay for Windows that tracks your **work screen time** towards a daily target (default 8 h 30 m, counted from 09:00 IST), keeps a daily logbook (log-on time, lock/unlock times, day end, work time), and shows it with 51 clock styles — including a One Piece voyage, Haikyuu matches that finish exactly when your day does, a titan wall, a breathing blade and a rainy bus stop.

## Install

**One line, any Windows PC** (no admin rights, no GitHub login) - paste in PowerShell:

```
irm https://raw.githubusercontent.com/Saihar1sh/Screen-Time-Tracker/main/install.ps1 | iex
```
It downloads the latest release, verifies its checksum, installs to `%LOCALAPPDATA%\Programs\ScreenTimeHUD`, adds a Start-menu entry, starts with Windows and launches it.

**Or manually:**

1. Download **`ScreenTimeHUD.exe`** from the [latest release](https://github.com/Saihar1sh/Screen-Time-Tracker/releases/latest).
2. Run it. The icon appears in the system tray; right-click it for the menu (Hide/Show overlay, Settings, Pause, Mark today…).
3. Optional: *Settings → App → Start with Windows*.

Windows may show a SmartScreen warning because the exe is not code-signed: *More info → Run anyway*. Each release ships a `.sha256` file; the app verifies it before installing anything.

## Updates

The app checks GitHub Releases shortly after start and then every few hours. When a newer version exists it is **downloaded automatically** (and checked against its SHA-256); the tray then offers **Install update and restart**. If you ignore it, the update is applied the next time the app starts. Switch this off under *Settings → App*, or use *Check for Updates* in the tray menu any time.

## Your data

Packaged app: `%APPDATA%\ScreenTimeHUD` (`logs\`, `prefs.json`). Updating never touches it. Open it from *Settings → App → Open data folder*.
Coming from the old script version? Use *Settings → App → Import data from an older folder…* (or just put the exe next to the old `logs` folder for the first run).

## Run from source

```
pip install -r requirements.txt
python screen_time_hud.py
```
(or `run_from_source.bat`). Data stays next to the script in this mode.

## Build & release (maintainers)

```
pip install -r requirements-dev.txt
.\build.ps1                 # -> dist\ScreenTimeHUD.exe (+ .sha256)
.\release.ps1 0.7.1 "What changed"   # tests, bump version, tag, push
```
Pushing a `vX.Y.Z` tag makes GitHub Actions (`.github/workflows/release.yml`) run the tests, build the exe and publish the release. Running copies pick it up automatically.

Tests: `python -m pytest tests`.
