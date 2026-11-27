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
- No Wi-Fi driver.

## Screen resolution

- `uiStart(…, w, h, …)` picks the smallest entry of `graphicModes()` that fits and centres the buffer. On Pi 4 the list is hard-coded in `baremetal/raspberry-pi/raspberry-pi-system.c` (`GraphicModes`): 640×480, 800×600, 1024×768, 1280×720, 1920×1080. An app size not in the list gets black borders, and the firmware scales that framebuffer to the HDMI mode — e.g. an 800×480 panel would receive a squeezed 800×600 picture.
- Fix: add the mode (`800,480,32,` and bump `GRAPHIC_MODES_NB`) and rebuild; plus force the HDMI timing in `config.txt` (bare metal = legacy firmware video, so these are honoured):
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

The makefile also finds `aarch64-none-elf-gcc` / `aarch64-linux-gnu-gcc`. Sanity check: an unmodified 2.1.6 build with gcc 16.2 had exactly the official image's size (bytes differ because of the compiler version). A warning in `hwDtbInit` is pre-existing.

## SD card

FAT32 with an MBR partition table (macOS Disk Utility: "MS-DOS (FAT)", "Master Boot Record"). Copy the *contents* of the folder to the card root. Black screen usually means files inside a subfolder or the wrong partition scheme.
