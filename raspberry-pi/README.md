# MTA board on a Raspberry Pi with an 800×480 HDMI panel

The board is laid out for **800×480**, three departures, and set up for a 7-inch **HDMI** panel at that resolution.

There are two ways to run it. Both need a network connection for live data. Without one, the board runs in **demo mode**: example departures under an orange DEMO tag, with a notice that the times aren't real. It turns LIVE by itself once the network works.

| | **A. Bare metal (SD card)** | **B. Raspberry Pi OS** |
|---|---|---|
| Hardware | Raspberry Pi 4 only | Pi 4 or Pi 5 (64-bit Raspberry Pi OS with desktop) |
| What runs | Minimacy alone, no Linux: a 1.2 MB image | Linux desktop + Minimacy X11 app |
| Setup | Copy files to a FAT32 card | Run `install.sh` on the Pi (builds Minimacy, about a minute) |
| Network | **Ethernet cable only** (no Wi-Fi driver) | Ethernet or Wi-Fi |
| Boot time | Seconds | Full Linux boot |
| Screen | Native 800×480, full screen | Full-screen window |

**Not tested on hardware.** Both setups were assembled and the code compiled on a Mac, but neither has run on a Pi. See *What to watch for* below.

## Settings

Edit `mta.conf`: in `../mta-board/` before assembling the card (or on the card afterwards), or in `~/mta-board/minimacy/mta_display/` for Raspberry Pi OS:

```
A15            # stop id from all_stops.json (R16 = Times Sq-42 St)
--theme dark   # dark | light | auto
```

## A. Bare metal on a Raspberry Pi 4

1. Format a microSD card as **FAT32** with a Master Boot Record. On a Mac: Disk Utility → select the card device → Erase → Format "MS-DOS (FAT)", Scheme "Master Boot Record". This erases the card.
2. Put the files on it. Either download `mta-board-sd-card-pi4-800x480.zip` from the [latest release](https://github.com/sahuguet/minimacy-demos/releases/latest), unzip it, and copy the **contents** of `mta-board-sd-card/` to the card. Or build the files yourself: `make-sd-card.sh` combines the platform files in `sd-card/` with the board from `../mta-board/`:
   ```sh
   sh raspberry-pi/make-sd-card.sh "/Volumes/NO NAME"     # your card's volume name
   ```
   Or run it without an argument and copy the contents of `raspberry-pi/build/sd-card/` to the card root. The root must contain `config.txt`, `minimacyRpi4.img`, `start4.elf`, `boot.mcy`, `mta.board.mcy`, `fonts/` and so on, not a folder containing them.
3. Eject the card, put it in the Pi, connect the **HDMI panel** and an **Ethernet cable** (optionally a USB keyboard: N/S, Space, T, A, R), and power on.

**What happens at start-up**

- **Screen:** `config.txt` tells the Pi firmware to drive HDMI at 800×480, 60 Hz (`hdmi_group=2`, `hdmi_mode=87`, `hdmi_cvt=800 480 60 6 0 0 0`, DVI timing, no overscan). `minimacyRpi4.img` is rebuilt with an 800×480 screen mode (see `image-build/`), so the board fills the panel pixel for pixel. The stock image would have used 800×600 and squeezed the picture.
- **Then `boot.mcy`:**
  1. brings up Ethernet with DHCP;
  2. sets the clock by NTP, because the Pi has no clock that survives power-off;
  3. starts the board.

  If DHCP or NTP fails, the board still starts, in demo mode.

The firmware files (`start4.elf`, `fixup4.dat`, the `.dtb`, Broadcom's licence in `LICENCE.broadcom`) come unmodified from the Minimacy 2.1.6 release.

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

- **Bare-metal networking is the least certain part.** Minimacy has DHCP, DNS, TCP and TLS written in Minimacy itself, but no system file brings them up automatically. `boot.mcy` calls `netUp`/`netDhcp` itself, and I couldn't run that here. The console messages on screen during boot say which step failed:
  - if the header clock reads around midnight on Jan 1 1970, NTP didn't answer;
  - if the tag says DEMO, the HTTPS fetch failed.
- **NTP server:** Minimacy's NTP client uses a fixed IP address (time.windows.com, `20.101.57.9`). Networks that block outgoing NTP (UDP port 123) will leave the clock wrong.
- **The rebuilt image** is compiled from the 2.1.6 sources with a different compiler than the official build, plus the one-line mode change. If it misbehaves where the stock image works, try the stock image from the 2.1.6 release; the picture will be squeezed, but it isolates the cause.
- **HDMI panel quirks:** if the panel stays black, remove the `hdmi_drive=1` line from `config.txt` (some panels want HDMI rather than DVI timing). If the picture is shifted or cut, check the panel's documentation for its exact `hdmi_cvt` line.
- **Autostart on Raspberry Pi OS:** recent versions use the labwc (Wayland) desktop. The board runs through XWayland, and `~/.config/autostart` entries are normally honoured there, but check after the first reboot.
- **Pi 5:** route A won't work (the image targets the Pi 4's hardware). Route B should, since it's a plain Linux build.
