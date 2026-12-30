#!/bin/bash
# Bouwt "dist/Plaintune.app".
#   --installeer  zet de app ook in ~/Applications en opent hem
#   --dmg         levert Python mee en maakt dist/Plaintune-<versie>.dmg, om aan anderen te geven
set -euo pipefail
cd "$(dirname "$0")"
APP="dist/Plaintune.app"
R="$APP/Contents/Resources"
# Losse Python van https://github.com/astral-sh/python-build-standalone. Bij een nieuwe versie ook de controlesom aanpassen.
PY_DATUM=20261215
PY_BESTAND="cpython-3.13.18+$PY_DATUM-aarch64-apple-darwin-install_only_stripped.tar.gz"
PY_SOM=d48c41b0e03bb060c3a87e18b00e4b1947671fb0286fa6c9066e1637f40c82c8

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$R"
cp mac/Info.plist "$APP/Contents/"
cp -R mac/nl.lproj mac/en.lproj mac/server-start mac/noot.icns speler/server.py speler/index.html speler/icon.png LICENSE "$R/"
cp -R vendor/mutagen "$R/"

if [ "${1:-}" = "--dmg" ]; then
  mkdir -p cache
  if [ ! -f "cache/$PY_BESTAND" ]; then
    curl -fL --proto '=https' -o "cache/$PY_BESTAND.deel" "https://github.com/astral-sh/python-build-standalone/releases/download/$PY_DATUM/${PY_BESTAND/+/%2B}"
    mv "cache/$PY_BESTAND.deel" "cache/$PY_BESTAND"
  fi
  echo "$PY_SOM  cache/$PY_BESTAND" | shasum -a 256 -c - >/dev/null || { echo "De controlesom van Python klopt niet." >&2; exit 1; }
  tar -xzf "cache/$PY_BESTAND" -C "$R"
  # Weglaten wat de speler niet gebruikt.
  rm -rf "$R"/python/{include,share} "$R"/python/lib/{tcl*,tk*,itcl*,thread*,libtcl*,libtk*,pkgconfig} \
    "$R"/python/lib/python3.*/{test,idlelib,tkinter,turtledemo,ensurepip,site-packages,config-*}
fi
find "$R" -name __pycache__ -prune -exec rm -rf {} +

OPTS=(-x objective-c -fblocks -fno-objc-arc -fobjc-exceptions -O1 mac/main.m -o "$APP/Contents/MacOS/start"
      -framework AppKit -framework WebKit -framework Foundation -framework CoreFoundation -lobjc)
if [ "$(uname)" = Darwin ] && xcode-select -p >/dev/null 2>&1; then
  xcrun clang -arch arm64 -mmacosx-version-min=12.0 "${OPTS[@]}"
elif python3 -m ziglang version >/dev/null 2>&1; then
  # Zonder Xcode-hulpmiddelen (of op Linux): pip install ziglang
  python3 -m ziglang cc -target aarch64-macos.12.0 -s -Ftools/macos-stubs/fw -Ltools/macos-stubs/lib "${OPTS[@]}"
else
  echo "Geen compiler gevonden. Voer 'xcode-select --install' uit, of 'pip install ziglang'." >&2
  exit 1
fi
if [ "$(uname)" = Darwin ]; then
  xattr -cr "$APP"
  codesign --force --deep -s - "$APP"
fi
echo "Gebouwd: $APP"

case "${1:-}" in
--dmg)
  DMG="dist/Plaintune-$(plutil -extract CFBundleShortVersionString raw mac/Info.plist).dmg"
  T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
  ditto "$APP" "$T/Plaintune.app"
  ln -s /Applications "$T/Applications"
  hdiutil create -quiet -volname Plaintune -srcfolder "$T" -format UDZO -ov "$DMG"
  echo "Installer: $DMG"
  ;;
--installeer)
  [ "$(uname)" = Darwin ] || { echo "Installeren kan alleen op een Mac." >&2; exit 1; }
  DOEL="$HOME/Applications/Plaintune.app"
  if pgrep -f "$DOEL/Contents/MacOS/start" >/dev/null; then
    osascript -e 'tell application id "io.github.marcboone.plaintune" to quit' || true
    for _ in 1 2 3 4 5 6 7 8 9 10; do pgrep -f "$DOEL/Contents/MacOS/start" >/dev/null || break; sleep 0.5; done
  fi
  mkdir -p "$HOME/Applications"
  rm -rf "$DOEL"
  ditto "$APP" "$DOEL"
  open "$DOEL"
  echo "Geinstalleerd: $DOEL"
  ;;
esac
