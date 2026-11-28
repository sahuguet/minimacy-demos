# Testing and debugging Minimacy programs

## Compile checks

- `bin/minimacyMac -s -c app.mcy` compiles without running; no output except errors with `-s`. Run it with **each VM you target** (headless and GUI builds infer some types differently, e.g. `uiUpdate()`).
- Errors show the failing line with a caret plus "Provisional infered types". Without `-s`, the listing shows every definition and type; hidden (non-exported) names are marked ` * `.

## Running safely

- Wrap every run in a timeout and close stdin: `perl -e 'alarm 30; exec @ARGV' bin/minimacyMac -s app.mcy args </dev/null`. Programs with timers or sockets don't exit by themselves; call `exit()`.
- Intermittent stalls have been seen on macOS (a run hanging before its first frame, not reproducible on retry); a timeout turns them into a visible failure instead of a hung session.

## Visual testing without a display

- Give the app a `--png FILE` mode: create the screen with `bitmapCreate`, run the normal render once the data has arrived, `save(pngFromBitmap(bmp, false), file)`, `exit()`. Same code path as the window, no X server needed, works on the headless VM. Look at the PNG (and crop/zoom regions with Python PIL) before claiming a layout works.
- Real X11 window on macOS (XQuartz): run the X11 VM in the background, then `/opt/X11/bin/xwd -silent -name "<window title>" -out win.xwd` and convert. XWD → PNG in Python: header is 25 big-endian uint32; `header_size=h[0]`, `w=h[4]`, `height=h[5]`, `byte_order=h[7]`, `bytes_per_line=h[12]`, `ncolors=h[19]`; pixels start at `header_size + ncolors*12`, raw mode `BGRX` when byte_order is 0. (`screencapture` usually lacks permission.)
- You can't send keys to the window without extra tools; instead, test key handlers by calling them directly.

## Driving logic from a scratch copy

To test state machines (connection states, theme toggles, data expiry) without waiting or unplugging networks: copy the app to a scratch directory, patch the snapshot path (e.g. right before `save(...)`) with a sequence of direct calls — `onKey('t')`, `onData(0, "A15N", nil)` to simulate a failed fetch, shifting stored timestamps to simulate elapsed time — and `echoLn` the state after each step. Keep the real code untouched.

## Demo data can hide time bugs

If a demo mode shifts sample times to look current (a common trick for signage), it also hides any error in absolute time handling, such as wrong timestamp parsing or time zones. Always render with **live** data too, and print parsed times with `fullDate` when something looks empty or misplaced.

## Memory

- `gc(); echoLn strFormat("> heap: * bytes", memoryRecount());` gives live heap bytes. Process-level peak: `/usr/bin/time -l` (macOS) → "maximum resident set size".
- Bitmaps dominate: 4 bytes/pixel for screens and font atlases. A temporary large bitmap (e.g. an atlas only used to derive a scaled font) is freed once unreferenced.
