#!/bin/sh
# Install the UI and start it: ./setup.sh <port>. Run it again after git pull (the port is remembered).
# Everything goes into this folder and your home folder; no root needed.
set -e
cd "$(dirname "$0")"
NODE=v24.22.3  # downloaded to ~/.local/node only if Node.js 20+ is missing
export PATH="$HOME/.local/bin:$HOME/.local/node/bin:$PATH"

[ -n "$1" ] && echo "$1" > .port
SC=${SAI_CHALLENGER_UI_SC_ROOT:-$HOME/SAI-Challenger}
[ -f "$SC/scripts/poc/run_poc.sh" ] || echo "Warning: no SAI-Challenger checkout at $SC. Set SAI_CHALLENGER_UI_SC_ROOT."

echo "== Server (Python 3.12+)"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh
[ -x server/.venv/bin/python ] || uv venv -q --python ">=3.12" server/.venv
uv pip install -q --python server/.venv/bin/python -e "./server[server,dev]"

echo "== Web app (Node.js 20+)"
if ! node -e 'process.exit(process.versions.node.split(".")[0] < 20)' 2>/dev/null; then
  [ "$(uname -m)" = x86_64 ] || { echo "Install Node.js 20 or newer, then run this again."; exit 1; }
  mkdir -p "$HOME/.local/node"
  curl -fsSL "https://nodejs.org/dist/$NODE/node-$NODE-linux-x64.tar.gz" | tar -xz --strip-components=1 -C "$HOME/.local/node"
fi
(cd web && npm ci --silent --no-audit --no-fund && npm run build --silent)

./start.sh
