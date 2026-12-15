#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
#
# Compila ffmpeg y ffprobe para Mac con chip Apple, en versión LGPL (sin partes GPL ni "nonfree"),
# con LAME para hacer mp3. Todo queda adentro de los dos programas: no dependen de nada instalado
# en la Mac, salvo lo que trae macOS.
#
#   bash mac/ffmpeg.sh <carpeta de salida>
#
# Deja: <salida>/ffmpeg, <salida>/ffprobe y <salida>/fuentes/ (el código fuente usado y este script,
# que la licencia LGPL pide entregar junto con los programas).
set -euo pipefail

FFMPEG_VER=9.1
FFMPEG_SHA=1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433
LAME_VER=3.100
LAME_SHA=ddfe36cab873794038ae2c1210557ad34857a4b6bdc515785d1da9e175b1da1e
: "${MACOSX_DEPLOYMENT_TARGET:=11.0}"
export MACOSX_DEPLOYMENT_TARGET

SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
WORK="$(mktemp -d)"
PREFIX="$WORK/prefix"
mkdir -p "$PREFIX" "$OUT/fuentes"
cd "$WORK"

bajar() {  # url, archivo, sha256
  curl -fsSL --retry 4 -o "$2" "$1"
  echo "$3  $2" | shasum -a 256 -c -
}
bajar "https://ffmpeg.org/releases/ffmpeg-$FFMPEG_VER.tar.xz" "ffmpeg-$FFMPEG_VER.tar.xz" "$FFMPEG_SHA"
bajar "https://downloads.sourceforge.net/project/lame/lame/$LAME_VER/lame-$LAME_VER.tar.gz" "lame-$LAME_VER.tar.gz" "$LAME_SHA"
cp "ffmpeg-$FFMPEG_VER.tar.xz" "lame-$LAME_VER.tar.gz" "$OUT/fuentes/"
cp "$SCRIPT" "$OUT/fuentes/ffmpeg.sh"

CFLAGS="-O2 -mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET"
JOBS="$(sysctl -n hw.ncpu)"

# LAME (LGPL): solo la biblioteca, para meterla adentro de ffmpeg
tar -xzf "lame-$LAME_VER.tar.gz"
cd "lame-$LAME_VER"
sed -i '' '/^lame_init_old$/d' include/libmp3lame.sym
CFLAGS="$CFLAGS" ./configure --prefix="$PREFIX" --build=aarch64-apple-darwin --host=aarch64-apple-darwin \
  --disable-shared --enable-static --disable-frontend --disable-decoder --disable-dependency-tracking
make -j"$JOBS" && make install
cp COPYING "$OUT/fuentes/LAME-COPYING.txt"
cd ..

# FFmpeg (LGPL). --disable-autodetect: que no use nada instalado en la compu donde se compila
# (Homebrew, por ejemplo); solo lo que se nombra acá, que viene con macOS.
tar -xJf "ffmpeg-$FFMPEG_VER.tar.xz"
cd "ffmpeg-$FFMPEG_VER"
./configure --prefix="$PREFIX" --arch=arm64 --cc=clang \
  --disable-autodetect --disable-gpl --disable-nonfree --disable-shared --enable-static \
  --disable-doc --disable-ffplay --disable-debug \
  --enable-pthreads --enable-zlib --enable-bzlib --enable-iconv --enable-securetransport \
  --enable-libmp3lame \
  --extra-cflags="$CFLAGS -I$PREFIX/include" --extra-ldflags="-mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET -L$PREFIX/lib"
make -j"$JOBS"
cp ffmpeg ffprobe "$OUT/"
cp LICENSE.md COPYING.LGPLv2.1 COPYING.LGPLv3 "$OUT/fuentes/"
codesign --force --sign - "$OUT/ffmpeg" "$OUT/ffprobe"   # firma "ad hoc": en Mac con chip Apple, sin firma no arranca
cd "$OUT"

# Controles: si alguno falla, no sigue.
for p in ffmpeg ffprobe; do
  echo "== $p"
  otool -L "$p"
  if otool -L "$p" | tail -n +2 | grep -vE '^\s+(/usr/lib/|/System/Library/)'; then
    echo "ERROR: $p usa bibliotecas que no vienen con macOS"; exit 1
  fi
  otool -l "$p" | grep -A3 LC_BUILD_VERSION | grep -E 'minos|platform' || true
done
./ffmpeg -hide_banner -buildconf | grep -q -- "--enable-gpl" && { echo "ERROR: salió GPL"; exit 1; }
./ffmpeg -hide_banner -encoders | grep -q libmp3lame || { echo "ERROR: falta libmp3lame"; exit 1; }
./ffmpeg -hide_banner -protocols | grep -qw https || { echo "ERROR: falta https"; exit 1; }
./ffmpeg -hide_banner -version | head -3
echo "ffmpeg listo en $OUT"
