#!/bin/sh
# Assemble the files for a bare-metal Raspberry Pi 4 SD card:
# the Pi firmware, the Minimacy image, boot.mcy and config.txt (from sd-card/)
# plus the demo apps (../mta-board, ../airport-board, ../strip-board, ../movie-player).
# app.conf says which one starts.
#
#   sh make-sd-card.sh                                  # -> raspberry-pi/build/sd-card/, MTA board
#   sh make-sd-card.sh --app airport                    # same, airport board
#   sh make-sd-card.sh --app strip                      # same, subway strip map
#   sh make-sd-card.sh --app movie                      # same, movie player (needs movie-player/media/bbb-pi.mmov)
#   sh make-sd-card.sh --app airport "/Volumes/NO NAME" # straight onto a mounted FAT32 card
#
# To switch apps later, edit app.conf on the card: mta.board, airport.board, strip.board or movie.player.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
APP=mta.board
if [ "${1:-}" = "--app" ]; then
	case "${2:-}" in
		mta|mta.board) APP=mta.board ;;
		airport|airport.board) APP=airport.board ;;
		strip|strip.board) APP=strip.board ;;
		movie|movie.player) APP=movie.player ;;
		*) echo "unknown app '${2:-}' (use mta, airport, strip or movie)"; exit 1 ;;
	esac
	shift 2
fi
DEST="${1:-$HERE/build/sd-card}"

# every app carries a copy of the shared widget library: they must be identical
for b in airport-board strip-board movie-player; do
	if ! cmp -s "$HERE/../mta-board/transit.ui.mcy" "$HERE/../$b/transit.ui.mcy"; then
		echo "mta-board/transit.ui.mcy and $b/transit.ui.mcy differ: copy the newer one over the others"
		exit 1
	fi
done

mkdir -p "$DEST"
cp -R "$HERE/sd-card/." "$DEST/"
for f in mta.board.mcy transit.ui.mcy mta.conf fonts sample; do
	cp -R "$HERE/../mta-board/$f" "$DEST/"
done
for f in airport.board.mcy airport.conf fonts sample; do
	cp -R "$HERE/../airport-board/$f" "$DEST/"
done
for f in strip.board.mcy strip.conf fonts sample; do
	cp -R "$HERE/../strip-board/$f" "$DEST/"
done
for f in movie.player.mcy fonts; do
	cp -R "$HERE/../movie-player/$f" "$DEST/"
done
# the movie: the Pi-sized version (400x225, 8 fps, no sound: bare metal has no audio driver), made with
#   python3 movie-player/make-movie.py <video> movie-player/media/bbb-pi.mmov --fps 8 --width 400 --height 225 --no-audio
if [ -f "$HERE/../movie-player/media/bbb-pi.mmov" ]; then
	mkdir -p "$DEST/media"
	cp "$HERE/../movie-player/media/bbb-pi.mmov" "$DEST/media/bbb.mmov"
elif [ "$APP" = movie.player ]; then
	echo "warning: movie-player/media/bbb-pi.mmov is missing: the movie player will have nothing to play"
fi
printf '%s\n' "$APP" > "$DEST/app.conf"
echo "SD card files are in: $DEST (starts $APP)"
ls "$DEST"
