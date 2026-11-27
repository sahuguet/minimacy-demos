# Rebuilding minimacyRpi4.img with the 800×480 mode

The stock Minimacy 2.1.6 Pi 4 image offers only five screen sizes (640×480, 800×600, 1024×768, 1280×720, 1920×1080). On an 800×480 panel it would pick 800×600 and the picture would be squeezed. `800x480-mode.patch` adds 800×480 to that list. It's a one-line change in `baremetal/raspberry-pi/raspberry-pi-system.c`.

The image in `sd-card/` was built this way on macOS (Apple Silicon):

```sh
brew install aarch64-elf-gcc                     # 16.2.0, brings aarch64-elf-binutils
git clone https://github.com/ambermind/minimacy && cd minimacy   # version 2.1.6
git apply /path/to/800x480-mode.patch
cd macos/cmdline && make nox && cd ../..         # host VM, needed to build the romdisk
cd baremetal/raspberry-pi
make romdisk                                     # packs rom/ into raspberry-pi-native-romdisk.h
make rpi4                                        # -> bin/minimacyRpi4.img
```

As a check, the same toolchain without the patch builds an image of exactly the official release's size (1,237,212 bytes). With the patch it's 12 bytes larger: one more mode of three 32-bit integers.
