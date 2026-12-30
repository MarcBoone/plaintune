#!/bin/bash
# Bouwt "dist/Mijn Muziek.app". Met --installeer wordt de app ook in ~/Applications gezet en geopend.
set -euo pipefail
cd "$(dirname "$0")"
APP="dist/Mijn Muziek.app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
R="$APP/Contents/Resources"
cp mac/Info.plist "$APP/Contents/"
cp mac/server-start mac/noot.icns speler/server.py speler/index.html speler/icon.png "$R/"
cp -R vendor/mutagen "$R/"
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

if [ "${1:-}" = "--installeer" ]; then
  [ "$(uname)" = Darwin ] || { echo "Installeren kan alleen op een Mac." >&2; exit 1; }
  DOEL="$HOME/Applications/Mijn Muziek.app"
  if pgrep -f "$DOEL/Contents/MacOS/start" >/dev/null; then
    osascript -e 'tell application id "local.mijnmuziek.speler" to quit' || true
    for _ in 1 2 3 4 5 6 7 8 9 10; do pgrep -f "$DOEL/Contents/MacOS/start" >/dev/null || break; sleep 0.5; done
  fi
  mkdir -p "$HOME/Applications"
  rm -rf "$DOEL"
  ditto "$APP" "$DOEL"
  open "$DOEL"
  echo "Geinstalleerd: $DOEL"
fi
