# Changelog

## Unreleased

- New hand-drawn character art for Saiyan Clash, Sonic Dash and their celebrations, the power-up and the Kamehameha celebrations.
- New clock **Fusion Dance**: Goten and Trunks close in and fuse into Gotenks at the target.
- New clock **Kamehameha**: Goku charges all day and fires at the target.
- **Ninja Duel** replaces Sekiro Duel: Naruto's Rasengan against Sasuke's Chidori, clashing at the target. Anyone who had Sekiro picked is moved to it.
- **Milestone moments**: a short effect and a banner to match your clock at 25%, 50% and 75% of the target. Switch them off in Settings > FX & Sound.
- **Window Hopper** is removed, and with it numpy, so the app is smaller.
- Fix: the month folder (json, csv, detailed summary) now refreshes every 5 minutes, not only on lock, sleep or exit.
- Fix: a damaged month archive is kept as a `.bak` and rebuilt from the month folder's copy instead of being overwritten.

## 0.7.4 - 2026-12-09

- New clock styles in a Games category: **Sekiro Duel**, **Super Mario**, **Sonic Dash** and **Just Do It**, each with its own target celebration. Sekiro plays the lightning reversal (jump, catch it in mid-air, strike before landing, shock mark) and Shinobi Execution; Mario ends with Toad telling you the princess is already home; Sonic with Act Clear; Just Do It with "Get home. Do it!".
- Shenron now asks "State your wish..." and answers "Go home!". An optional setting (Settings > FX & Sound, off by default) makes it ruder.
- **Window Hopper**: a gamepad button appears in the HUD's top-right corner when the pointer is over it (and in the tray menu). It opens a little desktop platformer that runs across your windows, with its own menu. It needs nothing else installed and closes with the HUD.
- Larger package: the app now includes numpy for Window Hopper's screen scan.
## 0.7.3 - 2026-12-04

- Saiyan Clash: Vegeta is now Super Saiyan Blue Evolved while Goku is in Partial Ultra Instinct, and reaches Ultra Ego as Goku reaches Perfect Ultra Instinct.

## 0.7.2 - 2026-12-04

- Fixed: the tray icon could fail to appear at start-up (the tray menu was sometimes built before the updater was ready).
- New clock style **Saiyan Clash**: Goku and Vegeta come in from both sides and punch at the target, with its own celebration and sound. Goku climbs from Base through Super Saiyan 1, 2, 3, God and Blue to Partial and Perfect Ultra Instinct; Vegeta follows the manga: Super Saiyan 1 and 2, Majin Vegeta, God, Blue and Ultra Ego.
- Breathing Blade's Sun Breathing celebration redone: the dragon is gone; a swordsman's water arcs catch fire, the sun rises and the flame dance follows the blade.
- Redrawn figures in the celebrations (power-up, power blast, slam dunk, goal, concert), a new cat bus and forest spirit, and better arms for Shenron.
- The code is now a package with a registry for clocks and celebrations, so new ones are added in one place (see docs/ARCHITECTURE.md).
- Fixed: running a second copy of the app (from source, or an exe from another folder) could take over the "Start with Windows" entry, so the wrong copy started at sign-in. The entry is now only repaired when the program it points to no longer exists.
- Reaching the target now plays a large celebration that matches the selected clock: Shenron rising with thunder for Dragon Balls, docking at the island for the voyage, a championship for Haikyuu, and so on (21 scenes). Click to close; switch it off in Settings > FX & Sound. If the PC is locked at that moment it plays after unlock.
- The packaged app now restarts by itself to install a downloaded update (30 s notice; waits while Settings is open or the PC is locked). Pause and hidden state are kept. Switch it off in Settings > App.
- Credits: Aashish, Koustav, Abinav.

## 0.7.1 - 2026-12-03

- Six new anime clock styles: Titan Wall, Breathing Blade, Hollow Purple, Ego Striker, System Quest, Rainy Bus Stop.
- The app, exe details and installer now show SHM Tools as the maker.

## 0.7.0 - 2026-11-30

- First packaged release: single `ScreenTimeHUD.exe`, data in `%APPDATA%\ScreenTimeHUD`.
- Self-update from GitHub Releases (SHA-256 verified, installs on request or at next start).
- New Studio tab "App": version, update status, Start with Windows, import data from an older folder.
- Tray: Hide/Show overlay now works, movable Studio window, Install update / Check for Updates items.
- Haikyuu Match clock, One Piece voyage, many new anime clock styles, daily logbook with lock times.
