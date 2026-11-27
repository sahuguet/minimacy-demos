# Public-transport displays in Minimacy: notes and demo

*November 26, 2026*

This package contains:
- `NOTES.md` (this file): what Minimacy's graphics can and can't do for transit signage, how to design a UI library around that, and the size and memory of the demo.
- `mta-board/`: a working NYC-subway countdown board, plus `transit.ui`, a small reusable widget library. See `mta-board/README.md` for how to run it and the API.
- `raspberry-pi/`: how to run it on a Raspberry Pi 4 (bare-metal SD card or Raspberry Pi OS). See `raspberry-pi/README.md`.
- `skills/minimacy/`: a Claude skill with what was learned about Minimacy along the way.
- `screenshots/`: frames rendered by the demo.

| | |
|---|---|
| ![live](screenshots/live-125st.png) | ![yellow lines](screenshots/live-times-sq.png) |
| Live data, 125 St, northbound | Times Sq: black text on yellow bullets is chosen automatically |
| ![demo](screenshots/demo-mode.png) | ![x11](screenshots/x11-window.png) |
| Demo mode: no network, example departures with an orange DEMO tag | Captured from the real X11 window |
| ![light](screenshots/light-theme.png) | |
| Light theme (`--theme light`, or `auto` during the day) | |

---

## 1. Minimacy graphics: what you get

Minimacy is a small, self-contained system: a VM of about 550 KB plus system libraries written in Minimacy. Its graphics are equally minimal.

**Pixels**
- A `Bitmap` always uses **32 bits per pixel (ARGB)**, whatever the screen is. Alpha 255 means opaque. The maximum size is 24576 px on each side.
- There are two output formats for hardware panels: `bitmapExportMonoVerticalBytes` (SSD1306-type OLEDs) and `bitmapExport565Bytes` (TFT screens). There is nothing yet for HUB75 LED matrices or e-paper.
- Only one hardware display is supported today: a 128×64 OLED on the RP2350 board.

**Drawing primitives**
- Available: fill, rectangle, 1-px line, circle, filled circle, polygon, blits with 10 blend modes, tinted blits, smooth or nearest resize, rounded corners, 3-corner gradients, PNG/JPG/GIF decoding, QR codes.
- Missing: clipping regions, thick or dashed lines, rotation, anti-aliased shapes, transforms. The only way to clip is to draw into a separate bitmap and blit it.

**Fonts (the main constraint)**
- A font is a texture atlas plus an array of glyph boxes **indexed directly by character code**. There is no kerning, no ligatures, no text shaping, no bidirectional text and no combining accents. Each text draw uses one colour.
- The fonts that ship with Minimacy cover 256 Latin-1 characters. Latin, Greek and Cyrillic work if accented characters are precomposed. Arabic, Hebrew and Indic scripts won't work without writing a text-shaping engine.
- `fontFromTTF` renders on a canvas 8192 px wide, oversampled 4×. A single 64-px font temporarily needs about 50 MB, so **it can't run on a device**: fonts have to be prepared offline. TTF rendering also has no hinting, so small sizes look poor.
- A missing glyph is skipped when drawing, but `fontStringWidth` then returns a wrong width, which misplaces centred and right-aligned text.
- Because glyphs are indexed by code point, a font containing `€` (U+20AC) needs an array of about 8,000 entries.

**Data:** the system libraries include JSON, XML, HTTP and TLS clients, so SIRI or JSON APIs work directly. There is no protobuf library, so GTFS-Realtime needs a small decoder or a converting service such as Transiter.

## 2. Recommendations for a transit UI library

1. **Prepare fonts offline; the device only loads PNG atlases.** Keep only the glyphs the network needs. Wrap fonts to add:
   - a sparse lookup for characters such as `€`, `→` and pictograms;
   - a fallback glyph, so width measurement never fails;
   - **equal-width digits**, so countdowns don't jitter;
   - an optional table of kerning pairs.

   For LED and small panels, use hand-drawn pixel fonts, as real transit signs do.
2. **Describe each display as a profile:** resolution, palette (mono, amber, RGB565, e-paper), height of the horizontal strips used for drawing, export function, partial updates and animation allowed or not, and rotation. Drawing in strips is what makes small microcontrollers feasible.
3. **Use a fixed layout tree:** rows and columns of fixed or proportional size, with nodes for text, route bullet, icon, marquee, clock and QR code. Draw each node into its own box, then update only the screen areas that changed (`uiUpdateRegion`).
4. **Transit components:**
   - route bullet with text contrast chosen automatically;
   - departure row;
   - text fitting: try a condensed font, then abbreviations, then an ellipsis, then scrolling;
   - paged departure board;
   - scrolling ticker;
   - disruption banner;
   - line diagram;
   - recolourable pictograms;
   - QR code linking to more information;
   - alternating languages.
5. **Add the missing primitives in Minimacy code first:** thick lines, rounded outlines, anti-aliasing by drawing at 4× and downsampling, rotation. Move a primitive to C only when it is too slow.

## 3. The demo (`mta-board/`)

An 800×480 board (a 7-inch HDMI panel) in the style of MTA countdown clocks, with three departures. Destinations and minutes use a 60-px font made at start-up by scaling down the 80-px atlas, so one large atlas can serve several sizes.
- **Header:** station name, direction arrow and headsign, New York time (with US daylight-saving rules), page dots.
- **Three departures:** a route bullet in the line's colour (taken from the API), the destination shortened to fit, and minutes counting down every second ("Due" in amber).
- **Bottom:** a scrolling ticker and a status bar whose tag shows the connection state: LIVE (green), DEMO (orange, example data when there is no network), or CONNECTION LOST (red).
- **Behaviour:** switches between northbound and southbound every 10 s and refreshes the data every 30 s.
- **Themes:** dark (the default, white on black like MTA clocks), light (dark text on white, with a darker amber that stays readable), and auto (light from 7:00 to 19:00 New York time, switching by itself; the status bar shows "(auto)"). Every colour in the layout is looked up by role from a `Theme`, so adding a theme means writing one struct.
- **Keys:** N, S, Space, T (switch dark/light), A (automatic theme), R (refresh), Q.

```sh
cd minimacy/macos/cmdline && make x11 && make nox && cd ../../..   # build the VMs (macOS + XQuartz)
minimacy/bin/minimacyMacX11 -s minimacy-demos/mta-board/mta.board.mcy                 # window, 125 St (A15)
minimacy/bin/minimacyMacX11 -s minimacy-demos/mta-board/mta.board.mcy R16             # any stop id
minimacy/bin/minimacyMac    -s minimacy-demos/mta-board/mta.board.mcy --png out.png   # headless, one frame
```
`--offline` forces demo mode. `--south` starts on the southbound page. `--theme dark|light|auto` picks the theme.

**Changes from the first version:**
- Minimacy fetches `demo.transiter.dev` over HTTPS itself (about 180 ms per request, about 30 ms to parse 94 KB of JSON), so the Python proxy is gone.
- Route bullets are drawn, not loaded as per-line PNG icons, so every line works.
- When there is no network, the board switches to a clearly labelled demo mode with example departures that never run out. When the connection drops after live data, it keeps the last real departures for up to 5 minutes, flagged CONNECTION LOST, then switches to demo. It retries every 10 s while not live.
- The code is split in two: `transit.ui.mcy` (reusable widgets) and `mta.board.mcy` (the app).

**Porting from the older Minimacy syntax:**
- Calls take parentheses and commas: `f(a, b)` instead of `f a b`.
- Every branch of an `if` or `match` must have the same type, and `set` returns its value. End a branch with `; nil` when the branches differ.
- Character literals like `' '` don't parse; use the code (`32`).
- `match` can't compare string constants inside list patterns; use `if`.
- `uiUpdate()` returns a `Bitmap` on GUI VMs but nil on the headless VM, so code that compiles on one can fail on the other. Give functions an explicit return value.
- Once a package uses `export`, everything not explicitly exported is hidden, including the fields of an `export struct`. A library whose structs are meant to be read by callers, such as `Theme`, must therefore not use `export`; rely on the `_` prefix for private names instead, as `core.2d.font` does.
- Global names must start with an uppercase letter.

## 4. Size and memory (macOS, measured)

**On disk**

| Piece | Size |
|---|---|
| VM binary (one architecture) | about 550 KB (about 430 KB of code); 1.1 MB for the build containing both Intel and Apple Silicon |
| System libraries (`rom/`, shipped as source and compiled at startup) | 1.3 MB on disk; the board compiles only the few it uses |
| Demo (`mta-board/`) | 272 KB, of which 240 KB is fonts |

**Minimacy heap, after garbage collection**

| Point | Heap |
|---|---|
| Empty program | 0.6 MB |
| After loading fonts | 4.9 MB |
| After the first frame | 7.6 to 7.7 MB |

The heap is almost entirely bitmaps:
- fonts: about 3 MB. The 60-px atlas is 768×608×4 = 1.9 MB. The 80-px atlas it's made from (3.3 MB) is only needed during start-up and is then freed.
- screen buffer: 1.5 MB (800×480×4);
- ticker strip: about 0.6 MB.

**Whole process**
- Headless snapshot: 38 to 39 MB peak (includes the start-up font scaling).
- X11 window over 70 s (measured with the earlier 1280×720 layout): 32 to 46 MB, not growing (it fell back after each refresh). CPU about 1–3%. The 800×480 layout uses about 3 MB less heap.
- The rest of the process memory is X11 libraries, the window's copy of the frame, and allocator overhead.

**What this means for hardware**
- A Raspberry Pi 4 or a UEFI PC has plenty of room.
- The RP2350 (520 KB of RAM) can't run this layout: the screen buffer alone (1.5 MB) is three times its RAM. A board for that chip needs a smaller panel, drawing in strips, and small pixel fonts.
- Easy savings: cut fonts down to the characters actually used (printable ASCII is under half of each atlas), and drop the 80-px font where the layout allows.

## 5. Caveats

- **Intermittent stall:** during measurement, two headless runs froze before drawing and hit a 40-second timeout. One was in offline mode, so the network wasn't the cause. I couldn't reproduce it: 9 later runs all finished in about 1 s. The cause is unknown; watch for it.
- **Testing scope:** tested only on macOS (Apple Silicon, XQuartz) with the VM built from `main` at version 2.1.6. Not tried on a Raspberry Pi or on bare metal.
- **Fonts:** the Helvetica atlases come from the earlier `mta_display` version of this demo. Check the font licence before publishing them.
- **Data source:** `demo.transiter.dev` is a public demo server with no availability guarantee. For production, run Transiter yourself or decode GTFS-Realtime directly.
- **Not implemented:** service-alert text (the stop endpoint returns only alert ids), track numbers, accessibility audio.
