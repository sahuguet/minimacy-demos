#!/usr/bin/env python3
"""Convert a video into a .mmov file for the Minimacy movie player (movie.player.mcy).

usage:
  python3 make-movie.py INPUT OUTPUT.mmov [--start 25] [--duration 60] [--fps 12]
                        [--width 640] [--height 360] [--key 2] [--title "..."]

Needs ffmpeg (to decode the video and its sound) and Pillow (to make the GIF frames).

Why GIF frames? Minimacy decodes GIF quickly: decompression (LZW) is native code, so an 800x480
frame takes about 30 ms on a recent Mac, against about 180 ms for JPEG. Each frame has its own
palette (255 colours + transparency). A frame stores only the rectangle that changed since the
previous one, and inside it the unchanged pixels are transparent: long transparent runs compress
very well, and Minimacy's decoder skips them, so both the file and the decoding shrink (about
40 KB and 20% of the pixels per 640x360 frame of Big Buck Bunny). A full "key" frame every --key
seconds lets the player seek, and stops small colour errors from accumulating.

File format (all integers little-endian):
  offset  size
  0       4   magic "MMOV"
  4       2   version (1)
  6       2   width
  8       2   height
  10      2   frames per second x 100
  12      4   number of frames N
  16      4   audio sample rate (44100)
  20      2   audio channels (2)
  22      2   audio bits per sample (16)
  24      4   audio offset         28  4  audio length in bytes (signed 16-bit PCM, interleaved)
  32      4   title offset         36  4  title length (UTF-8)
  40      16*N frame table: offset (4), length (4), x (2), y (2), key frame (1), padding (3)
  then    the frames (each a GIF image of the changed rectangle, drawn at x, y), title, audio
"""
import argparse, io, struct, subprocess, sys
from PIL import Image, ImageChops

def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True).stdout

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--start", type=float, default=0.0, help="start time in the source, seconds")
    ap.add_argument("--duration", type=float, default=60.0, help="seconds to convert")
    ap.add_argument("--fps", type=float, default=12.0)
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--height", type=int, default=360)
    ap.add_argument("--key", type=float, default=2.0, help="seconds between full (key) frames")
    ap.add_argument("--threshold", type=int, default=10, help="per-channel change below which a pixel counts as unchanged")
    ap.add_argument("--title", default="")
    ap.add_argument("--no-audio", action="store_true", help="leave the sound out (e.g. for the bare-metal Pi, which has no audio driver)")
    a = ap.parse_args()
    W, H = a.width, a.height

    # video: raw RGB frames at the wanted rate and size (letterboxed to keep the aspect ratio)
    vf = f"fps={a.fps},scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2"
    raw = run(["ffmpeg", "-v", "error", "-ss", str(a.start), "-t", str(a.duration), "-i", a.input,
               "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    n = len(raw) // (W * H * 3)
    # sound: 44.1 kHz, stereo, signed 16-bit little-endian, as Minimacy's audio plays it
    audio = run(["ffmpeg", "-v", "error", "-ss", str(a.start), "-t", str(a.duration), "-i", a.input,
                 "-vn", "-ac", "2", "-ar", "44100", "-f", "s16le", "-"])
    audio = audio[: len(audio) & ~3]
    if a.no_audio: audio = b""
    print(f"{n} frames {W}x{H} at {a.fps} fps, {len(audio)//4/44100:.1f} s of sound", file=sys.stderr)

    keyEvery = max(1, round(a.key * a.fps))
    T = 255                # palette index used for "transparent: unchanged since the last frame"
    KEY = (255, 0, 255)    # its colour. Minimacy's bitmapFromGif paints transparent pixels with the
                           # background colour, so the player turns this exact colour transparent
                           # again (bitmapMakeColorTransparent); no real colour may be equal to it
    canvas = None          # what the player shows after each frame (quantized), to diff against
    frames = []            # (gif bytes, x, y, key)
    for i in range(n):
        cur = Image.frombytes("RGB", (W, H), raw[i*W*H*3:(i+1)*W*H*3])
        key = (i % keyEvery == 0) or canvas is None
        if key:
            box, mask = (0, 0, W, H), None
        else:
            mask = ImageChops.difference(cur, canvas).convert("L").point(lambda v: 255 if v > a.threshold else 0)
            box = mask.getbbox() or (0, 0, 1, 1)       # nothing changed: a 1-pixel frame
            mask = mask.crop(box)
        patch = cur.crop(box)
        q = patch.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        palette = q.getpalette()[:3*255]
        palette += [0, 0, 0] * (255 - len(palette)//3)
        for c in range(0, len(palette), 3):          # keep real colours away from the key colour
            if tuple(palette[c:c+3]) == KEY: palette[c] = 254
        palette += list(KEY)
        idx = Image.frombytes("L", q.size, q.tobytes())
        if mask is not None:                           # unchanged pixels -> transparent index
            idx = Image.composite(idx, Image.new("L", q.size, T), mask)
        out = Image.frombytes("P", q.size, idx.tobytes()); out.putpalette(palette)
        buf = io.BytesIO()
        # optimize=False: Pillow would otherwise shrink and renumber the palette, moving the
        # transparent colour away from the background index the player relies on
        if mask is None: out.save(buf, "GIF", optimize=False)
        else: out.save(buf, "GIF", transparency=T, background=T, optimize=False)
        frames.append((buf.getvalue(), box[0], box[1], 1 if key else 0))
        shown = q.convert("RGB")
        if canvas is None: canvas = Image.new("RGB", (W, H))
        canvas.paste(shown, box[:2], mask)
        if i % 100 == 0:
            print(f"  frame {i}/{n}", file=sys.stderr)

    title = a.title.encode("utf-8")
    table_size = 16 * n
    data_start = 40 + table_size
    out = bytearray()
    offset = data_start
    table = bytearray()
    for gif, x, y, key in frames:
        table += struct.pack("<IIHHB3x", offset, len(gif), x, y, key)
        offset += len(gif)
    title_off = offset; audio_off = title_off + len(title)
    out += b"MMOV" + struct.pack("<HHHHIIHHIIII", 1, W, H, round(a.fps*100), n, 44100, 2, 16,
                                 audio_off, len(audio), title_off, len(title))
    assert len(out) == 40
    out += table
    for gif, _, _, _ in frames:
        out += gif
    out += title + audio
    open(a.output, "wb").write(out)
    video = sum(len(f[0]) for f in frames)
    print(f"wrote {a.output}: {len(out)/1e6:.1f} MB (video {video/1e6:.1f} MB, "
          f"{video/max(1,n)/1024:.0f} KB/frame on average, sound {len(audio)/1e6:.1f} MB)", file=sys.stderr)

if __name__ == "__main__":
    main()
