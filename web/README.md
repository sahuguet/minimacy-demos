# Minimacy in the browser

The demos (MTA board, airport board, subway strip, movie player) running unchanged in a browser tab, on Minimacy's VM compiled to WebAssembly. With the local relay, the boards show **live** data; the movie plays with sound.

```sh
brew install emscripten            # once
sh web/build.sh                    # builds web/dist (the Minimacy checkout is expected next to minimacy-demos)
python3 web/serve.py               # then open http://localhost:8080
```

Pick a demo at the top of the page. `?app=mta|airport|strip|movie` opens one directly, and `&args=...` passes options to the program (for example `?app=mta&args=--theme%20light`). The Minimacy console (the program's output) is under the screen.

Needs a browser with **64-bit WebAssembly (Memory64)**: current Chrome, Edge and Firefox.

## How it works

Minimacy's C sources are copied and patched by `patch_src.py` (the checkout isn't modified), adding an `ON_WEB` platform. `platform/` holds what that platform needs:

| | |
|---|---|
| **VM** | Compiled with Emscripten to wasm64. Minimacy needs 64-bit words: on 32-bit WebAssembly it would fall back to 32-bit ints and floats. |
| **Threads** | One, as on bare metal: no worker threads, and a `select` that polls. When the program has nothing to do, `select` waits in JavaScript ([Asyncify](https://emscripten.org/docs/porting/asyncify.html) suspends the C stack), so the page stays responsive. A busy program still yields every 16 ms so the page can paint. |
| **Screen** | `uiStart`/`uiUpdate` copy the 32-bit ARGB back buffer into a `<canvas>`. |
| **Input** | Keys (as X11 keysyms, like the desktop versions) and mouse events become Minimacy's usual UI events. |
| **Network** | A page can't open TCP connections. Each one becomes a WebSocket to `serve.py`, which opens the TCP connection and passes bytes both ways. Minimacy does TLS itself, so HTTPS stays encrypted end to end: the relay sees only encrypted bytes. Name resolution happens in the relay. |
| **Sound** | Slices of 50 ms of 16-bit stereo at 44.1 kHz, scheduled with Web Audio about 150 ms ahead. |
| **Files** | `rom/` and the demos are preloaded into Emscripten's in-memory file system (2 MB). The movie (37 MB) is downloaded only when the movie player starts. |

JavaScript never calls into the VM: it queues events and data, and the VM polls them from `select`.

Sizes: `minimacy.wasm` is 628 KB (207 KB gzipped), plus 96 KB of JavaScript.

Measured in Chrome on an Apple Silicon Mac: the movie decodes in about 44 ms per frame at 640×360, against 19 ms for the native Mac VM. That's enough for its 12 fps.

## serve.py

Uses only the Python standard library. It serves `web/dist` and relays connections, for your own machine only:
- listens on 127.0.0.1;
- accepts WebSockets only from pages it serves;
- connects only to ports 80 and 443.

Hosted anywhere else (any static web server), the page runs without network: the boards fall back to their DEMO mode, and the movie still plays.

## Limits

- No microphone, clipboard, serial port, raw Ethernet, UDP or listening sockets.
- One program per page load (choosing another demo reloads the page).
- Safari doesn't support Memory64 yet (as far as I know).
