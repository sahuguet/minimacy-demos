#!/bin/sh
# Download Big Buck Bunny and convert part of it into media/bbb.mmov for the movie player.
#
#   sh get-bbb.sh              # one minute from 1:00
#   sh get-bbb.sh 0 120        # two minutes from the start
#
# Big Buck Bunny, (c) 2008 Blender Foundation, www.bigbuckbunny.org, licensed under the Creative
# Commons Attribution 3.0 licence. Needs ffmpeg (brew install ffmpeg) and Pillow (pip3 install pillow).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
START="${1:-60}"
DURATION="${2:-60}"
command -v ffmpeg >/dev/null || { echo "needs ffmpeg: brew install ffmpeg"; exit 1; }
python3 -c "import PIL" 2>/dev/null || { echo "needs Pillow: pip3 install pillow"; exit 1; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
echo "== downloading Big Buck Bunny (640x360, 116 MB)"
curl -fL -o "$TMP/bbb.zip" https://download.blender.org/peach/bigbuckbunny_movies/BigBuckBunny_640x360.m4v.zip
unzip -q "$TMP/bbb.zip" -d "$TMP"
mkdir -p "$HERE/media"
echo "== converting $DURATION s from $START s"
python3 "$HERE/make-movie.py" "$TMP/BigBuckBunny_640x360.m4v" "$HERE/media/bbb.mmov" \
	--start "$START" --duration "$DURATION" \
	--title "Big Buck Bunny  ·  © 2008 Blender Foundation  ·  CC BY 3.0"
echo "== done: media/bbb.mmov"
