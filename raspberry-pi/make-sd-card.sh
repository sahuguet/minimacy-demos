#!/bin/sh
# Assemble the files for a bare-metal Raspberry Pi 4 SD card:
# the Pi firmware, the Minimacy image, boot.mcy and config.txt (from sd-card/)
# plus the board itself (from ../mta-board/).
#
#   sh make-sd-card.sh                       # -> raspberry-pi/build/sd-card/
#   sh make-sd-card.sh "/Volumes/NO NAME"    # straight onto a mounted FAT32 card
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
BOARD="$HERE/../mta-board"
DEST="${1:-$HERE/build/sd-card}"

mkdir -p "$DEST"
cp -R "$HERE/sd-card/." "$DEST/"
for f in mta.board.mcy transit.ui.mcy mta.conf fonts sample; do
	cp -R "$BOARD/$f" "$DEST/"
done
echo "SD card files are in: $DEST"
ls "$DEST"
