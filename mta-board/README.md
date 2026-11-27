# MTA countdown board (Minimacy demo)

A NYC-subway countdown clock written in Minimacy, plus `transit.ui`, a small reusable
widget library for public-transport displays.

## Run

You need the Minimacy VM (2.1.6 or later). Build it once from a checkout of
https://github.com/ambermind/minimacy (macOS; needs Xcode command-line tools, and XQuartz for the window):

```sh
cd minimacy/macos/cmdline
make x11      # -> minimacy/bin/minimacyMacX11  (window)
make nox      # -> minimacy/bin/minimacyMac     (headless)
```

Then point it at the board (paths relative to where both repositories are checked out):

```sh
minimacy/bin/minimacyMacX11 -s minimacy-demos/mta-board/mta.board.mcy            # 125 St (A15), live
minimacy/bin/minimacyMacX11 -s minimacy-demos/mta-board/mta.board.mcy R16        # Times Sq-42 St
minimacy/bin/minimacyMac    -s minimacy-demos/mta-board/mta.board.mcy --png out.png   # headless snapshot
```

The board is 800×480 (a 7-inch panel) and shows three departures. Destinations and minutes use a
60-px font made at start-up by scaling down the 80-px atlas (`tuiFontScale`). To fit another panel, change
the layout constants at the top of `mta.board.mcy`. `--fullscreen` opens a borderless window covering the
screen, for when the screen is exactly 800×480.

Options: `STOP_ID` (parent stop id without N/S), `--png FILE`, `--offline` (force demo mode),
`--south` (start on the southbound page), `--fullscreen`, `--theme dark|light|auto`.
Options can also be written in `mta.conf` next to `mta.board.mcy`, one or more per line, with `#` for comments.
Options given on the command line override it. This is how the board is configured on a bare-metal Raspberry Pi.

Keys: `N` / `S` direction, `SPACE` next page, `T` switch dark/light, `A` automatic theme, `R` refresh, `Q` / `ESC` quit.

Themes: `dark` (the default) is white on black, like MTA countdown clocks and LED signs. `light` is dark text
on white, for daylight or e-paper; its amber accent is darkened so it stays readable on white. `auto` uses
light from 7:00 to 19:00 New York time and dark otherwise, and switches by itself. The status bar shows "(auto)" while this mode is on.

Data comes straight from <https://demo.transiter.dev> over HTTPS, so the Python proxy isn't needed.
The tag in the status bar shows the connection state:

| Tag | Meaning |
|---|---|
| **LIVE** (green) | Real-time data, refreshed every 30 s |
| **DEMO** (orange) | No network and no recent real data: example departures from `sample/`, clearly labelled as not real in the status bar and the ticker. They loop forever. Stops without their own sample use the A15 one. |
| **CONNECTION LOST** (red) | A fetch failed after live data: the last real departures keep counting down for up to 5 minutes (or until they've all left), then the board switches to DEMO |

While not live, the board retries every 10 s and turns LIVE as soon as the network is back.

## Files

| file | what |
|---|---|
| `transit.ui.mcy` | widget library (themes, fonts, text fitting, route bullets, pills, arrows, marquee) |
| `mta.board.mcy` | the board: fetching, parsing, layout, timers, keys |
| `fonts/` | Helvetica 20/40/80 atlases (256 Latin-1 glyphs, `core.2d.font` format) |
| `sample/` | example departures for demo mode (A15N / A15S) |

## `transit.ui` API

- **Themes:** the `Theme` struct names colours by role: background, bars, text, secondary text, separators, accent, inactive indicators, ticker colours. `tuiThemeDark()` and `tuiThemeLight()` are the two presets. Add a theme by building another `Theme`.
- **Colours:** `tuiColorFromHex(hex, dflt)` and `tuiTextColorOn(bg)`, which picks black or white text from the background's brightness. N/Q/R/W yellow gets black text automatically.
- **Fonts:** `tuiFontScale(tf, num, den)` makes a smaller font from a bigger atlas (e.g. 3/4 turns 80 px into 60 px). `tuiFontLoad(path)` returns a `TFont` that also records cap height, measured from the 'H' glyph. `tuiFontTabular(tf)` gives digits equal widths so countdowns don't jitter.
- **Text:** `tuiText(bmp, x, yCenter, align, str, tf, color)` centres text on the cap height, not on the line box. `tuiFit(tf, str, maxW)` truncates with `...` when text is too wide. `tuiTextWidth` handles missing glyphs safely. `tuiLatin` converts UTF-8 to Latin-1.
- **Shapes:** `tuiDisc` (anti-aliased by drawing at 4× and downsampling, cached), `tuiBullet` (route bullet), `tuiPill`, `tuiArrow`, `tuiHLine`.
- **Marquee:** `marqueeCreate`, `marqueeSetText`, `marqueeSetColors` (for theme changes; keeps the scroll position), `marqueeDraw` and `marqueeSkip`. The text is rendered once into a strip, so each frame costs one blit. `marqueeDraw` returns the rectangle to pass to `uiUpdateRegion`.

## Changes from the first version (older Minimacy syntax)

- Function calls now take parentheses and commas: `f(a, b)` instead of `f a b`.
- Every branch of an `if` or `match` must have the same type, and `set` returns its value. End a branch with `; nil` when the branches differ.
- `uiUpdate()` returns a `Bitmap` on GUI VMs but nil on the headless VM. Code that compiles on one VM can therefore fail on the other, so give functions an explicit return value.
- `match` can't match string constants inside list patterns. Use `if` instead.
- Once a package uses `export`, everything not explicitly exported is hidden, **including the fields of an `export struct`**, so other packages can't read them. `transit.ui` therefore uses no `export`: names starting with `_` are private and everything else is public, as in `core.2d.font`.
- Global names (`var`, `const`) must start with an uppercase letter.
