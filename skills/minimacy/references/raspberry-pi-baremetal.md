# Minimacy on a Raspberry Pi (bare metal and Raspberry Pi OS)

## Two routes

| | Bare metal (`bin/minimacyRpi4.img`) | Raspberry Pi OS |
|---|---|---|
| Boards | Pi 4 only (Pi 5 support is minimal: one 1920×1080 mode) | Pi 4 / Pi 5 |
| Build | prebuilt in the release tarball, or cross-compile | `cd unix/linux && make x11` on the Pi (`build-essential libx11-dev libxext-dev libasound2-dev`); `make pi` = X11+GL |
| Network | Ethernet only, set up by your code | OS (Ethernet/Wi-Fi) |
| Clock | starts at 0 every boot — use NTP | OS |

Release tarballs (`gh release download <ver> -R ambermind/minimacy -p 'minimacy-bin-*.tgz'`) contain sources, `rom/`, `bin/minimacyRpi4.img` and `baremetal/raspberry-pi/sd/` (`start4.elf`, `fixup4.dat`, `bcm2711-rpi-4-b.dtb`, `config.txt`, Broadcom licence). Their Linux binaries are **x86-64** — rebuild on the Pi.

## Bare-metal boot sequence (`rom/baremetal/baremetal.rpi4.boot.mcy`)

1. USB (keyboard, mouse, storage) and Ethernet driver init; SD card mounted at the program root.
2. `.mcy` files on the card (depth ≤ 2) are imported into a RAM romdisk. Mounts are prepended, so **files on the card override the built-in ones** — a `boot.mcy` at the card root replaces the default console.
3. `start("boot")`.

So an SD card = firmware files + `config.txt` + `minimacyRpi4.img` + your `boot.mcy` + your app files (`load("fonts/x.png")` reads the card).

## Seeing what happens: serial console, screen, LED

- **All text output (start-up log, compiler errors, `echoLn`) goes only to the UART** (`consoleWrite` → `uartPut` in `raspberry-pi-hw.c`), never to HDMI. The screen keeps the firmware's **rainbow** until a program calls `uiStart` and draws. So a boot file that does network set-up first shows nothing but a rainbow for many seconds; open the screen and draw a status page before anything slow.
- Serial (details, wiring diagram and log examples in `serial-debugging.md`): PL011 UART0 on GPIO 14 (TXD, header pin 8) / GPIO 15 (RXD, pin 10), GND pin 6, **115200 8N1**, configured by Minimacy itself (no `config.txt` setting needed). A 3.3 V USB-TTL cable shows up on macOS as `/dev/cu.usbserial-*`. To capture it non-interactively, open the device with Python's `termios` (raw, `B115200`, `CS8|CREAD|CLOCAL`, VMIN=VTIME=0) and `select`/`read` in a background job; `stty -f` + `cat` is unreliable on macOS.
- The log shows the whole story: RAM/board revision, `Minimacy - … 2.1.6/RPi4`, each package compiled, USB/Ethernet/SD detection (`Eth: not connected` when there's no cable), the romdisk built from the card, `graphic mode N WxH` when `uiStart` succeeds, then your own `echoLn`s.
- Liveness without a screen: blink the green ACT LED, which is GPIO 42 on the Pi 4: `use driver.rpi4.gpio;; gpioSetDir(true, gpioInit(42)); gpioPut(on, 42)`.
- **Rainbow forever with a healthy log (`graphic mode … ` printed)** = the picture goes to the other HDMI port. Minimacy's framebuffer appears on **HDMI 0** (next to USB-C power); `hdmi_force_hotplug=1` also targets HDMI 0 only. Put the panel on HDMI 0.
- `graphicW()` returns nil when the requested mode was refused: check it after `uiStart` and fall back to another size.
- The firmware leaves the ARM cores at 600 MHz (max 1.5 GHz): compiling and image work (e.g. scaling a font atlas) take seconds.

## What your boot.mcy must do

Nothing brings the network up or sets the clock automatically:

```mcy
use core.net.ipOverEth;;
use core.net.ntp;;

fun network()=
	let listFind(netList(), lambda(n)= n.nameI=="eth0") -> net in
	if net<>nil then (
		netDhcp(net);                          // blocks until a lease (or failure); sets DNS too
		ntpRequest(lambda(t)= start("my.app"));  // timeSet happens inside; t is nil on failure
		onTimeout(8000, lambda()= start("my.app"))  // don't wait forever (guard against starting twice)
	);;

fun main()= netUp("eth0"); onTimeout(500, #network); nil;;   // netUp activates asynchronously
```

- `time()` on the Pi is seconds since power-on (`baremetal/raspberry-pi/raspberry-pi-hw.c`); without NTP, clocks and countdowns show 1970.
- The NTP client targets a fixed IP (`NTP_SERVER` in `rom/core/core.net.ntp.mcy`, time.windows.com) — blocked UDP 123 means no time.
- Config without a command line: read options from a file on the card (e.g. `mta.conf`).
- No Wi-Fi driver, and no USB network adapters: wired Ethernet only. Without a cable, `netList()` has no `eth0`.
- `netDhcp` blocks (it `await`s); to keep timers/animations running meanwhile, call `netUpdateAddr(net, "0.0.0.0", nil, nil, nil)` then `dhcpClientStart(net, lambda(ok)= …)` (non-blocking; the callback gets `false` after ~10 retries).
- A tested, self-diagnosing boot file (status page first, LED heartbeat, non-blocking DHCP, NTP, watchdog that always starts the app): https://github.com/sahuguet/minimacy-demos/blob/main/raspberry-pi/sd-card/boot.mcy

## Screen resolution

- `uiStart(…, w, h, …)` picks the smallest entry of `graphicModes()` that fits and centres the buffer. On Pi 4 the list is hard-coded in `baremetal/raspberry-pi/raspberry-pi-system.c` (`GraphicModes`): 640×480, 800×600, 1024×768, 1280×720, 1920×1080. An app size not in the list gets black borders, and the firmware scales that framebuffer to the HDMI mode — e.g. an 800×480 panel would receive a squeezed 800×600 picture.
- Fix without recompiling (tested on a Pi 4): the table is plain data in the image. Find the 15 little-endian int32 `640,480,32,800,600,32,1024,768,32,1280,720,32,1920,1080,32` in `minimacyRpi4.img` and overwrite `800,600` with `800,480` (2 bytes change). Script: https://github.com/sahuguet/minimacy-demos/blob/main/raspberry-pi/image-build/patch-official-image.py
- Or add the mode in C (`800,480,32,` and bump `GRAPHIC_MODES_NB`) and rebuild (see below); plus, either way, force the HDMI timing in `config.txt` (bare metal = legacy firmware video, so these are honoured):
  ```
  [all]
  hdmi_force_hotplug=1
  hdmi_group=2
  hdmi_mode=87
  hdmi_cvt=800 480 60 6 0 0 0
  hdmi_drive=1        # DVI timing, typical for 7" panels; remove if the panel stays black
  disable_overscan=1
  ```
- On Raspberry Pi OS (KMS), a panel that doesn't report its mode: append `video=HDMI-A-1:800x480M@60D` to `/boot/firmware/cmdline.txt`; run the app with `UI_FULLSCREEN` when the screen equals the app size.

## Rebuilding minimacyRpi4.img (macOS)

```sh
brew install aarch64-elf-gcc                 # also installs aarch64-elf-binutils
cd macos/cmdline && make nox                 # host VM, used to build the romdisk
cd ../../baremetal/raspberry-pi
make romdisk                                 # rom/ -> raspberry-pi-native-romdisk.h (untracked)
make rpi4                                    # -> bin/minimacyRpi4.img (objects in obj_pi/, untracked)
make copy4                                   # optional: copy to a mounted FAT32 card
```

The makefile also finds `aarch64-none-elf-gcc` / `aarch64-linux-gnu-gcc`. An unmodified 2.1.6 build with gcc 16.2 had exactly the official image's size (bytes differ because of the compiler version); a warning in `hwDtbInit` is pre-existing. Whether such a build boots is **unverified** (its only test happened with the panel on the wrong HDMI port). Prefer patching the official image when only data changes.

## SD card

FAT32 with an MBR partition table (macOS Disk Utility: "MS-DOS (FAT)", "Master Boot Record"). Copy the *contents* of the folder to the card root. Black screen usually means files inside a subfolder or the wrong partition scheme.

From macOS, copy with `cp -RX` and run `dot_clean -m <volume>` afterwards: macOS otherwise writes `._name` sidecar files, and the Pi imports every `*.mcy` on the card (depth ≤ 2), including `._boot.mcy`. The card's FAT partition can be any label (`bootfs`, `NO NAME`…); a leftover Linux partition is ignored (`Storage: partition not supported`). Verify after copying (`cmp` each file) and `diskutil eject` before removing the card.
