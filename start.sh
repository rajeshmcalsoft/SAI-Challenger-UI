#!/bin/sh
# Start the UI, or restart it if it is already running. PORT=8790 ./start.sh for another port.
PORT=${PORT:-8770}
LOG=$HOME/.local/state/sai-challenger-ui/server-$PORT.log
cd "$(dirname "$0")/server" || exit 1
pkill -f ".venv/bin/sai-challenger-ui --port $PORT\$" && sleep 1
mkdir -p "$(dirname "$LOG")"
nohup .venv/bin/sai-challenger-ui --port "$PORT" >"$LOG" 2>&1 &
echo "UI on http://localhost:$PORT  (pid $!, log $LOG)"
