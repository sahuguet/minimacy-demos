# Movie player (Minimacy demo)

Plays a movie, with sound, in Minimacy, which has no video codec. Shown here with one minute of [Big Buck Bunny](https://peach.blender.org/) (© 2008 Blender Foundation, CC BY 3.0).

| | |
|---|---|
| ![playing](../screenshots/movie-player-1.png) | ![playing](../screenshots/movie-player-2.png) |

## Run

```sh
cd minimacy-demos/movie-player
sh get-bbb.sh                       # downloads the film (116 MB) and makes media/bbb.mmov (one minute, 37 MB)
cd ../..
minimacy/bin/minimacyMacX11 -s minimacy-demos/movie-player/movie.player.mcy
```

`get-bbb.sh` needs **ffmpeg** (`brew install ffmpeg`) and **Pillow** (`pip3 install pillow`). The movie file isn't in git (`media/` is ignored); run the script to make it.

Keys: **Space** pause/play, **← →** seek 10 s, **M** mute, **I** statistics, **Q** / Esc quit. Click the window first so it has keyboard focus. The movie loops.

| Option | Meaning |
|---|---|
| `MOVIE.mmov` | Movie to play (default `media/bbb.mmov`) |
| `--native` | Show the movie at its own size instead of scaling it to 800 px wide |
| `--png FILE --at S` | Headless: render the frame at S seconds into a PNG and exit |
| `--bench` | Headless: decode every frame as fast as possible and report the speed |
| `--fullscreen` | Borderless full-screen window |

Any other video can be converted:

```sh
python3 make-movie.py input.mp4 media/mine.mmov --start 0 --duration 90 --fps 12 --width 640 --height 360 --title "My film"
```

## How it works

**Choosing a frame format:** Minimacy can decode JPEG, PNG and GIF. Measured on an Apple Silicon Mac for an 800×480 frame:

| Format | Decode time | Why |
|---|---|---|
| JPEG | ~185 ms | mostly written in Minimacy |
| PNG | ~140 ms | |
| **GIF** | **~30 ms** | decompression (LZW) is native C |

So a movie is a sequence of GIF images, prepared on a desktop by `make-movie.py`.

**Making GIF work for film:**
- **Delta frames.** Each frame stores only the rectangle that changed since the previous one, and inside it, the **unchanged pixels are transparent**. Long transparent runs compress very well, and the decoder skips them. On Big Buck Bunny at 640×360: about **35 KB per frame**, with only about **20% of the pixels** to draw. That's three times smaller than full frames, and about five times faster to decode.
- **Key frames.** A full frame every 2 seconds lets the player seek and catch up, and resets small colour errors.
- **Colours.** Each frame has its own palette: 255 colours, plus one for "transparent". Big Buck Bunny is a cartoon, so dithering is off: it made files bigger without visible gain.

**Sound:** stored as raw 16-bit stereo PCM at 44.1 kHz, which is what Minimacy's `soundPlayStereo16` plays (with an offset, so seeking is easy).

**Sync:** the sound is the clock. Each tick, the player decodes up to the frame due at the current time (at most 4 per tick). If it falls behind by more than a key-frame interval, it jumps to the next key frame instead of drifting. Pictures are scaled from 640×360 to 800×450 with the native `bitmapResize` (about 1 ms).

**Measured on the Mac:** 19 ms per frame on average (worst 26 ms), so up to about 50 fps; the movie needs 12. CPU use while playing is about 30%.

### The `.mmov` format

All integers are little-endian.

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | `MMOV` |
| 4 | 2 | Version (1) |
| 6 | 2 + 2 | Width, height |
| 10 | 2 | Frames per second × 100 |
| 12 | 4 | Number of frames N |
| 16 | 4 + 2 + 2 | Audio rate, channels, bits per sample |
| 24 | 4 + 4 | Audio offset and length |
| 32 | 4 + 4 | Title offset and length (UTF-8) |
| 40 | 16 × N | Per frame: offset, length, x, y, key flag |

The table is followed by the GIF frames, the title and the audio.

## Two traps, for Minimacy developers

- **`bitmapFromGif` fills transparent pixels with the GIF's background colour**, fully opaque. So the converter makes the transparent index also the background index, with a key colour (magenta) that no real pixel uses. The player then turns that colour transparent with the native `bitmapMakeColorTransparent` before drawing the frame over the previous picture.
- **Pillow "optimizes" GIF palettes by default**, shrinking and renumbering them. That moved the transparent colour while the background index stayed at 255, and unchanged areas came out black. `make-movie.py` saves with `optimize=False`.

## Raspberry Pi

`../raspberry-pi/make-image.sh --app movie` builds a disk image that boots straight into the player. It hasn't run on a Pi yet. What to expect:
- **No sound on bare metal:** the Minimacy Pi 4 image has no audio driver. Raspberry Pi OS (Linux, ALSA) has one.
- **A smaller movie:** the Pi decodes much more slowly than the Mac and runs at 600 MHz on bare metal. The image uses a Pi-sized movie, 400×225 at 8 fps without sound (`--width 400 --height 225 --fps 8 --no-audio`), 9 MB for one minute. It decodes in 10 ms per frame on the Mac and is shown scaled to 800×450.
- **Statistics on the serial port:** every 10 s the player prints frames shown per second, decode time and frames skipped (GPIO 14/15, 115200 baud). That's how to check the Pi keeps up. If it doesn't, try `--fps 6` or a smaller `--width`.

## Credits

Big Buck Bunny: © 2008 Blender Foundation, www.bigbuckbunny.org, licensed under [Creative Commons Attribution 3.0](https://creativecommons.org/licenses/by/3.0/). The movie file isn't distributed here; `get-bbb.sh` downloads the film from the Blender Foundation.
