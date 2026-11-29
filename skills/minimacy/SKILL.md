---
name: minimacy
description: Working knowledge for the Minimacy language and VM (.mcy files, by Sylvain Huet / ambermind): current syntax and the compiler rules that trip people up, how to build and run the VM, test programs headlessly and render screenshots, its 2D graphics and bitmap-font model, HTTPS/JSON networking, and bare-metal Raspberry Pi images (boot, SD card, DHCP/NTP, screen modes, cross-compiling). Use this whenever a task involves Minimacy or .mcy code — writing or debugging a Minimacy program, porting old-syntax Minimacy code, building minimacy binaries, drawing UIs or signage with Minimacy, or putting Minimacy on a Raspberry Pi or other bare-metal target — even if the user just says "mcy" or names a file in a minimacy checkout.
---

# Minimacy

Minimacy (https://minimacy.net, book: https://minimacy.net/book, source: https://github.com/ambermind/minimacy) is a minimalist system: a ~550 KB C VM plus a standard library written in Minimacy itself (`rom/bios`, `rom/core`, `rom/driver`). The language is a statically typed, type-inferred ML-like language with C-ish syntax. Training data is thin and much of what exists online uses an **older syntax**, so verify against the checkout rather than memory.

A complete worked example (signage app, UI library, Raspberry Pi packaging) lives at https://github.com/sahuguet/minimacy-demos.

## First moves in a Minimacy task

1. **Find the checkout and the version** (`README.md`, `git log -1`, release tags). The repo has no `bin/` binaries in git; build them (see *Build & run*) or use a release tarball (`gh release download -R ambermind/minimacy`).
2. **Look up APIs in the source, not from memory.** Natives are declared in C tables with their types:
   ```sh
   grep -rhoE '"bitmapBlit", [A-Za-z_]+, "[^"]*"' src          # -> name, C function, type signature
   grep -n "^fun uiStart\|^fun onTimeout" rom/bios/*.mcy      # library functions in Minimacy
   grep -n "^export fun\|^fun " rom/core/core.net.http.cli.mcy # a package's API
   ```
3. **Compile early and often** with `-c` (compile only) on every VM you target — type errors are the main feedback loop.

## Language essentials (current syntax)

```mcy
use core.2d.font;;                       // import a package (file core.2d.font.mcy)
const SCREEN_W=800;;                     // globals: const / var, names MUST start uppercase
var Count=0;;
struct Train=[routeTr, timeTr];;         // field names are global: suffix them (…Tr) to avoid clashes
sum Shape= circleS _, rectS _ _;;        // sum type constructors

fun area(s)= match s with
	circleS r -> 3*r*r,
	rectS w h -> w*h;;

fun tick()= echoLn "tick"; nil;;

fun main()=                              // entry point of the file passed on the command line
	let [routeTr="A", timeTr=time()] -> t in      // struct literal; let <expr> -> <name/pattern> in
	let {1, 2, 3} -> arr in                       // array;  [a, b] is a tuple;  a::b::nil is a list
	(
		for x in 1::2::nil do echoLn x;           // list loop
		for v, i of arr do echoLn strFormat("*: *", i, v);   // array loop: value, index
		for i=0;i<3 do set Count=Count+1;         // C-style loop (step defaults to +1)
		onTimeout(1000, lambda()= echoLn "tick"); // closures: lambda(args)= expr
		onTimeout(2000, #tick);                   // #name = reference to a named function
		nil
	);;
```

- Statements are sequenced with `;` inside `( … )`; definitions end with `;;`. Comments are `//`.
- Call a function stored in a variable with `call f(x)`.
- Strings: `strFormat("* and *", a, b)` (each `*` is replaced), `strConcat`, `strJoin(sep, list)`. Byte escapes in literals: `"\$b7"`.
- Floats use separate operators (`+.`, `*.`, `<.`) or a `\float` prefix on an expression; ints and floats never mix implicitly.
- Names starting with `_` are private to their package.

## Compiler rules that cost time (read before writing code)

These are the errors you will actually hit. Each one was found the hard way:

- **All branches must have the same type, and `set` returns the assigned value.** `if c then set X=1 else set Y=true` fails (`Int` vs `Bool`). Same for `match` arms. Fix: end branches with `; nil` → `if c then (set X=1; nil) else (set Y=true; nil)`. The same applies to the last expression of `then`/`else` in functions whose callers unify types (e.g. a function returning `httpSend(...)` in one branch and `exit()` in another).
- **The VM you compile with changes types.** `uiUpdate()` returns a `Bitmap` on GUI VMs but `nil` on the headless VM, so a file can compile on one and fail on the other. Compile with every target VM (`-c`) and give drawing functions an explicit `nil` result.
- **Globals (`var`, `const`) must start with an uppercase letter** (`name of definition expected, should start with uppercase`). Locals and functions are lowercase.
- **`export` hides everything else in the package — including the fields of an `export struct`.** Another package then gets `field name expected (found 'x')` when reading `t.x`. If callers need struct fields, don't use `export` in that package; rely on the `_` prefix for privacy (that's what `core.2d.font` does). The compiler listing marks hidden definitions with `*` instead of `:`.
- **Char literals:** `'a'` works, `' '` does not parse — use `32`.
- **Integers parsed from text wrap at 32 bits, even on 64-bit VMs:** `intFromStr("2147483648")` is `-2147483648`, `intFromStr("1795813200000")` is `516870272`, and integer literals in source behave the same. Unix seconds fit (until 2038); millisecond timestamps don't. Cut the last 3 digits as text (`strLeft(s, strLength(s)-3)`) before converting.
- **`match` can't destructure lists with constants** (`"--png"::file::rest -> …` → `unknown label`). Use `if head(l)=="--png" then … head(tail(l)) …`.
- **"weak type error" on a global**: a global (`var Tasks=fifoCreate();;`) must end up with a fully known type. A fifo of callbacks that only ever return `nil` leaves type variables open (`fifo (fun (fun -> w1) -> w2)`): make the callbacks return a concrete value such as `true`. Compile without `-s` to see which global is weak.
- **Type errors print "Provisional infered types"** — read that list; the mismatch is usually a branch or a `set` returning a value.
- Old-syntax code (`f a b`, `fun f x y =`, `lambda x = …`, `@Type` annotations) must be rewritten to `f(a, b)`, `fun f(x, y)=`, `lambda(x)= …`.

## Build & run (desktop)

```sh
cd macos/cmdline && make nox && make x11     # macOS: bin/minimacyMac (headless), bin/minimacyMacX11 (needs XQuartz)
cd unix/linux && make nox && make x11        # Linux / Raspberry Pi OS (needs libx11-dev libxext-dev libasound2-dev)
bin/minimacyMac -s path/to/app.mcy arg1 arg2 # -s silent listing, -c compile only, -v verbose
```

- The program's directory becomes the root for `use` and for `load("fonts/x.png")` / `save(data, "out.png")`; `args()` returns the arguments after the `.mcy` file. Execution starts at `fun main()`.
- `make x11gl` on recent macOS (Tahoe) doesn't work; use `x11`.
- A Minimacy process can stay alive after `main` (timers, sockets), and occasionally stalls. **Always wrap runs in a timeout** — macOS has no `timeout`, so use `perl -e 'alarm 30; exec @ARGV' bin/minimacyMac -s app.mcy </dev/null`.
- In zsh, `$args` is not word-split: use `${=args}` when passing an option string.

Read `references/testing.md` for headless screenshot testing, capturing X11 windows, driving state machines from a scratch copy, and measuring memory.

## Graphics, fonts, UI

Read `references/graphics-fonts.md` before drawing anything non-trivial. The short version:

- `Bitmap` is always 32-bit ARGB (alpha 255 = opaque), max 24576 px a side. Primitives: fill, rect, 1-px line, circle, polygon (`core.2d.polygon`), blits with blend modes, tinted blit, smooth/nearest resize, rounded corners, gradients, PNG/JPG/GIF, QR codes. No clipping, thick lines, rotation, or anti-aliasing (draw at 4× and `bitmapResize(dst, src, true)`).
- Fonts are PNG atlases indexed **directly by character code** (Latin-1 in practice): no kerning, shaping, bidi or fallback. `fontFromTTF` needs tens of MB — build atlases offline, or scale an existing atlas down.
- Window: `uiStart(x, y, w, h, UI_NORMAL|UI_FULLSCREEN, title)`, draw into `uiBuffer()`, then `uiUpdate()` / `uiUpdateRegion(x, y, w, h)`; events via `uiOnKeyDown(lambda(code)= …)` (code = character), `uiOnClose`.
- Headless VM: no window — draw into `bitmapCreate(w, h, color)` and `save(pngFromBitmap(bmp, false), "out.png")` (`use core.2d.png.maker`).

## Sound and video

- **Audio:** `soundPlayStereo16(pcm, byteOffset, volume)` plays raw signed 16-bit little-endian stereo at **44100 Hz**; the offset is in bytes and must be a multiple of 4, which makes seeking easy. `audioStop()` stops it; `audioPlaying()` tells whether it's busy. It's present in the macOS and Linux builds (AudioToolbox, ALSA); the bare-metal Pi 4 image has no audio driver.
- **No video codec.** For movies, decode **GIF**, not JPEG or PNG. On an 800×480 frame (Apple Silicon): GIF about 30 ms, PNG about 140 ms, JPEG about 185 ms, because GIF's LZW is native C. Store frames as GIF deltas with the unchanged pixels transparent, plus key frames. Working player and converter: https://github.com/sahuguet/minimacy-demos/tree/main/movie-player
- **`bitmapFromGif` paints transparent pixels with the GIF's background colour, fully opaque.** To keep transparency, make the background index the transparent one with a key colour, then call the native `bitmapMakeColorTransparent(bmp, 0xRRGGBB)`. When writing GIFs with Pillow, use `optimize=False`, or it renumbers the palette.
- **Float comparisons need float operators** (`x>.0.0`, not `x>0.0`); a plain `>` on a Float is a type error.

## Networking & data

- **The HTTP client does not follow redirects**: a 301/302/303 arrives in the callback as that code with an empty body. Follow it yourself with `httpGetHeader(h, "location")` (keep `h` from `httpCreate`). `bitmapFromPng` decodes downloaded RGBA PNGs fine.
- HTTPS works out of the box (TLS 1.2/1.3 implemented in Minimacy). Non-blocking: `let httpCreate(nil, url, "HTTP/1.0") -> h in (httpSetTimeout(h, 8000); httpSend(h, lambda(code, data)= …))` — the callback gets `nil` data on failure/timeout, which doubles as a connectivity check. Blocking: `httpGet(url)` (uses `await`).
- JSON: `let jsonParse(data, 0) -> [json, _] in jsonStringGet(jsonFieldGet(json, "name"))`, `jsonListGet` for arrays. Strings are UTF-8 bytes; `latinFromU8` converts for Latin-1 fonts. No protobuf.
- HTML/XML (`core.util.xml`): `let htmlParse(html, 0, false) -> [xml, _] in …`, then walk with `xmlFilterChilds(node, "tag")` (a list), `xmlGetAttribute(node, "class")`. Nodes are `export sum Xml= tagXml tag attributes childs, contentXml text`. **`xmlGetContent` returns nil when a node has several children** (e.g. `Text <a>1</a>`): collect the direct `contentXml` children yourself with a `match`. HTML entities like `&amp;` may need decoding. Scraping a site's HTML is fragile: check the live markup before relying on an old example.
- Time: `time()` = Unix seconds (UTC), `date(t)` → `[y, month, d, weekday, h, m, s]`, `timeFromDate(y, mo, d, h, mi, s)`. No time-zone support: compute offsets yourself. US rules: summer time from 2:00 local on the 2nd Sunday of March to 2:00 local on the 1st Sunday of November. EU/UK rules: from 01:00 UTC on the last Sunday of March to 01:00 UTC on the last Sunday of October. Working code (6 zones, checked against Python `zoneinfo` at every 2026–2027 switch): `usOffset` / `europeOffset` in https://github.com/sahuguet/minimacy-demos/blob/main/airport-board/airport.board.mcy

## Bare metal (Raspberry Pi 4, RP2350, UEFI)

Read `references/raspberry-pi-baremetal.md` before packaging for a Pi, and `references/serial-debugging.md` as soon as a Pi shows nothing or misbehaves: wiring a USB serial cable (with a pinout diagram in `assets/`), recording the log with `scripts/serial-log.py`, reading a boot log, and loading code over the cable. Key facts: the image boots `rom/baremetal/baremetal.rpi4.boot.mcy`, mounts the SD card (its files override built-ins) and runs `start("boot")`; **all text output goes to the serial port only** (GPIO 14/15, 115200) — the screen shows the firmware rainbow until your code draws, so draw a status page first and blink the LED (GPIO 42); **the picture appears on HDMI 0** only; **networking and the clock are not set up for you** (call `netUp`/`netDhcp`, then NTP — `time()` starts at 0; Ethernet only); screen sizes come from a hard-coded table you can patch in the official image (no recompiling needed).

## When the task is a UI/signage app

Separate a reusable widget package from the app; keep state transitions explicit (e.g. LIVE / DEMO / CONNECTION LOST) and test them by driving the handler functions from a scratch copy; make layout constants derive from the target resolution; render PNG snapshots for every visual change and look at them before claiming success.
