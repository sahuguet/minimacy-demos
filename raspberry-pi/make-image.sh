#!/bin/sh
# Build a disk image (.img) of the bare-metal SD card, to flash with Raspberry Pi Imager
# ("Use custom"), balenaEtcher or dd. macOS only (hdiutil).
#
#   sh make-image.sh [--app movie|mta|airport|strip] [OUTPUT.img]
#   default: --app movie, raspberry-pi/build/minimacy-pi4.img
#
# The image is 128 MB: an MBR partition table with one FAT32 partition holding the files of
# make-sd-card.sh. The rest of the SD card stays unused.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
APP=movie
if [ "${1:-}" = "--app" ]; then APP="${2:-}"; shift 2; fi
OUT="${1:-$HERE/build/minimacy-pi4.img}"
WORK=$(mktemp -d)
DISK=""
cleanup() { [ -n "$DISK" ] && hdiutil detach "$DISK" >/dev/null 2>&1 || true; rm -rf "$WORK"; }
trap cleanup EXIT

sh "$HERE/make-sd-card.sh" --app "$APP" "$WORK/files" >/dev/null
[ -f "$WORK/files/minimacyRpi4.img" ] || { echo "SD card files missing"; exit 1; }

hdiutil create -size 128m -fs "MS-DOS FAT32" -volname MINIMACY -layout MBRSPUD -type UDIF "$WORK/card.dmg" >/dev/null
ATTACH=$(hdiutil attach "$WORK/card.dmg")
DISK=$(echo "$ATTACH" | awk 'NR==1{print $1}')
VOL=$(echo "$ATTACH" | awk -F'\t' '/MINIMACY/{print $NF}' | sed 's/^ *//')
# never copy anywhere but the freshly attached FAT volume
if [ -z "$VOL" ] || [ ! -d "$VOL" ] || ! mount | grep -q "on $VOL (msdos"; then echo "could not mount the new image"; exit 1; fi

cp -RX "$WORK/files/." "$VOL/"		# -X: no extended attributes, so no ._ files
dot_clean -m "$VOL" 2>/dev/null || true
( cd "$WORK/files" && find . -type f | while read -r f; do cmp -s "$f" "$VOL/$f" || { echo "copy check failed: $f"; exit 1; }; done )
sync
hdiutil detach "$DISK" >/dev/null; DISK=""

mkdir -p "$(dirname "$OUT")"
rm -f "$WORK/card.cdr"
hdiutil convert "$WORK/card.dmg" -format UDTO -o "$WORK/card" >/dev/null	# raw image
mv "$WORK/card.cdr" "$OUT"
echo "disk image: $OUT (starts $(cat "$WORK/files/app.conf"))"
