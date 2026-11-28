# The 800×480 Minimacy image

The stock Minimacy 2.1.6 Pi 4 image offers only five screen sizes (640×480, 800×600, 1024×768, 1280×720, 1920×1080; `GraphicModes` in `baremetal/raspberry-pi/raspberry-pi-system.c`). On an 800×480 panel it would pick 800×600 and the picture would be squeezed.

## What's on the card: the official image, patched (tested on a Pi 4)

`sd-card/minimacyRpi4.img` is the **official** 2.1.6 image with one table entry changed from 800×600 to 800×480: two bytes, and no recompiling. It has booted on a Raspberry Pi 4 (4 GB, rev c03115) driving an 800×480 HDMI panel.

```sh
gh release download 2.1.6 -R ambermind/minimacy -p 'minimacy-bin-2.1.6.tgz'
tar xzf minimacy-bin-2.1.6.tgz
python3 patch-official-image.py minimacy-bin-2.1.6/bin/minimacyRpi4.img minimacyRpi4.img
# sha256 a235453567f1544f6e35d857524705dd39a9221b186d773bbb8d5a1c88672891
```

## Alternative: recompile with the mode added (not verified)

`800x480-mode.patch` adds the mode in the C source instead (a 6th entry). Built on macOS with Homebrew's `aarch64-elf-gcc` 16.2:

```sh
brew install aarch64-elf-gcc
git clone https://github.com/ambermind/minimacy && cd minimacy   # version 2.1.6
git apply /path/to/800x480-mode.patch
cd macos/cmdline && make nox && cd ../..         # host VM, needed to build the romdisk
cd baremetal/raspberry-pi && make romdisk && make rpi4   # -> bin/minimacyRpi4.img
```

That build was tried first and showed only the firmware's rainbow screen. However, the panel was on the wrong HDMI port at the time (HDMI 1 instead of HDMI 0), which alone explains the rainbow, so whether that build works is **unknown**. The patched official image is used because it keeps the author's own compiled code.
