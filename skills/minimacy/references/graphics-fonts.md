# Minimacy graphics, fonts and UI

Sources: `src/system_2d.c` (native table at the bottom, with types), `src/util_2d.c`, `rom/core/core.2d.*.mcy`, `rom/bios/bios._ui.mcy`, `rom/driver/driver.generic.display.mcy`.

## Bitmaps

- `bitmapCreate(w, h, color)` — 32-bit ARGB, `0xAARRGGBB`. Alpha 255 is opaque; 0 is transparent. Max 24576 px per side (`BITMAP_MAX_LENGTH`). Every pixel costs 4 bytes whatever the display: 800×480 = 1.5 MB, 1280×720 = 3.7 MB.
- Drawing: `bitmapFill`, `bitmapFillRectangle(b, x, y, w, h, color, blend)`, `bitmapRectangle`, `bitmapLine` (1 px), `bitmapFillCircle(b, x, y, w, h, color, blend)` — **x, y, w, h is the bounding box**, not centre/radius — `bitmapCircle`, `bitmapPolygon(b, points, color, blend)` from `core.2d.polygon` (points = array of `{x, y}`).
- Blits: `bitmapBlit(dst, x, y, src, xs, ys, w, h, blend)` (`nil` w/h = whole source), `bitmapColoredBlit(…, blend, color, colorBlend)` tints (this is how text is drawn).
- Blend: `nil`/`BLEND_NONE` copies, `BLEND_ALPHA` composites using the source alpha; also XOR, OR, AND, MAX, MIN, ADD, SUB, MUL.
- `bitmapResize(dst, src, smooth)` — sizes come from the two bitmaps. Exact 2:1 and 4:1 smooth downsampling have fast paths: **anti-aliasing = draw at 4× then resize**, e.g. a disc: fill a 4× bitmap whose transparent pixels have the same RGB as the disc (alpha 0) to avoid dark fringes, `bitmapFillCircle`, then resize.
- `bitmapCorners(b, radius, mask)` makes corners transparent (rounded rectangles: fill, corners, blit with `BLEND_ALPHA`). `bitmapGradient`, `bitmapComponents` (channel shuffles).
- No clipping region: to clip, draw into a sub-bitmap and blit it.
- **No rotation either, but it can be built cheaply.** Three shears make a rotation (Paeth 1986: `R(t) = ShearX(tan t/2) · ShearY(-sin t) · ShearX(tan t/2)`), and a shear is one `bitmapBlit` per row or column, offset sideways. This is fast because the blits are native. Work on a white mask (alpha only) drawn at 2× size, then `bitmapResize(…, true)` down 2:1 and tint with `bitmapColoredBlit(…, BLEND_ALPHA, 0xff000000|color, BLEND_MUL)`. Cache the result. Text masks: blit each glyph from `font.bmpF` with `BLEND_MAX` (not `BLEND_ALPHA`, which would square the alpha on a transparent target). Working code: `tuiRotate45`, `tuiText45` and `tuiBar45` in https://github.com/sahuguet/minimacy-demos/blob/main/mta-board/transit.ui.mcy
- Hardware export: `bitmapExport565Bytes` (TFT), `bitmapExportMonoVerticalBytes` (SSD1306-style OLED pages). Nothing for HUB75 LED matrices or e-paper yet.
- Images: `bitmapFromPng(load(path))` (`core.2d.png`), `pngFromBitmap(bmp, withAlpha)` (`core.2d.png.maker`), JPEG/GIF/BMP packages likewise. QR: `core.2d.qrcode`.

## Fonts (`core.2d.font`)

- `struct Font=[hF, baseLineF, bmpF, charsF]`. `charsF` is an **array indexed by character code**; each entry is `{BBX, BBY, BBW, BBH, DX, W}` (box in the atlas, left overhang, advance). The atlas is white with the glyph in alpha.
- Load: `fontFromBitmap(bitmapFromPng(load("x.png")))` for variable-width atlases made by `core.2d.font.maker` (red marker = glyph start, green = baseline/overhang), `fontFixedFromBitmap(bmp, w, h, baseline)` for fixed grids (`rom/rsc/fonts/LIGHT8x16.png`).
- Draw: `bitmapText(bmp, x, y, ALIGN_LEFT|ALIGN_TOP, str, font, color, background)`; horizontal `ALIGN_LEFT/RIGHT/CENTER`, vertical `ALIGN_TOP/BOTTOM/BASELINE/MIDDLE`. `…U8` variants read UTF-8 code points. `bitmapMultiLineText` wraps. `fontStringWidth`.
- Limits: no kerning, ligatures, shaping, bidi or combining marks — Latin/Greek/Cyrillic with precomposed characters only. Shipped atlases have 256 Latin-1 glyphs; a code point beyond the array (e.g. `€` U+20AC) needs an 8000-entry array. A missing glyph is skipped when drawing but **`fontStringWidth` adds `nil`**, so centred/right-aligned text misplaces — write a width function that skips nil glyphs. Convert API strings with `latinFromU8` for Latin-1 atlases.
- `ALIGN_MIDDLE` centres the full line box (accent room + descender), which looks low/high; for signage centre on cap height by scanning the 'H' glyph's alpha rows once at load.
- `fontFromTTF(ttfBytes, height, cMax)` (`core.2d.font.ttf`) rasterises in Minimacy on an 8192-px-wide 4× canvas: tens of MB for one large font, slow, and no hinting (poor below ~16 px). Use it offline only, or not at all.
- Cheap extra sizes: scale an existing atlas — `bitmapResize` the atlas by num/den and rescale each glyph box (floor the start, ceil the end) and metrics (round). 80 px → 60 px looks clean.
- Countdowns/clocks: force equal advance widths for '0'–'9' (centre each digit in the widest slot by adjusting `DX`), or numbers jitter.

## Windows and events (`rom/bios/bios._ui.mcy`)

- `uiStart(x, y, w, h, flags, title)` with `UI_NORMAL`, `UI_RESIZE`, `UI_FULLSCREEN` (X11: borderless, display-sized window; the back buffer stays w×h at the top-left), `UI_GL`. `uiBuffer()` is the back buffer; `uiUpdate()` / `uiUpdateRegion(x, y, w, h)` push it.
- Events: `uiOnKeyDown(lambda(code)= …)` — `code` is the character for printable keys (X11 runs `XLookupString`), 27 = Esc; `uiOnClick(lambda(x, y, button)= …)`; `uiOnClose(lambda()= exit())`.
- Animation: a timer loop with `onTimeout(ms, #loop)`; redraw only the changed region (a scrolling ticker = render the text once into a long strip, blit a moving window of it each frame).
- Bare metal: `uiStart` picks the smallest mode from `graphicModes()` that fits w×h and centres the buffer (`_OffX/_OffY`) — see the bare-metal reference.
- Small panels via `driver.generic.display`: `displaySetup(w, h, fUpdate)` routes `uiUpdate` to a driver callback (e.g. SSD1306 over I2C), and `keyEmulateWithGpio` maps buttons to keys.

## Design guidance for signage/UI work

- Name colours by role in a theme struct (background, panel, text, muted, separator, accent…) so dark/light/auto themes are a data change; darken accents for light backgrounds (bright amber is unreadable on white).
- Choose text colour on coloured badges from luminance (`(299r+587g+114b)/1000 >= 180` → black text), so yellow route bullets get black letters.
- Fit text: measure, then shorten with "..." (or switch to a condensed font / abbreviate) before it collides with the next column.
- On a toggle key, make every press visibly change something; a cycle that includes "auto" can resolve to the current state and look broken.
