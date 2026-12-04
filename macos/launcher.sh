#!/bin/bash
# Day-Trading Desk.app launcher: starts the local dashboard server (if needed) and opens it in its own window.
APP_NAME="Day-Trading Desk"
RES="$(cd "$(dirname "$0")/../Resources" && pwd)"
APPDIR="$RES/app"
PORT=8765
URL="http://localhost:$PORT"
LOG="$HOME/Library/Logs/DayTradingDesk.log"
export DTD_DATA="$HOME/Documents/Day-Trading Desk"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p "$DTD_DATA" "$(dirname "$LOG")"

notify() { osascript -e "display notification \"$1\" with title \"$APP_NAME\"" >/dev/null 2>&1; }
alert()  { osascript -e "display alert \"$APP_NAME\" message \"$1\" as critical" >/dev/null 2>&1; }
running() { curl -s --max-time 2 "$URL/_stcore/health" | grep -q ok; }
open_window() {
  if [ -d "/Applications/Google Chrome.app" ] || [ -d "$HOME/Applications/Google Chrome.app" ]; then
    open -na "Google Chrome" --args --app="$URL" --window-size=1440,900   # app-style window, no tabs or address bar
  else
    open "$URL"
  fi
}

REPO="politejupiter/Day-Trading-App"
APP_BUNDLE="$(cd "$RES/.." && cd .. && pwd)"
LSREGISTER=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister

# ---- App icon: build it if missing and force macOS to show it (Finder caches icons for new apps)
ensure_icon() {
  local png="$RES/icon.png" mark="$RES/.icon-applied-v2"
  [ -f "$mark" ] && return 0
  if [ ! -f "$png" ]; then
    curl -fsSL --max-time 10 "https://raw.githubusercontent.com/$REPO/main/macos/icon.png" -o "$png" 2>>"$LOG" || return 0
  fi
  cp "$png" "$APPDIR/icon.png" 2>/dev/null
  if [ ! -f "$RES/AppIcon.icns" ]; then
    local tmp set; tmp="$(mktemp -d)"; set="$tmp/AppIcon.iconset"; mkdir -p "$set"
    for s in 16 32 128 256 512; do
      sips -z $s $s "$png" --out "$set/icon_${s}x${s}.png" >/dev/null 2>&1
      sips -z $((s*2)) $((s*2)) "$png" --out "$set/icon_${s}x${s}@2x.png" >/dev/null 2>&1
    done
    iconutil -c icns "$set" -o "$RES/AppIcon.icns" 2>>"$LOG"
    rm -rf "$tmp"
  fi
  # Set the icon directly on the app and the Desktop shortcut (works even when the icon cache is stale)
  osascript -l JavaScript -e "ObjC.import('AppKit');
    var img = \$.NSImage.alloc.initWithContentsOfFile('$png');
    var ws = \$.NSWorkspace.sharedWorkspace;
    ws.setIconForFileOptions(img, '$APP_BUNDLE', 0);
    ws.setIconForFileOptions(img, '$HOME/Desktop/Day-Trading Desk', 0);" >>"$LOG" 2>&1
  [ -x "$LSREGISTER" ] && "$LSREGISTER" -f "$APP_BUNDLE" >/dev/null 2>&1
  touch "$APP_BUNDLE"
  touch "$mark"
}
ensure_icon

if running; then open_window; exit 0; fi

# ---- Auto-update: pull the latest app files from GitHub (skipped silently when offline)
LOCAL_V="$(cat "$APPDIR/VERSION" 2>/dev/null || echo 0)"
RAW="${DTD_RAW_URL:-https://raw.githubusercontent.com/$REPO/main}"
TARBALL="${DTD_TARBALL_URL:-https://codeload.github.com/$REPO/tar.gz/refs/heads/main}"
REMOTE_V="$(curl -fsSL --max-time 5 "$RAW/VERSION" 2>/dev/null | tr -d '[:space:]')"
if [ -n "$REMOTE_V" ] && [ "$REMOTE_V" != "$LOCAL_V" ]; then
  TMP="$(mktemp -d)"
  if curl -fsSL --max-time 60 "$TARBALL" | tar -xz -C "$TMP" 2>>"$LOG"; then
    NEW="$(find "$TMP" -maxdepth 1 -mindepth 1 -type d | head -1)"
    if [ -f "$NEW/app.py" ] && [ -f "$NEW/VERSION" ]; then
      cp "$NEW"/app.py "$NEW"/data.py "$NEW"/learn.py "$NEW"/requirements.txt "$NEW"/VERSION "$APPDIR/"
      if [ -f "$NEW/macos/icon.png" ] && ! cmp -s "$NEW/macos/icon.png" "$RES/icon.png"; then
        cp "$NEW/macos/icon.png" "$RES/icon.png"; rm -f "$RES/AppIcon.icns" "$RES/.icon-applied-v2"
      fi
      RELAUNCH=""
      if [ -f "$NEW/macos/launcher.sh" ] && ! cmp -s "$NEW/macos/launcher.sh" "$0"; then
        cp "$NEW/macos/launcher.sh" "$0.new" && chmod +x "$0.new" && mv "$0.new" "$0" && RELAUNCH=1
      fi
      echo "updated $LOCAL_V -> $REMOTE_V $(date)" >>"$LOG"
      notify "Updated to version $REMOTE_V"
    fi
  fi
  rm -rf "$TMP"
  [ -n "$RELAUNCH" ] && exec "$0"   # run the new launcher now (it will see the versions match and skip updating)
fi
[ -n "$DTD_UPDATE_ONLY" ] && exit 0   # test hook

if ! command -v uv >/dev/null 2>&1; then
  notify "First run: installing components (about a minute)…"
  curl -LsSf https://astral.sh/uv/install.sh | sh >>"$LOG" 2>&1 || { alert "Couldn't install components. Check your internet connection. Details: $LOG"; exit 1; }
fi

cd "$APPDIR" || { alert "App files are missing. Re-run install.command."; exit 1; }
notify "Starting…"
echo "=== launch $(date) ===" >>"$LOG"
nohup uv run --python 3.12 --with-requirements requirements.txt \
  streamlit run app.py --server.headless true --server.port "$PORT" --browser.gatherUsageStats false >>"$LOG" 2>&1 &

for _ in $(seq 1 240); do running && break; sleep 1; done
if running; then open_window; else alert "The dashboard didn't start. Details are in $LOG"; exit 1; fi
