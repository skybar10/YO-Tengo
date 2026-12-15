#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
#
# Arma el disco para instalar (.dmg): la app, un acceso a Aplicaciones para arrastrarla y las instrucciones.
#     bash mac/dmg.sh dist/YO-Tengo.app out/YO-Tengo-mac.dmg
set -euo pipefail
APP="$1"
OUT="$2"
STAGE="$(mktemp -d)/YO-Tengo"
mkdir -p "$STAGE" "$(dirname "$OUT")"
ditto "$APP" "$STAGE/YO-Tengo.app"                  # ditto conserva enlaces, permisos y la firma
ln -s /Applications "$STAGE/Aplicaciones"
# con marca UTF-8 al principio: si no, TextEdit puede mostrar mal los acentos
{ printf '\xEF\xBB\xBF'; cat mac/LEEME-Mac.txt; } > "$STAGE/Cómo instalar YO-Tengo.txt"
rm -f "$OUT"
hdiutil create -volname "YO-Tengo" -srcfolder "$STAGE" -fs HFS+ -format UDZO -ov "$OUT"
shasum -a 256 "$OUT"
