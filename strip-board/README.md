# Subway strip map (Minimacy demo)

An 800×480 in-car "strip map" for the New York subway, written in Minimacy and modelled on the screens of NYC's newest subway cars. It follows one running train and shows its next stations along the route line, with **station names written at 45 degrees**.

| | |
|---|---|
| ![live](../screenshots/strip-live.png) | ![demo](../screenshots/strip-demo.png) |
| **Live:** a southbound A train approaching 181 St, running express (181, 175, 168, 145, 125, 59, 42 St…) | **Demo mode:** the bundled A train, about to reach 42 St-Port Authority |

**On the left:**
- the route bullet;
- the service ("8 Av Express");
- the destination, on two lines if needed;
- when the next stop comes up, and how many stops remain until the arrival time at the terminus.

**On the strip:**
- the next eight stations;
- the next stop on a 45° bar in the route's colour, with "NEXT STOP" above it;
- the other names climbing at 45° from their dots;
- "2 stops", "3 stops"… under each dot;
- the **transfer bullets** for each station, including connected stations (e.g. 1 2 3 7 S N Q R W at 42 St-Port Authority / Times Sq);
- "+ N more stops to …" at the end.

## Run

You need the Minimacy VM (2.1.6 or later), built from https://github.com/ambermind/minimacy (see `../mta-board/README.md`). On macOS, from the folder containing both repositories:

```sh
minimacy/bin/minimacyMacX11 -s minimacy-demos/strip-board/strip.board.mcy                       # A train, southbound
minimacy/bin/minimacyMacX11 -s minimacy-demos/strip-board/strip.board.mcy Q --direction N
minimacy/bin/minimacyMacX11 -s minimacy-demos/strip-board/strip.board.mcy A --station A27        # the next A to reach 42 St
minimacy/bin/minimacyMac    -s minimacy-demos/strip-board/strip.board.mcy --png out.png          # headless snapshot
```

Keys: Space follows another train, R refreshes, Q / Esc quits.

| Option | Meaning |
|---|---|
| `ROUTE` | Subway route: `A` (default), `C`, `1`, `Q`, … |
| `--direction S` / `N` | Southbound (default) or northbound |
| `--station ID` | Follow the train that will reach this station next (MTA GTFS parent stop id, e.g. `A27`; listed at https://demo.transiter.dev/systems/us-ny-subway/stops). Default: a running train with the most stops ahead. |
| `--offline` | Demo mode |
| `--png FILE` | Render one frame to a PNG and exit (after waiting up to 40 s for the transfer bullets) |
| `--fullscreen` | Borderless full-screen window |

Options can also be written in `strip.conf`; command-line options win.

## How the 45-degree text works

Minimacy can't rotate bitmaps or text, so `transit.ui` does it with **three shears** (A. Paeth, "A fast algorithm for general raster rotation", 1986):

```
R(45°) = ShearX(tan 22.5°) · ShearY(−sin 45°) · ShearX(tan 22.5°)
```

A shear only slides rows (or columns) sideways, which is exactly what Minimacy's native `bitmapBlit` does. So a rotation costs a few hundred one-pixel-high or one-pixel-wide blits instead of a loop over every pixel in interpreted code.

1. The label is drawn as a white mask (glyph alpha only, `tuiTextMask`), with a font at **twice** the wanted size.
2. The mask is rotated (`tuiRotate45`), smoothed down 2:1, and cached.
3. It's drawn tinted in any colour with `bitmapColoredBlit`, the same way `core.2d.font` draws ordinary text.

The same technique gives the rounded "next stop" bar (`tuiBar45`). Each label is rotated once, then served from the cache.

## Data and network states

From Transiter (https://demo.transiter.dev, fed by MTA GTFS-Realtime):

| Request | When | Size |
|---|---|---|
| `routes/<R>/trips` | once, to choose the train (and again when it reaches its terminus or disappears) | ~0.7 MB |
| `routes/<R>/trips/<id>` | the followed train, every 20 s | ~25 KB |
| `stops/<id>?skip_stop_times=true&skip_alerts=true` | each station in view, then each connected station, in the background, one at a time; cached for good | ~10–14 KB |

The route colours and names are built in (the `ROUTES` table), because Transiter's route list is 2 MB.

Network states, as on the other boards: **LIVE** (green), **DEMO** (orange: a bundled A train with its times shifted to look current, looping around 42 St), **CONNECTION LOST** (red: the last data for up to 5 minutes, then DEMO).

`sample/` holds the demo train (a southbound A, Inwood-207 St → Far Rockaway, 58 stops, trimmed) and the transfer bullets of its stations, both fetched from Transiter.

## Files

| File | What |
|---|---|
| `strip.board.mcy` | Choosing and following a train, transfers in the background, drawing |
| `transit.ui.mcy` | The widget library shared with the other boards (must stay identical; `make-sd-card.sh` checks). This board added `tuiRotate45`, `tuiTextMask`, `tuiText45`, `tuiBar45`. |
| `strip.conf` | Route, direction, and optionally the station |
| `fonts/` | Helvetica 40 and 80 px atlases; the other sizes are scaled at start-up |
| `sample/` | Demo data |

## Limitations

- **No accessibility icons:** the real screens show a wheelchair symbol at accessible stations, but Transiter doesn't provide that information.
- **Bus, rail and PATH connections** (M34 SBS, LIRR, PATH…) aren't shown, only subway transfers.
- **No borough names:** the real screens list the boroughs served; there's no clean source for them here, so the left panel shows next-stop timing instead.
- **Not tried on the Raspberry Pi yet.** It's on the SD card (`sh raspberry-pi/make-sd-card.sh --app strip …`), but choosing a train parses a 0.7 MB JSON file, which will take a few seconds there.
