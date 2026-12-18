#!/bin/zsh
# Every 15 min (launchd): publish the first due post from content/queue.json.
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
cd "${0:A:h:h}" || exit 1
mkdir -p logs
/usr/bin/python3 tools/scheduler.py >> logs/publish.log 2>&1
date "+%F %T" > logs/last_run
