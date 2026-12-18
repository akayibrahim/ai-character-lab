#!/bin/zsh
# Daily 00:30 (launchd): produce next week's posts when the queue ends within 2 days (tools/weekly.py decides).
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.local/bin"
cd "${0:A:h:h}" || exit 1
mkdir -p logs
pgrep -f "tools/weekly.py" >/dev/null && exit 0          # already running
# GPU work only on AC power: wait up to 6 h for the charger, else skip today (tomorrow 00:30 retries).
deadline=$(( $(date +%s) + 6*3600 ))
until pmset -g ps | head -1 | grep -q "AC Power"; do
  if (( $(date +%s) >= deadline )); then
    echo "$(date '+%F %T') on battery for 6 h, weekly skipped" >> logs/weekly.log
    /usr/bin/python3 tools/notify.py "Weekly production skipped: the Mac was on battery for 6 h. Retrying tomorrow 00:30." >> logs/weekly.log 2>&1
    exit 0
  fi
  sleep 60
done
MFLUX_PY=$(/usr/bin/python3 -c 'import sys; sys.path.insert(0, "tools"); import project; print(project.path(project.get("mflux_python", "~/.local/share/uv/tools/mflux/bin/python")))')
"$MFLUX_PY" tools/weekly.py >> logs/weekly.log 2>&1
