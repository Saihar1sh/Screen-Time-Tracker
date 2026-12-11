# How the code is laid out

`screen_time_hud.py` is only the entry point. Everything lives in the `sthud` package.

```
sthud/
  version.py      app name, version, credits, update repository
  config.py       target, start hour, folders (data home), file names
  settings.py     DEFAULT_PREFS and layout constants
  themes.py       colour themes and fonts
  util.py         formatting, colour maths, geometry
  storage.py      reading and writing the data files        daylog.py    the daily logbook
  system.py       start-with-Windows, relaunch              watcher.py   lock / sleep / shutdown events
  updater.py      GitHub release check, verified download   win32.py     Windows calls
  sound.py        synthesised sound effects                 fx.py        particles, ambient layers, banners
  shapes.py       window shapes                             widgets.py   small Tk widgets
  art/            reusable drawing (characters, poses, energy effects)
  clocks/         the clock skins, one module per pack
  finales/        the target-met celebrations
  app/            the application object: one mixin per feature, Studio tabs in app/studio/
```

`app/hud.py` builds `ScreenTimeHUD` out of those mixins. Values that can change while running are read through
their module (`config.TARGET_SECONDS`, `version.APP_VERSION`), never imported by name.

## Add a clock

1. Create `sthud/clocks/mypack.py` with a `CLOCKS` tuple and a mixin class:

   ```python
   from .registry import ClockSpec

   CLOCKS = (ClockSpec("rocket", "Rocket Launch", "🚀", (220, 90), "adv", "Fuel fills until lift-off",
                       finale="classic", order=60),)

   class RocketClocks:
       def _draw_rocket(self, c, w, h, S, P):
           ...
   ```

2. Add `(mypack, mypack.RocketClocks)` to `PACKS` in `sthud/clocks/__init__.py`.

The menus, categories, size, favourites and Studio descriptions all follow from the `ClockSpec`.

| `S` (state) | meaning | `S` (state) | meaning |
|---|---|---|---|
| `pct` | progress to the target, 0..1 | `el`, `over` | seconds worked / past the target |
| `met` | target reached | `text` | the time, formatted as the user chose |
| `t` | animation clock (stops when paused) | `now` | wall clock |
| `active`, `waiting`, `off` | why it is or is not counting | `h`, `m`, `s` | the parts of the time |

`P` holds the theme colours; `P["running"]` is false when paused. Helpers: `self._vy_outlined` (text that stays
readable on any background), `self._vy_tone` (grey out when paused), `self._fit` (largest font that fits),
`self._anim_state` (a dict for state kept between frames).

## Add a celebration

1. In a module under `sthud/finales/`, add a `FinaleSpec` to `SCENES` and a method on that module's class:

   ```python
   FinaleSpec("rocket", "LIFT-OFF!", "target reached", appear=2.0, sound="win")

   def _fin_rocket(self, c, W, H, u, t, P, info):   # t = seconds since the start, u = H / 420
       ...
   ```

2. Point a clock at it with `finale="rocket"`. A new module also goes into `PACKS` in `sthud/finales/__init__.py`.

The engine handles the window, fading, the title, locked-PC deferral and the on/off switch. Shared pieces are in
`finales/common.py` (sky, stars, rays, lightning, fireworks, confetti, outlined text). Facts a scene wants to show
go in an optional `_fin_<key>_info(info)` method.

For a new sound, add its name to `SOUND_NAMES` and a branch in `_recipe` in `sound.py`.

## Characters and moves (`sthud/art/`)

| module | holds |
|---|---|
| `fighter.py` | `Look` (what a character wears), poses, `blend`, `draw_fighter` |
| `saiyans.py` | Goku, Vegeta, `GOKU_FORMS` and `VEGETA_FORMS` |
| `slayers.py` | the Demon Slayer swordsman, sword stances, the black blade |
| `ninja.py` | the Valley of the End, Rasengan, Chidori and their clash; where the jutsu hand is in each picture |
| `sprites.py` | hand-drawn pictures from `artwork/` (in `art/pictures/`) put on a canvas |
| `mario.py`, `sonic.py` | sprites and level pieces (`pixel.py` draws letter-grid sprites) |
| `motivator.py` | the Just Do It man and his poses |
| `athletes.py` | basketball player, footballer, idol and their moves |
| `effects.py` | `aura`, `crackles`, `motes`, `sweep_arc` (flame or water crescents) |

- **New character:** return a `Look` (hair outline in head radii, colours, and optional clothes such as `armor`,
  `haori`, `shorts`, `skirt`, `number`).
- **New move:** copy a pose with changed joints, e.g. `dict(STANCE, ha_f=(40, -80))`, and `blend` between poses.
- **Draw:** `draw_fighter(canvas, x, feet_y, scale, pose, look, face=1)` returns the joint positions, so props can be
  put in a hand.
- **New Saiyan stage:** add a `Form` to both `GOKU_FORMS` and `VEGETA_FORMS` (same length); the clock and the
  celebration split their timeline by the count. Update `CLASH_FORMS` in `sound.py` too, and keep `CLASH_IMPACT` after `CLASH_STEP * CLASH_FORMS`.

## Window Hopper (`sthud/hopper/`)

`game.py` is the desktop platformer (its own Tk root, full-screen click-through overlay); the HUD starts it as a separate
process with `--hopper` (`main.py` routes it before the single-instance guard), so it cannot slow the clock. `launcher.py`
finds, closes and toggles it by its window title. The button is `app/hopper.py` (`HopperMixin`, drawn over the timer row
while the pointer is over the HUD) and there is a tray item. Needs numpy for the screen scan (window edges only without it).

## Testing

```
python -m pytest tests
```

Set `STHUD_HOME` to an empty folder before running a second or experimental copy. The copy then keeps its data there,
and uses its own single-instance lock and startup name, so the installed app and your real records are left alone.
