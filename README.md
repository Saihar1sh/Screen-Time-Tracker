# Screen Time HUD

*by **SHM Tools***

A small always-on-top overlay for Windows that tracks your **work screen time** towards a daily target (default 8 h 30 m, counted from 09:00 IST), keeps a daily logbook (log-on time, lock/unlock times, day end, work time), and shows it with 56 clock styles — including Goku against Vegeta, a One Piece voyage, Haikyuu matches that finish exactly when your day does, a titan wall, a breathing blade and a rainy bus stop.

## Target celebrations

When the daily target is reached, a large scene matching your clock plays for about 11 seconds (click to close): Dragon Balls summons Shenron with thunder and lightning, Saiyan Clash runs through every form before the fists meet, Breathing Blade dances the Sun Breathing, the One Piece clocks make landfall, the Haikyuu clocks lift the trophy, Titan Wall, Hollow Purple, Ego Striker, System Quest and Rainy Bus Stop each have their own, and the classic clocks get fireworks. Preview or disable it under *Settings → FX & Sound*.

## Games and memes

- **Super Mario:** Mario runs the level all day (a coin for every minute worked) and rides the flag down at your target. The celebration ends with Toad: the princess is already at home, so go home.
- **Sonic Dash:** Sonic runs three acts, a ring a minute, to the goal sign. After the tally: gotta go... go home.
- **Just Do It:** a motivator who yells harder as the day goes on, then tells you to get home. Do it.

Shenron ends the Dragon Ball celebration with "Go home!"; *Settings → FX & Sound → Shenron swears* makes it "Go home, bitch!" (off by default).

## Window Hopper

Move the pointer over the HUD and a small gamepad button shows in its top-right corner (also in the tray menu). Click it to open **Window Hopper**: a little character runs across your real screen and jumps around grabbing stars, standing on the top edges of your windows and on anything drawn on screen (tabs, toolbars, lines of text). Its menu opens with it (autopilot, show platforms, screen-scan, arrow-key control, character size); click the button again, the menu's ✕ or Ctrl+Shift+Q to close it. It runs as its own process and is closed when the HUD quits. While it is open it reads the arrow keys and F5-F10 from any app (F9 turns that off, F10 autopilot). Settings are saved in `hopper_settings.json` in the data folder.

## Ninja Duel

Naruto and Sasuke face each other across the Valley of the End, between the statues of Hashirama and Madara. Through the day the Rasengan and the Chidori grow in their hands and the two edge closer; at the target the jutsu meet in front of the waterfall. In the celebration they charge on the statues' heads, leap down and clash. (Ninja Duel replaces Sekiro Duel; if Sekiro was your clock, you get this one.)

## Kamehameha

Goku charges a Kamehameha all day: the ball between his hands grows while he chants KA-ME-HA-ME, he goes Super Saiyan Blue for the last quarter, and at the target he fires.

## Saiyan Clash

Goku and Vegeta close in from both sides as the day goes on, and move up one form for each eighth of the target. At the target they punch, and the celebration replays the whole climb.

| Step | Goku | Vegeta |
|---|---|---|
| 1 | Base | Base |
| 2 | Super Saiyan | Super Saiyan |
| 3 | Super Saiyan 2 | Super Saiyan 2 |
| 4 | Super Saiyan 3 | Majin Vegeta |
| 5 | Super Saiyan God | Super Saiyan God |
| 6 | Super Saiyan Blue | Super Saiyan Blue |
| 7 | Partial Ultra Instinct | Super Saiyan Blue Evolved |
| 8 | Perfect Ultra Instinct | Ultra Ego |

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

The app checks GitHub Releases shortly after start and then every few hours. A newer version is **downloaded automatically**, checked against its SHA-256, and the app then **restarts by itself** to install it (after a 30-second notice; it waits while Settings is open or the PC is locked, and keeps your pause / hidden state). Both can be switched off under *Settings → App*; *Check for Updates* in the tray menu checks at any time.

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

Tests: `python -m pytest tests`. Code layout and how to add a clock, a celebration or a character: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Credits

Made by **SHM Tools**, with credits to **Aashish**, **Koustav** and **Abinav**.
