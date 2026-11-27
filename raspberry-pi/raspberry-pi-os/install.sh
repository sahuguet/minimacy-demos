#!/bin/sh
# Install the MTA board on Raspberry Pi OS (64-bit, desktop edition).
#
#   sh install.sh            # build Minimacy, install the board, start it at login
#   sh install.sh --no-autostart
#
# What it does:
#   1. installs the C compiler and X11 headers (apt)
#   2. downloads the Minimacy 2.1.6 release (sources + system libraries) and builds the X11 VM
#   3. copies the board to ~/mta-board/minimacy/mta_display
#   4. adds a desktop autostart entry and turns off screen blanking
# Run it again to update the board files; the VM is only rebuilt if missing.
set -eu

VERSION=2.1.6
URL="https://github.com/ambermind/minimacy/releases/download/$VERSION/minimacy-bin-$VERSION.tgz"
HERE=$(cd "$(dirname "$0")" && pwd)
BOARD_SRC="$HERE/../../mta-board"
DEST="$HOME/mta-board"
VM_DIR="$DEST/minimacy"
AUTOSTART=yes
[ "${1:-}" = "--no-autostart" ] && AUTOSTART=no

[ -f "$BOARD_SRC/mta.board.mcy" ] || { echo "mta-board/ not found (expected at ../../mta-board)"; exit 1; }

echo "== 1/4 build tools"
sudo apt-get update
sudo apt-get install -y build-essential libx11-dev libxext-dev libasound2-dev curl

echo "== 2/4 Minimacy $VERSION"
mkdir -p "$DEST"
if [ ! -x "$VM_DIR/bin/minimacyX11" ]; then
	TMP=$(mktemp -d)
	curl -fL "$URL" -o "$TMP/minimacy.tgz"
	tar xzf "$TMP/minimacy.tgz" -C "$TMP"
	rm -rf "$VM_DIR"
	mv "$TMP/minimacy-bin-$VERSION" "$VM_DIR"
	rm -rf "$TMP"
	# the release ships x86-64 Linux binaries: rebuild for the Pi's ARM CPU
	rm -f "$VM_DIR"/bin/minimacy "$VM_DIR"/bin/minimacyX11 "$VM_DIR"/bin/minimacyX11GL
	(cd "$VM_DIR/unix/linux" && make clean >/dev/null && make x11 -j"$(nproc)")
fi
[ -x "$VM_DIR/bin/minimacyX11" ] || { echo "build failed"; exit 1; }

echo "== 3/4 board files"
rm -rf "$VM_DIR/mta_display"
cp -R "$BOARD_SRC" "$VM_DIR/mta_display"
cp "$HERE/run.sh" "$DEST/run.sh"
chmod +x "$DEST/run.sh"

echo "== 4/4 autostart"
if [ "$AUTOSTART" = yes ]; then
	mkdir -p "$HOME/.config/autostart"
	sed "s|@RUN@|$DEST/run.sh|" "$HERE/mta-board.desktop" > "$HOME/.config/autostart/mta-board.desktop"
	# keep the screen on (no-op if raspi-config is missing)
	command -v raspi-config >/dev/null && sudo raspi-config nonint do_blanking 1 || true
	echo "The board will start at the next login. Start it now with: $DEST/run.sh"
else
	echo "Start the board with: $DEST/run.sh"
fi
echo "Settings (stop, theme): $VM_DIR/mta_display/mta.conf"
