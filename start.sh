#!/bin/sh
# Start the UI, or restart it if it is already running. ./start.sh stop stops it.
# Port: $PORT, else the one given to ./setup.sh, else 8770.
cd "$(dirname "$0")" || exit 1
PORT=${PORT:-$(cat .port 2>/dev/null || echo 8770)}
LOG=$HOME/.local/state/sai-challenger-ui/server-$PORT.log
pkill -u "$(id -u)" -f ".venv/bin/sai-challenger-ui --port $PORT\$" && sleep 1
[ "$1" = stop ] && { echo "Stopped the UI on port $PORT"; exit 0; }
mkdir -p "$(dirname "$LOG")"
cd server || exit 1
nohup .venv/bin/sai-challenger-ui --port "$PORT" >"$LOG" 2>&1 &
sleep 2
kill -0 $! 2>/dev/null || { echo "The UI did not start. End of $LOG:"; tail -5 "$LOG"; exit 1; }
echo "UI on http://127.0.0.1:$PORT  (log: $LOG)"
