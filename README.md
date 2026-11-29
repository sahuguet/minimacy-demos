# Minimacy demos

Demos built with [Minimacy](https://minimacy.net) ([source](https://github.com/ambermind/minimacy)), the minimalist computing system by Sylvain Huet. They need the Minimacy VM, version 2.1.6 or later.

## MTA countdown board

A NYC-subway countdown board for an 800×480 display. It shows real-time departures from MTA GTFS-Realtime (via [Transiter](https://demo.transiter.dev)), fetched over HTTPS by Minimacy itself.

| | |
|---|---|
| ![live](screenshots/live-125st.png) | ![demo](screenshots/demo-mode.png) |
| Live data, dark theme | No network: demo mode, clearly labelled |
| ![yellow lines](screenshots/live-times-sq.png) | ![light](screenshots/light-theme.png) |
| Text colour on bullets chosen automatically | Light theme |

**Features**
- three departures, with route bullets in the line's own colour;
- countdowns updated every second and a scrolling ticker;
- northbound/southbound pages;
- dark, light and time-of-day themes;
- LIVE / DEMO / CONNECTION LOST states.

**Where things are**

| Folder | What |
|---|---|
| [`mta-board/`](mta-board/) | The app (`mta.board.mcy`) and `transit.ui`, a small widget library for transit displays: themes, fonts and font scaling, text fitting, route bullets, status tags, scrolling ticker |
| [`airport-board/`](airport-board/) | The airport board (`airport.board.mcy`) with its copy of `transit.ui` |
| [`strip-board/`](strip-board/) | The subway strip map (`strip.board.mcy`) with its copy of `transit.ui` |
| [`movie-player/`](movie-player/) | The movie player (`movie.player.mcy`), the converter (`make-movie.py`) and `get-bbb.sh` |
| [`web/`](web/) | All four demos in a browser tab: Minimacy's VM compiled to WebAssembly, with a canvas screen, Web Audio, and a local relay for live data (`web/build.sh`, then `python3 web/serve.py`) |
| [`raspberry-pi/`](raspberry-pi/) | Running the boards on a Raspberry Pi 4; one SD card carries all three, and `app.conf` picks which starts (ready-made SD card zip under [Releases](https://github.com/sahuguet/minimacy-demos/releases/latest)): a bare-metal SD card (Minimacy only, no Linux), or Raspberry Pi OS. Includes a rebuilt Minimacy image with an 800×480 screen mode and the patch for it. |
| [`NOTES.md`](NOTES.md) | What Minimacy's graphics and fonts can and can't do, how to design a transit UI library around that, porting notes, and size/memory measurements |
| [`skills/minimacy/`](skills/minimacy/) | A [Claude skill](https://docs.claude.com/en/docs/claude-code/skills) with practical knowledge of Minimacy, so Claude can work with the language and its tools reliably |

## Airport "Next flights" board

Departures for an airport as a grid of flight cards, set up for **Paris CDG** and also tested with **New York LaGuardia**. The cards are modelled on LaGuardia Terminal B's screens, and the data source is the one used by the official [airport-display example](https://github.com/ambermind/airport-display). Same 800×480 display.

| | |
|---|---|
| ![CDG live](screenshots/airport-cdg-live.png) | ![CDG demo](screenshots/airport-cdg-demo.png) |
| CDG, live: airline logos, terminals and gates, 24-hour clock | CDG, demo mode: GO TO GATE, a time change, a cancellation |

**Features**
- a "departs in" dial on every card;
- airline logos, plus terminal and gate (fetched per flight); `--terminal 2E` turns it into a single-terminal board;
- the time zone and 12/24-hour clock follow the airport (47 known airports, US and European daylight-saving rules); cargo flights are left out;
- time-change and delay notices;
- GO TO GATE (30 min or less) and RELAX advice, plus departed and cancelled cards;
- eight cards per page, rotating every 8 s;
- the same LIVE / DEMO / CONNECTION LOST states as the MTA board.

Code in [`airport-board/`](airport-board/).

## Subway strip map

An in-car "strip map" like the screens of NYC's newest subway cars. It follows a real train and shows its next stations along the route line, **with station names at 45°**. Minimacy can't rotate anything, so `transit.ui` rotates text with three shears done by fast native blits. The board shows NEXT STOP, "2 stops, 3 stops…", and transfer bullets per station. Same 800×480 display.

| | |
|---|---|
| ![strip live](screenshots/strip-live.png) | ![strip demo](screenshots/strip-demo.png) |
| Live: a southbound A train running express from 181 St | Demo mode: about to reach 42 St-Port Authority |

Code in [`strip-board/`](strip-board/).

## Movie player

Plays a movie with sound (one minute of Big Buck Bunny, © Blender Foundation, CC BY 3.0) in Minimacy, which has no video codec. A desktop script converts the film into GIF delta frames, where unchanged pixels are transparent, plus raw PCM sound. Minimacy decodes GIF with native code, so playback runs at about 19 ms per frame on a Mac, and the sound is the clock.

| | |
|---|---|
| ![movie](screenshots/movie-player-1.png) | ![movie](screenshots/movie-player-2.png) |

Code in [`movie-player/`](movie-player/); run `movie-player/get-bbb.sh` first to make the movie file.

## In the browser

`web/` compiles Minimacy's VM to WebAssembly, and the same four programs run in a browser tab: the boards with live data (through a small local relay, since a page can't open TCP connections), and the movie with sound. See [`web/README.md`](web/README.md).

## Quick start (macOS)

```sh
git clone https://github.com/ambermind/minimacy
git clone https://github.com/sahuguet/minimacy-demos
cd minimacy/macos/cmdline && make nox && make x11 && cd ../../..   # X11 build needs XQuartz
minimacy/bin/minimacyMacX11 -s minimacy-demos/mta-board/mta.board.mcy
minimacy/bin/minimacyMacX11 -s minimacy-demos/airport-board/airport.board.mcy
minimacy/bin/minimacyMacX11 -s minimacy-demos/strip-board/strip.board.mcy
```

## Status and caveats

- **Raspberry Pi:** the bare-metal SD card runs on a Pi 4 with an 800×480 HDMI panel (on HDMI 0), in DEMO mode; live data over Ethernet and the Raspberry Pi OS route haven't been tried on hardware yet. See `raspberry-pi/README.md`.
- **Fonts:** the Helvetica font atlases in `mta-board/fonts/` are bitmaps rendered from Helvetica. Check the licence before redistributing them.
- **Other licences:** the Raspberry Pi firmware files are covered by `raspberry-pi/sd-card/LICENCE.broadcom`. Minimacy itself is GPL-3.0: `minimacyRpi4.img` is the official Minimacy 2.1.6 image with its screen-mode table patched by `raspberry-pi/image-build/patch-official-image.py`; sources are at https://github.com/ambermind/minimacy.

## Using the Claude skill

Copy `skills/minimacy/` to `~/.claude/skills/minimacy/` (all projects) or to `.claude/skills/minimacy/` inside a project. Claude Code then loads it automatically whenever a task involves Minimacy or `.mcy` code.
