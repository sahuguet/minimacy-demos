#!/bin/sh
# Assemble the files for a bare-metal Raspberry Pi 4 SD card:
# the Pi firmware, the Minimacy image, boot.mcy and config.txt (from sd-card/)
# plus both demo apps (../mta-board and ../airport-board). app.conf says which one starts.
#
#   sh make-sd-card.sh                                  # -> raspberry-pi/build/sd-card/, MTA board
#   sh make-sd-card.sh --app airport                    # same, airport board
#   sh make-sd-card.sh --app airport "/Volumes/NO NAME" # straight onto a mounted FAT32 card
#
# To switch apps later, edit app.conf on the card: mta.board or airport.board.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
APP=mta.board
if [ "${1:-}" = "--app" ]; then
	case "${2:-}" in
		mta|mta.board) APP=mta.board ;;
		airport|airport.board) APP=airport.board ;;
		*) echo "unknown app '${2:-}' (use mta or airport)"; exit 1 ;;
	esac
	shift 2
fi
DEST="${1:-$HERE/build/sd-card}"

# both apps carry a copy of the shared widget library: they must be identical
if ! cmp -s "$HERE/../mta-board/transit.ui.mcy" "$HERE/../airport-board/transit.ui.mcy"; then
	echo "mta-board/transit.ui.mcy and airport-board/transit.ui.mcy differ: copy the newer one over the other"
	exit 1
fi

mkdir -p "$DEST"
cp -R "$HERE/sd-card/." "$DEST/"
for f in mta.board.mcy transit.ui.mcy mta.conf fonts sample; do
	cp -R "$HERE/../mta-board/$f" "$DEST/"
done
for f in airport.board.mcy airport.conf fonts sample; do
	cp -R "$HERE/../airport-board/$f" "$DEST/"
done
printf '%s\n' "$APP" > "$DEST/app.conf"
echo "SD card files are in: $DEST (starts $APP)"
ls "$DEST"
