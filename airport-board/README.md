# Airport "Next flights" board (Minimacy demo)

An 800×480 airport departures board written in Minimacy. It uses the data source of the official [airport-display example](https://github.com/ambermind/airport-display), with a card layout modelled on LaGuardia Terminal B's "Next flights" screens.

![live](../screenshots/airport-live.png)

Each card shows:
- the scheduled departure time and a status line: ON TIME, "NOW 9:50 PM" when the time has changed, DELAYED, DEPARTED, CANCELLED;
- the airline logo and the flight number;
- the destination and its airport code, e.g. "Chicago (ORD)";
- the **terminal and gate**, or "GATE TBA" until the gate is assigned (usually a few hours before departure);
- a **"departs in" dial**: minutes left, with the ring filling over the last 90 minutes;
- advice in the footer: **GO TO GATE** (green, 30 minutes or less), **RELAX** (blue), **DEPARTED** (grey), **CANCELLED** (red).

The board shows the flights scheduled within the next 90 minutes, eight per page, rotating every 8 seconds (up to 3 pages). When fewer than eight flights fall within 90 minutes (at night), it pages through the next departures instead (up to 24) and says so. Codeshare duplicates are dropped. Departed flights stay for 5 minutes; flights past due but not yet departed show "NOW" for 10 minutes.

## Run

You need the Minimacy VM (2.1.6 or later), built from https://github.com/ambermind/minimacy (see `../mta-board/README.md`).

```sh
minimacy/bin/minimacyMacX11 -s minimacy-demos/airport-board/airport.board.mcy              # LGA, live
minimacy/bin/minimacyMacX11 -s minimacy-demos/airport-board/airport.board.mcy JFK
minimacy/bin/minimacyMac    -s minimacy-demos/airport-board/airport.board.mcy --png out.png  # headless snapshot
```

**Options** (also accepted in `airport.conf`; command-line options win):

| Option | Meaning |
|---|---|
| `AIRPORT` | IATA code on avionio.com (default `LGA`) |
| `--tz newyork` / `--tz -8` | the airport's time zone: US Eastern with daylight saving (default), or a fixed offset in hours. Avionio gives local wall-clock times, and the countdown compares them with the local time there. |
| `--offline` | demo mode |
| `--png FILE`, `--page N` | render page N to a PNG and exit |
| `--fullscreen` | borderless full-screen window |
| `--terminal B` | only flights departing from that terminal, with "Terminal B" in the header. Flights whose terminal isn't known yet are kept, since it's only known once a gate is assigned. |

Keys: Space next page, R refresh, Q / Esc quit.

## Data and network states

- **Departures:** `https://www.avionio.com/widget/en/<airport>/departures` (HTML), three pages per refresh, every 60 s, parsed with `core.util.xml` as in the original example.
- **Terminal and gate:** avionio's page for each flight (e.g. `https://www.avionio.com/en/flight/b6-1199`), fetched in the background for flights in the next 2 hours and the ones on screen. Requests go one at a time, 300 ms apart. A known gate is re-checked every 15 minutes, an unassigned one every 10. Pages are looked up by flight number, so a gate is used only if the page's scheduled time and date match the card's flight.
- **Airline logos:** fetched at run time, once per airline: the square 64 px logo from `pics.avs.io`, otherwise from `images.kiwi.com`, scaled to 18 px with rounded corners. A two-letter code badge shows until a logo arrives, or when neither service has one. Logos aren't stored in this repository; they are the airlines' trademarks.

| Tag | Meaning |
|---|---|
| **LIVE** (green) | Real data |
| **DEMO** (orange) | No network and no recent real data: example flights from `sample/`, with times shifted to look current, re-shifted so they never run out, and labelled as not real |
| **CONNECTION LOST** (red) | A fetch failed after live data: the last real data for up to 5 minutes, then DEMO. While not live, the board retries every 15 s. |

`sample/` holds two pages of LaGuardia early-morning departures, trimmed to the table rows. Three statuses were edited so the demo shows every card style: UA2389 delayed, WN427 leaving a few minutes early, AA1413 cancelled. Demo mode has no network, so it shows code badges instead of logos and made-up Terminal B gates.

## Files

| File | What |
|---|---|
| `airport.board.mcy` | fetching, parsing, choosing what to show, drawing the cards, timers |
| `transit.ui.mcy` | the widget library shared with `../mta-board` (must stay identical; `make-sd-card.sh` checks) |
| `airport.conf` | default airport and time zone |
| `fonts/` | Helvetica 20 and 40 px atlases. Every other size (32, 28, 16, 12 px) is scaled from the 40-px one at start-up with `tuiFontScale`. |
| `sample/` | demo data |

## Raspberry Pi

The bare-metal SD card in `../raspberry-pi` carries both boards, and `app.conf` on the card says which one starts:

```sh
sh raspberry-pi/make-sd-card.sh --app airport "/Volumes/NO NAME"
```

## Notes for Minimacy developers

- `intFromStr` (and integer literals) wrap at 32 bits even on 64-bit builds. Avionio's millisecond timestamps (`1795813200000`) must have their last three digits removed as text before converting.
- Demo mode shifts all times, so a bug in absolute time handling can hide there. Always test live data too.
- Minimacy's HTTP client doesn't follow redirects: `fetchUrl` follows them itself with `httpGetHeader(h, "location")`.
- A global queue of callbacks (`var Tasks=fifoCreate()`) gives a "weak type error" unless every callback returns a concrete type; here they return `true`.
- New `transit.ui` widgets: `tuiRing` (anti-aliased progress dial), `tuiRoundRect` (cached rounded rectangles), `tuiShape` (anti-aliased polygon icon).
