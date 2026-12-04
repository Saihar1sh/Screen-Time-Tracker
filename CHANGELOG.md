# Changelog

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
