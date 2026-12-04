# SAI-Challenger-UI

A web UI for the SAI-Challenger PoC. It shows targets, runs and results, and starts runs through
`scripts/poc/run_poc.sh` in your own SAI-Challenger checkout.

## You need

- Your own account on the Linux VM, with your SAI-Challenger checkout at `~/SAI-Challenger`
- `git`, `curl` and internet access

You don't need root. If uv (for Python 3.12+) or Node.js 20+ is missing, `setup.sh` downloads it into your home folder.

## Install and start

```bash
git clone https://github.com/rajeshmcalsoft/SAI-Challenger-UI.git
cd SAI-Challenger-UI
./setup.sh 8771
```

`8771` is your port. Everyone on the same VM needs a different one.

Open http://127.0.0.1:8771. If you use VS Code Remote-SSH, open the **Ports** panel and forward 8771 first.

## Every day

| To | Run |
|---|---|
| Start, or restart | `./start.sh` |
| Stop | `./start.sh stop` |
| Update to the latest code | `git pull && ./setup.sh` |
| See the server log | `tail ~/.local/state/sai-challenger-ui/server-8771.log` |

Restarting the UI doesn't stop a test that is running.

## If something is off

- **Your checkout is not at `~/SAI-Challenger`:** add `export SAI_CHALLENGER_UI_SC_ROOT=/path/to/SAI-Challenger` to
  `~/.bashrc`, open a new terminal, then run `./start.sh`.
- **The page stays on "Loading…":** in VS Code's Ports panel, remove your port and forward it again, then reload.
- **"The UI did not start":** the port is probably taken. Run `./setup.sh 8772` with another port.

## More

- User guide: every page and feature, troubleshooting, FAQ: [docs/wiki](docs/wiki/README.md)
- How it all works: [docs/HOW_THE_UI_WORKS.md](docs/HOW_THE_UI_WORKS.md)
- Tests: `cd server && .venv/bin/pytest -q`
- Develop with hot reload: `cd server && .venv/bin/sai-challenger-ui` (API on :8765), and in a second terminal
  `cd web && npm run dev` (http://localhost:5173). Node is in `~/.local/node/bin` if setup installed it.
