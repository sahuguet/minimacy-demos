#!/bin/sh
# Start the MTA board and restart it if it stops (e.g. after Q is pressed or a crash).
# Runs full screen (the board is 800x480, like the panel). Extra arguments are passed to the board,
# e.g.:  run.sh R16 --theme auto
DIR=$(cd "$(dirname "$0")" && pwd)/minimacy
cd "$DIR" || exit 1
export DISPLAY="${DISPLAY:-:0}"
while true; do
	./bin/minimacyX11 -s mta_display/mta.board.mcy --fullscreen "$@"
	sleep 3
done
