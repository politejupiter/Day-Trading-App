#!/bin/bash
# One-time installer: builds "Day-Trading Desk.app" in ~/Applications and puts a shortcut on your Desktop.
# Run it from Terminal:  bash install.command
set -e
SRC="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
REPO="politejupiter/Day-Trading-App"
if [ ! -f "$SRC/app.py" ]; then   # run via curl | bash: download the latest version first
  DL="$(mktemp -d)"
  echo "Downloading Day-Trading Desk…"
  curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/main" | tar -xz -C "$DL"
  SRC="$(find "$DL" -maxdepth 1 -mindepth 1 -type d | head -1)"
fi
APP="$HOME/Applications/Day-Trading Desk.app"
DATA="$HOME/Documents/Day-Trading Desk"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

echo "1/5  Building the app…"
mkdir -p "$HOME/Applications" "$DATA"
pkill -f "streamlit run app.py --server.headless true --server.port 8765" 2>/dev/null || true
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/app"
cp "$SRC"/app.py "$SRC"/data.py "$SRC"/learn.py "$SRC"/requirements.txt "$SRC"/VERSION "$APP/Contents/Resources/app/"
cp "$SRC/macos/Info.plist" "$APP/Contents/Info.plist"
cp "$SRC/macos/launcher.sh" "$APP/Contents/MacOS/DayTradingDesk"
chmod +x "$APP/Contents/MacOS/DayTradingDesk"

echo "2/5  Making the icon…"
TMP="$(mktemp -d)"; SET="$TMP/AppIcon.iconset"; mkdir -p "$SET"
for s in 16 32 128 256 512; do
  sips -z $s $s "$SRC/macos/icon.png" --out "$SET/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$SRC/macos/icon.png" --out "$SET/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$SET" -o "$APP/Contents/Resources/AppIcon.icns"
rm -rf "$TMP"
cp "$SRC/macos/icon.png" "$APP/Contents/Resources/icon.png"; cp "$SRC/macos/icon.png" "$APP/Contents/Resources/app/icon.png"

if [ -f "$SRC/journal.csv" ] && [ ! -f "$DATA/journal.csv" ]; then
  cp "$SRC/journal.csv" "$DATA/journal.csv"; echo "     Moved your existing trade journal to $DATA"
fi

echo "3/5  Installing components (first time only, ~1 minute)…"
if ! command -v uv >/dev/null 2>&1; then curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; fi
(cd "$APP/Contents/Resources/app" && uv run -q --python 3.12 --with-requirements requirements.txt python -c "import streamlit, yfinance, plotly")

echo "4/5  Adding a shortcut to your Desktop…"
rm -f "$HOME/Desktop/Day-Trading Desk"
ln -s "$APP" "$HOME/Desktop/Day-Trading Desk"
osascript -l JavaScript -e "ObjC.import('AppKit');
  var img = \$.NSImage.alloc.initWithContentsOfFile('$APP/Contents/Resources/icon.png');
  var ws = \$.NSWorkspace.sharedWorkspace;
  ws.setIconForFileOptions(img, '$APP', 0);
  ws.setIconForFileOptions(img, '$HOME/Desktop/Day-Trading Desk', 0);" >/dev/null 2>&1 || true
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP" >/dev/null 2>&1 || true
touch "$APP" "$APP/Contents/Resources/.icon-applied-v2"

echo "5/5  Done! Opening Day-Trading Desk…"
echo "     Desktop shortcut: Day-Trading Desk · App: $APP · Journal: $DATA"
echo "     Tip: drag the app into your Dock to keep it there. Updates install automatically when you open the app."
open "$APP"
