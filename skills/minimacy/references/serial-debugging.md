# Debugging a bare-metal Raspberry Pi through a USB serial cable

On bare-metal Minimacy, **all text output goes only to the UART**: the start-up log, compiler errors, runtime errors, every `echoLn`. Nothing reaches HDMI unless a program draws (the screen keeps the firmware's rainbow until then). When a Pi "shows nothing", the serial log is the fastest way to know whether Minimacy started, what it compiled, and where it stopped. Reach for it early rather than guessing from the screen.

## Hardware

A **USB-to-TTL serial cable with 3.3 V logic** (common ones: CP2102, FTDI, PL2303 or CH340 chips; four wires red/black/white/green, or labelled VCC/GND/TX/RX). Pi GPIO pins are 3.3 V only: a 5 V-logic adapter can damage the Pi.

![Raspberry Pi 4 GPIO header pinout](../assets/GPIO-Pinout-Diagram-2.png)

Pinout image (local copy: `assets/GPIO-Pinout-Diagram-2.png`): Raspberry Pi Ltd, https://www.raspberrypi.com/documentation/computers/images/GPIO-Pinout-Diagram-2.png, from the Raspberry Pi documentation, licensed CC BY-SA 4.0. Interactive alternative: https://pinout.xyz/pinout/uart.

**Orientation:** on the 40-pin header, pin 1 is at the end **away from the USB/Ethernet ports** (the SD-card end), on the row toward the middle of the board. Even pins (2, 4, 6, 8, 10…) run along the board's outer edge.

| Cable wire | Pi header pin | Notes |
|---|---|---|
| GND (black) | **6** (Ground) | |
| RX (white): cable receives | **8**: GPIO 14, TXD (Pi transmits) | crossed: cable RX ↔ Pi TX |
| TX (green): cable transmits | **10**: GPIO 15, RXD (Pi receives) | only needed to type into a console |
| 5 V (red) | **leave unconnected** | the Pi uses its own power supply; feeding 5 V as well can backfeed |

Colours are the usual convention (Adafruit/PL2303-style cables): if the wires are labelled, trust the labels. Wire with the Pi powered off. Pins 2 and 4 (5 V) sit right next to pin 6, so double-check before powering on.

Minimacy sets up the PL011 UART0 itself (`baremetal/raspberry-pi/raspberry-pi-uart.c`): **115200 baud, 8 data bits, no parity, 1 stop bit**, with no `config.txt` setting needed.

## On the Mac

- Plug the cable in and find it: `ls /dev/cu.usbserial*` (CP210x / FTDI: `/dev/cu.usbserial-XXXX` or `/dev/cu.SLAB_USBtoUART`; CH340: `/dev/cu.wchusbserial*`). If nothing appears, check `system_profiler SPUSBDataType` for the chip; recent macOS includes drivers for most of them.
- **Recording (best for Claude):** start `scripts/serial-log.py` in the background *before* powering the Pi on, so the first lines aren't missed. It configures the port with `termios` (raw, 115200 8N1) and writes timestamped lines:
  ```sh
  python3 -I scripts/serial-log.py /dev/cu.usbserial-0001 pi-serial.log 900   # 15 min
  ```
  Run it as a background task and read the log file after each power cycle; one logger covers several reboots. (`stty -f … ; cat …` is unreliable on macOS because settings can reset when the device is reopened.)
- **Interactive:** `screen /dev/cu.usbserial-0001 115200` (quit with Ctrl-A then K). It needs a real terminal, so ask the user to run it, or record instead.

## What a healthy boot looks like

Real excerpt (Pi 4, 4 GB, Minimacy 2.1.6, card with a custom `boot.mcy`; times from the logger):

```
> RAM        : 4 GB
> Board rev  : c03115
> Clock rate : 600000000 Hz (max 1500000000 Hz) -> 600000000 Hz
> Minimacy - Sylvain Huet - 2020-26 - 2.1.6/RPi4
> Memory length : 3938451456 bytes (0xeac00000)
<BOOTDISK><SKIP>
> current time: Thu, 01 Jan 1970 00:00:01 UTC
> compiling 'baremetal.rpi4.boot'   … driver.rpi4.usb …, driver.rpi4.eth, driver.rpi4.sd …
> USB: product 'USB2.0 Hub'
> Eth: init
> Eth: not connected                      ← no Ethernet cable
> SD: EMMC version 1, 62.333.952 sectors (512 bytes per sector)
> Storage: found fat32 partition (536.868.864 Bytes, cluster size: 512): bootfs
> Storage: partition not supported         ← a leftover Linux partition, harmless
> Building romdisk, depth 2
> - mta.board.mcy: 18298 bytes             ← every .mcy found on the card
> compiling 'boot'                         ← your boot.mcy replaced the default console
> graphic mode 1 800x480                   ← uiStart succeeded; a picture exists (on HDMI 0)
> compiling 'mta.board' … compiled in 148 ms
```

## Reading a failure

| Symptom in the log | Meaning / next step |
|---|---|
| Nothing at all | Wiring (RX/TX swapped? GND?), wrong device or speed, or the firmware didn't start the image: check `config.txt` (`kernel=minimacyRpi4.img`, `arm_64bit=1`) and that the firmware files are at the card root |
| Banner, but no `Building romdisk` / your files missing | SD partition not FAT32/MBR, or files in a subfolder |
| A `._name.mcy` listed in the romdisk | macOS sidecar files on the card: `dot_clean -m <volume>` |
| `compiling 'boot'` followed by a compiler error | Your code; the error text and line are in the log |
| `graphic mode … WxH` printed, but the screen shows the rainbow | The picture goes to **HDMI 0**: move the panel there |
| No `graphic mode` line after `uiStart` | Mode refused: check `graphicW()` and fall back to another size |
| `Eth: not connected` | No cable / link; `netList()` has no `eth0` |
| `current time: … 1970` | Normal at power-on (no real-time clock); it only changes after an NTP `timeSet` |
| `Clock rate … -> 600000000 Hz` | The cores run at 600 MHz: expect seconds for compiling and image processing |

Put `echoLn` markers in your own boot code (e.g. `> boot: DHCP ok 192.168.1.23`) so the log shows how far your logic got, not only the system's lines.

## Going further: loading code over the cable (read from the source, not yet tried)

`<BOOTDISK><SKIP>` in the log comes from `bootDiskLoader()` in `src/hw_fs_romdisk.c`. At power-on the image sends `<BOOTDISK>` and waits **1 second** for a reply; with no reply it prints `<SKIP>` and boots from the SD card as usual.

The host side is `programs/romdisk/romdisk.server.mcy`, started by `make uart` in `baremetal/raspberry-pi` (on macOS: `bin/minimacyMac programs/romdisk/romdisk.server.mcy`). When it sees `<BOOTDISK>`, it:
1. sends the host's current time, which becomes the Pi's clock (`TimeDelta`), so no NTP is needed;
2. sends a "boot disk": the files listed in `programs/romdisk/romdisk.server.txt` (paths relative to `programs/`, one per line; a leading tab comments one out), which the Pi uses like files on a card.

It also forwards whatever you type to the Pi, so it doubles as an interactive console (to the default Minimacy console when the boot disk's `boot.mcy` calls `consoleStart`).

This gives an edit → power-cycle → run loop without rewriting the SD card, and a correct clock without a network. Points to check before relying on it:
- the server must be running **before** the Pi powers on (1-second window);
- the server opens the port itself, so close any logger or `screen` session on the same device first;
- on Linux/BSD the server needs `sudo` to open the serial port.
