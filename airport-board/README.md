# Airport "Next flights" board (Minimacy demo)

An 800×480 airport departures board written in Minimacy, set up for **Paris Charles de Gaulle (CDG)**. It works for any airport on avionio.com; New York LaGuardia (LGA) is the other one tested. It uses the data source of the official [airport-display example](https://github.com/ambermind/airport-display), with a card layout modelled on LaGuardia Terminal B's "Next flights" screens.

| | |
|---|---|
| ![CDG live](../screenshots/airport-cdg-live.png) | ![CDG demo](../screenshots/airport-cdg-demo.png) |
| **CDG, live** at 4 AM: the morning wave, with logos and gates already assigned | **CDG, demo mode**: GO TO GATE, a time change, a cancellation |
| ![LGA live](../screenshots/airport-lga-live.png) | ![LGA Terminal B](../screenshots/airport-lga-terminal-b-demo.png) |
| **LGA, live** at 10 PM: 12-hour clock; tomorrow's 6 AM flights, gates not assigned yet | **LGA, `--terminal B`** (demo mode) |

## What each card shows

- the scheduled departure time and a status line: ON TIME, "NOW 04:05" when the time has changed, DELAYED, DEPARTED, CANCELLED;
- the airline logo and the flight number;
- the destination and its airport code, e.g. "Copenhagen (CPH)";
- the **terminal and gate** ("TERMINAL 2E · GATE K26"), or "GATE TBA" until the gate is assigned;
- a **"departs in" dial**: minutes left, with the ring filling over the last 90 minutes;
- advice in the footer: **GO TO GATE** (green, 30 minutes or less), **RELAX** (blue), **DEPARTED** (grey), **CANCELLED** (red).

**What it shows:**
- the flights scheduled within the next 90 minutes, eight per page, rotating every 8 seconds (up to 3 pages);
- at night, when fewer than eight flights fall within 90 minutes, the next departures instead (up to 24), with a different subtitle;
- departed flights for 5 more minutes, and flights past due but not yet departed as "NOW" for 10 minutes.

**What it leaves out:** codeshare duplicates, and cargo flights (FedEx, UPS, DHL, MNG… see `CARGO_WORDS`).

## Run

You need the Minimacy VM (2.1.6 or later), built from https://github.com/ambermind/minimacy (see `../mta-board/README.md`). On macOS, from the folder containing both repositories:

```sh
minimacy/bin/minimacyMacX11 -s minimacy-demos/airport-board/airport.board.mcy                 # CDG (from airport.conf)
minimacy/bin/minimacyMacX11 -s minimacy-demos/airport-board/airport.board.mcy LGA             # another airport
minimacy/bin/minimacyMacX11 -s minimacy-demos/airport-board/airport.board.mcy --terminal 2E   # one terminal
minimacy/bin/minimacyMac    -s minimacy-demos/airport-board/airport.board.mcy --png out.png   # headless snapshot
```

Keys: Space next page, R refresh, Q / Esc quit. Click the window first so it has keyboard focus. Logos and gates fill in during the first half-minute.

## Options

Options can also be written in `airport.conf`; command-line options win.

| Option | Meaning |
|---|---|
| `AIRPORT` | IATA code on avionio.com. `airport.conf` sets `CDG`. |
| `--tz Z` | The airport's time zone: `newyork`, `chicago`, `denver`, `losangeles` (US rules), `paris`, `london` (European rules), or a fixed offset in hours such as `9`. Avionio gives local wall-clock times; the countdowns compare them with the local time there. |
| `--clock 12` / `--clock 24` | 12-hour (AM/PM) or 24-hour times |
| `--terminal T` | Only flights from terminals starting with T: `2` for all of CDG terminal 2, `2E` for just 2E, `B` at LGA. "Terminal T" appears in the header. Flights whose terminal isn't known yet are kept, since it's only known once a gate is assigned. |
| `--offline` | Demo mode |
| `--png FILE`, `--page N` | Render page N to a PNG and exit (after waiting up to 40 s for gates and logos) |
| `--fullscreen` | Borderless full-screen window |

**Time zone and clock follow the airport.** The `AIRPORTS` table in `airport.board.mcy` knows 47 airports (New York, Chicago, Denver and West Coast airports with 12-hour clocks; Paris, other continental European and London airports with 24-hour clocks). So `LGA` on the command line gets New York time even though `airport.conf` says CDG. For an airport not in the table, the board warns and uses US Eastern time: add `--tz` and `--clock`. The rules were checked against Python's `zoneinfo` for 2026 and 2027, at every daylight-saving switch.

## Data and network states

- **Departures:** `https://www.avionio.com/widget/en/<airport>/departures` (HTML), three pages per refresh, every 60 s, parsed with `core.util.xml` as in the original example. At CDG, three pages cover roughly the next two hours.
- **Terminal and gate:** avionio's page for each flight (e.g. `https://www.avionio.com/en/flight/af-1750`).
  - **Which flights:** the ones the board can show, plus, with `--terminal`, every flight in the next 2 hours (the filter needs their terminals).
  - **Pace:** one request at a time, 300 ms apart. A known gate is re-checked every 15 minutes, an unassigned one every 10.
  - **Date check:** pages are looked up by flight number, and some show the previous day's flight. A gate is used only if the page's scheduled time and date match the card's flight.
- **Airline logos:** fetched at run time, once per airline: the square 64 px logo from `pics.avs.io`, otherwise from `images.kiwi.com`, scaled to 18 px with rounded corners.
  - **Fallback:** a two-letter code badge until a logo arrives, or when neither service has one.
  - **Not stored:** logos aren't in this repository; they are the airlines' trademarks.

| Tag | Meaning |
|---|---|
| **LIVE** (green) | Real data |
| **DEMO** (orange) | No network and no recent real data: example flights from `sample/`, with times shifted to look current, re-shifted so they never run out, and labelled as not real |
| **CONNECTION LOST** (red) | A fetch failed after live data: the last real data for up to 5 minutes, then DEMO. While not live, the board retries every 15 s. |

**Demo data (`sample/`):**
- two morning pages each for **CDG** (07:10–08:35) and **LGA** (6:00–7:05 AM), trimmed to the table rows. Other airports use the LGA sample.
- three statuses edited in each so the demo shows every card style: at CDG, AF1212 delayed, AF1750 leaving early and AF7300 cancelled; at LGA, UA2389, WN427 and AA1413.
- no network in demo mode, so code badges instead of logos, and made-up gates (CDG 2E K-gates, LGA Terminal B).

## Files

| File | What |
|---|---|
| `airport.board.mcy` | Fetching, parsing, gates and logos in the background, choosing what to show, drawing the cards, timers |
| `transit.ui.mcy` | The widget library shared with `../mta-board` (must stay identical; `make-sd-card.sh` checks) |
| `airport.conf` | The airport (CDG) and, commented out, a terminal filter |
| `fonts/` | Helvetica 20 and 40 px atlases. Every other size (32, 28, 16, 12 px) is scaled from the 40-px one at start-up with `tuiFontScale`. |
| `sample/` | Demo data |

## Raspberry Pi

The bare-metal SD card in `../raspberry-pi` carries both boards, and `app.conf` on the card says which one starts:

```sh
sh raspberry-pi/make-sd-card.sh --app airport "/Volumes/NO NAME"
```

This board hasn't run on the Pi yet. Expect a slower start there: the Pi runs at 600 MHz and the board scales five font sizes.

## Notes for Minimacy developers

- `intFromStr` (and integer literals) wrap at 32 bits even on 64-bit builds. Avionio's millisecond timestamps (`1795813200000`) must have their last three digits removed as text before converting.
- Demo mode shifts all times, so a bug in absolute time handling can hide there. Always test live data too.
- Minimacy's HTTP client doesn't follow redirects: `fetchUrl` follows them itself with `httpGetHeader(h, "location")`.
- A global queue of callbacks (`var Tasks=fifoCreate()`) gives a "weak type error" unless every callback returns a concrete type; here they return `true`.
- New `transit.ui` widgets: `tuiRing` (anti-aliased progress dial), `tuiRoundRect` (cached rounded rectangles), `tuiShape` (anti-aliased polygon icon).
