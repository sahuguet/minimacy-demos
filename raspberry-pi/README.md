# The boards on a Raspberry Pi with an 800×480 HDMI panel

The demos are laid out for **800×480** and set up for a 7-inch **HDMI** panel at that resolution:
- the **MTA board** (`../mta-board`);
- the **airport board** (`../airport-board`);
- the **subway strip map** (`../strip-board`);
- the **movie player** (`../movie-player`).

One SD card carries all four. The first word of `app.conf` on the card chooses which starts: `mta.board` (default), `airport.board`, `strip.board` or `movie.player`.

## Quickest: flash a disk image

`make-image.sh` (macOS) builds a 128 MB disk image: MBR, one FAT32 partition, the files of `make-sd-card.sh`. Flash it with **Raspberry Pi Imager**:
1. Choose Device: Raspberry Pi 4.
2. Operating System → **Use custom** → the `.img` or `.img.zip`.
3. Choose the card, and write.

balenaEtcher or `dd` work too. The rest of the card stays unused.

```sh
sh raspberry-pi/make-image.sh --app movie        # -> raspberry-pi/build/minimacy-pi4.img (movie player)
sh raspberry-pi/make-image.sh --app airport my.img
```

For the movie player, first make the Pi-sized movie (400×225, 8 fps, no sound: bare metal has no audio driver):

```sh
python3 movie-player/make-movie.py <video> movie-player/media/bbb-pi.mmov --fps 8 --width 400 --height 225 --no-audio
```

There are two ways to run it. Both need a network connection for live data. Without one, the board runs in **demo mode**: example departures under an orange DEMO tag, with a notice that the times aren't real. It turns LIVE by itself once the network works.

| | **A. Bare metal (SD card)** | **B. Raspberry Pi OS** |
|---|---|---|
| Hardware | Raspberry Pi 4 only | Pi 4 or Pi 5 (64-bit Raspberry Pi OS with desktop) |
| What runs | Minimacy alone, no Linux: a 1.2 MB image | Linux desktop + Minimacy X11 app |
| Setup | Copy files to a FAT32 card | Run `install.sh` on the Pi (builds Minimacy, about a minute) |
| Network | **Ethernet cable only** (no Wi-Fi driver) | Ethernet or Wi-Fi |
| Boot time | Seconds | Full Linux boot |
| Screen | Native 800×480, full screen | Full-screen window |

**Status:** route A has run on a Raspberry Pi 4 (4 GB) with an 800×480 HDMI panel. It boots, draws at 800×480, and runs the board in DEMO mode; it was tested without Ethernet, so **live data on bare metal hasn't been seen yet**. Route B hasn't been run on a Pi.

## Settings

Edit `mta.conf`: in `../mta-board/` before assembling the card (or on the card afterwards), or in `~/mta-board/minimacy/mta_display/` for Raspberry Pi OS:

```
A15            # stop id from all_stops.json (R16 = Times Sq-42 St)
--theme dark   # dark | light | auto
```

For the airport board, `airport.conf` (in `../airport-board/`, or on the card):

```
LGA            # IATA code on avionio.com
--tz newyork   # the airport's time zone: newyork, or fixed hours such as -8
```

## A. Bare metal on a Raspberry Pi 4

1. Format a microSD card as **FAT32** with a Master Boot Record. On a Mac: Disk Utility → select the card device → Erase → Format "MS-DOS (FAT)", Scheme "Master Boot Record". This erases the card.
2. Put the files on it. Either download `mta-board-sd-card-pi4-800x480.zip` from the [latest release](https://github.com/sahuguet/minimacy-demos/releases/latest), unzip it, and copy the **contents** of `mta-board-sd-card/` to the card. Or build the files yourself: `make-sd-card.sh` combines the platform files in `sd-card/` with the board from `../mta-board/`:
   ```sh
   sh raspberry-pi/make-sd-card.sh "/Volumes/NO NAME"                 # MTA board; your card's volume name
   sh raspberry-pi/make-sd-card.sh --app airport "/Volumes/NO NAME"   # airport board
   sh raspberry-pi/make-sd-card.sh --app strip "/Volumes/NO NAME"     # subway strip map
   ```
   Or run it without an argument and copy the contents of `raspberry-pi/build/sd-card/` to the card root. The root must contain `config.txt`, `minimacyRpi4.img`, `start4.elf`, `boot.mcy`, `mta.board.mcy`, `fonts/` and so on, not a folder containing them.
3. Eject the card and put it in the Pi. Connect the panel to **HDMI 0**, the micro-HDMI port **next to the USB-C power port**. On HDMI 1 you'll only ever see the firmware's rainbow screen. Connect an **Ethernet cable** for live data (optionally a USB keyboard: N/S, Space, T, A, R), and power on.

**What happens at start-up** (about 30 s in all)

1. **Rainbow screen** (a few seconds): the Pi firmware is loading. It drives HDMI at 800×480, 60 Hz, as set in `config.txt` (`hdmi_group=2`, `hdmi_mode=87`, `hdmi_cvt=800 480 60 6 0 0 0`, DVI timing, no overscan).
2. **Dark-blue page "Minimacy is running"** (after about 20 s): `boot.mcy` opens the screen first and lists each start-up step with its result: screen mode, Ethernet, network address (DHCP), clock (NTP). The green LED blinks about once a second while Minimacy runs.
3. **The board** (about 10 s later; loading and scaling the fonts takes a few seconds). Green LIVE with a network, orange DEMO without.

If Ethernet, DHCP or NTP fails, the board still starts, in demo mode; a watchdog starts it 45 s after power-on at the latest. Without NTP the header clock is wrong, because the Pi's clock starts at 1970 on every power-on.

`minimacyRpi4.img` is the official Minimacy 2.1.6 image with an 800×480 screen mode patched in (see `image-build/`), so the board fills the panel pixel for pixel.

The firmware files (`start4.elf`, `fixup4.dat`, the `.dtb`, Broadcom's licence in `LICENCE.broadcom`) come unmodified from the Minimacy 2.1.6 release.

### Serial console (for diagnosing)

On bare metal, Minimacy's text output (start-up log, compiler errors, `echoLn`) goes **only** to the serial port, never to the screen. A USB-to-TTL serial cable (3.3 V logic) shows it:

| Cable wire | Pi header pin |
|---|---|
| GND (black) | 6 |
| RX (white): receives what the Pi sends | 8 (GPIO 14, TXD) |
| TX (green): sends to the Pi | 10 (GPIO 15, RXD) |
| 5 V (red) | **not connected** (the Pi has its own power supply) |

Pin 1 is at the SD-card end of the header, on the row toward the middle of the board; pins 6, 8 and 10 are on the outer row. Diagram: [official GPIO pinout](https://www.raspberrypi.com/documentation/computers/images/GPIO-Pinout-Diagram-2.png); more on serial debugging in [`skills/minimacy/references/serial-debugging.md`](../skills/minimacy/references/serial-debugging.md). Settings: **115200 baud, 8N1**. On a Mac, the cable appears as `/dev/cu.usbserial-…`; `python3 raspberry-pi/serial-log.py /dev/cu.usbserial-0001 pi.log` records it with timestamps (or use `screen /dev/cu.usbserial-0001 115200`).

## B. Raspberry Pi OS

Clone this repository on the Pi, then:

```sh
sh raspberry-pi/raspberry-pi-os/install.sh       # add --no-autostart to skip the autostart entry
```

The script:
1. installs `build-essential`, the X11 and ALSA headers, and `curl`;
2. downloads the Minimacy 2.1.6 release and builds the X11 VM for ARM (the release's Linux binaries are x86-64);
3. installs everything in `~/mta-board`;
4. adds `~/.config/autostart/mta-board.desktop` and turns off screen blanking.

`~/mta-board/run.sh` starts the board **full screen** and restarts it if it exits. Extra arguments go to the board, e.g. `run.sh R16 --theme auto`.

**Screen:** most 7-inch HDMI panels report 800×480 to Linux, which uses it automatically. If the desktop comes up at another size, add this to the end of the single line in `/boot/firmware/cmdline.txt` (with a space before it), then reboot:
```
video=HDMI-A-1:800x480M@60D
```

## What to watch for

- **Only a rainbow screen:** the panel is on HDMI 1; move it to HDMI 0. (If the green LED isn't blinking either, Minimacy isn't starting: check the serial console.)
- **Bare-metal networking hasn't run with a cable yet.** Minimacy has DHCP, DNS, TCP and TLS written in Minimacy itself, but no system file brings them up automatically; `boot.mcy` does it. The blue start-up page shows which step failed, and the serial console gives the details. Without Ethernet, the log says `Eth: not connected` and the start-up page "Ethernet: no interface found".
- **NTP server:** Minimacy's NTP client uses a fixed IP address (time.windows.com, `20.101.57.9`). Networks that block outgoing NTP (UDP port 123) will leave the clock wrong.
- **Slow start:** the firmware leaves the ARM cores at 600 MHz (of 1.5 GHz), so compiling and the font scaling take a few seconds each.
- **HDMI panel quirks:** if the panel stays black, remove the `hdmi_drive=1` line from `config.txt` (some panels want HDMI rather than DVI timing). If the picture is shifted or cut, check the panel's documentation for its exact `hdmi_cvt` line.
- **Autostart on Raspberry Pi OS:** recent versions use the labwc (Wayland) desktop. The board runs through XWayland, and `~/.config/autostart` entries are normally honoured there, but check after the first reboot.
- **Pi 5:** route A won't work (the image targets the Pi 4's hardware). Route B should, since it's a plain Linux build.
