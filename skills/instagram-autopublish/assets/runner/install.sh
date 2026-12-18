#!/bin/zsh
# Usage: zsh install.sh <project_dir> <label>        e.g.  zsh install.sh ~/Documents/mychar com.mychar
# Builds ~/Applications/<label> Runner.app and (re)loads two launchd jobs:
#   <label>.publish  every 15 min  -> <project>/ops/publish.sh
#   <label>.weekly   daily 00:30   -> <project>/ops/weekly.sh   (only if that file exists)
# The first run shows a macOS prompt: allow access to the Documents folder (otherwise the jobs hang silently).
# Re-run after moving the project folder.
set -e
PROJ=${1:A}; LABEL=${2:?usage: install.sh <project_dir> <label>}
HERE=${0:A:h}; APP="$HOME/Applications/$LABEL Runner.app"; BIN="$APP/Contents/MacOS/runner"
[[ -f "$PROJ/ops/publish.sh" ]] || { echo "missing $PROJ/ops/publish.sh"; exit 1; }
mkdir -p "$APP/Contents/MacOS" "$HOME/Library/LaunchAgents"
sed -e "s|__LABEL__|$LABEL|g" "$HERE/Info.plist" > "$APP/Contents/Info.plist"
clang -O2 -DOPS_DIR="\"$PROJ/ops/\"" -o "$BIN" "$HERE/runner.c"
codesign --force --sign - --identifier "$LABEL.runner" "$APP"
job() {   # job <name> <script> <schedule-xml>
  local PL="$HOME/Library/LaunchAgents/$LABEL.$1.plist"
  cat > "$PL" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL.$1</string>
  <key>ProgramArguments</key><array><string>$BIN</string><string>$2</string></array>
  $3
  <key>StandardErrorPath</key><string>/tmp/$LABEL.$1.err</string>
</dict></plist>
PLIST
  launchctl bootout gui/$(id -u) "$PL" 2>/dev/null || true
  launchctl bootstrap gui/$(id -u) "$PL"
  echo "loaded $LABEL.$1"
}
job publish publish.sh "<key>StartInterval</key><integer>900</integer><key>RunAtLoad</key><true/>"
[[ -f "$PROJ/ops/weekly.sh" ]] && job weekly weekly.sh \
  "<key>StartCalendarInterval</key><dict><key>Hour</key><integer>0</integer><key>Minute</key><integer>30</integer></dict>"
echo "installed: $APP"
