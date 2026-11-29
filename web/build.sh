#!/bin/sh
# Build Minimacy for the browser (WebAssembly) with the demos, into web/dist.
#
#   sh build.sh [MINIMACY_CHECKOUT]        default: ../../minimacy (next to minimacy-demos)
#
# Needs Emscripten (brew install emscripten). The Minimacy checkout isn't modified: its sources
# are copied to web/build and patched there (patch_src.py).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
MINI=$(cd "${1:-$HERE/../../minimacy}" && pwd)
B="$HERE/build"
OUT="$HERE/dist"
command -v emcc >/dev/null || { echo "needs Emscripten: brew install emscripten"; exit 1; }
[ -f "$MINI/src/minimacy.h" ] || { echo "not a Minimacy checkout: $MINI"; exit 1; }

rm -rf "$B" "$OUT"
mkdir -p "$B/fs/minimacy/bin" "$B/fs/minimacy/demos" "$OUT"
python3 "$HERE/patch_src.py" "$MINI/src" "$B/src"

# the file system the page starts with: Minimacy's rom/ and the demos, under /minimacy.
# bin/minimacy is an empty stand-in for the executable: Minimacy finds rom/ next to bin/.
cp -R "$MINI/rom" "$B/fs/minimacy/rom"
: > "$B/fs/minimacy/bin/minimacy"
for d in mta-board airport-board strip-board movie-player; do
	mkdir -p "$B/fs/minimacy/demos/$d"
	( cd "$HERE/../$d" && find . -type f ! -path './media/*' ! -name '*.py' ! -name '*.sh' ! -name '*.md' ! -name '.DS_Store' \
		| while read -r f; do mkdir -p "$B/fs/minimacy/demos/$d/$(dirname "$f")"; cp "$f" "$B/fs/minimacy/demos/$d/$f"; done )
done

echo "== compiling (wasm64)"
emcc -O2 ${MCY_DEBUG:-} -DON_WEB -I"$B/src" -I"$HERE/platform" \
	"$B"/src/*.c "$HERE/platform/minimacy_web.c" \
	-o "$OUT/minimacy.js" \
	-sMEMORY64=1 -sASYNCIFY=1 -sASYNCIFY_STACK_SIZE=262144 \
	-sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=134217728 -sMAXIMUM_MEMORY=4294967296 -sSTACK_SIZE=4194304 \
	-sINVOKE_RUN=0 -sEXIT_RUNTIME=0 -sFORCE_FILESYSTEM=1 \
	-sEXPORTED_RUNTIME_METHODS=callMain,FS \
	--pre-js "$HERE/platform/pre.js" \
	--preload-file "$B/fs/minimacy@/minimacy" \
	-Wno-everything -Werror=implicit-function-declaration -Werror=int-conversion

cp "$HERE/site/index.html" "$OUT/"
# the movie isn't preloaded (it's big): the page downloads it only when the movie player starts
if [ -f "$HERE/../movie-player/media/bbb.mmov" ]; then
	mkdir -p "$OUT/media"
	cp "$HERE/../movie-player/media/bbb.mmov" "$OUT/media/bbb.mmov"
fi
ls -la "$OUT"
echo "== done: serve it with  python3 $HERE/serve.py  and open http://localhost:8080"
