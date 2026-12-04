# Install and Start

**In short:** clone the repo, run `./setup.sh <port>`, open `http://127.0.0.1:<port>`. After that, `./start.sh`
starts or restarts the UI and `./start.sh stop` stops it.

## You need

- Your own account on the Linux VM, with your SAI-Challenger checkout at `~/SAI-Challenger`
  (another place works too: see [Settings](#settings)).
- `git`, `curl` and internet access.
- Permission to run `docker ps`. Without it, the UI can't show container state or start runs.

You don't need root. If uv (for Python 3.12 or newer) or Node.js 20 or newer is missing, `setup.sh` downloads it
into your home folder. It downloads Node.js only on x86_64 machines. On any other machine, install Node.js 20 or
newer yourself first.

## Install

```bash
git clone https://github.com/rajeshmcalsoft/SAI-Challenger-UI.git
cd SAI-Challenger-UI
./setup.sh 8771
```

`8771` is your port. **Everyone on the same VM needs a different port.** To see which ports are taken:
`ss -ltn | grep 87`.

`setup.sh`:

1. remembers the port (in the file `.port`)
2. warns if it finds no checkout at `~/SAI-Challenger` (or at `SAI_CHALLENGER_UI_SC_ROOT`)
3. installs uv into `~/.local/bin` if it's missing, and the server into `server/.venv`
4. installs Node.js into `~/.local/node` if it's missing, then builds the web app
5. starts the UI with `./start.sh`

When it's done, it prints `UI on http://127.0.0.1:8771  (log: …)`.

## Open it

The UI listens on `127.0.0.1` only, so only the VM itself can reach it.

- **On the VM itself:** open `http://127.0.0.1:<port>`.
- **From your laptop, with VS Code Remote-SSH:** open the **Ports** panel, forward your port, then open
  `http://localhost:<port>`.
- **From your laptop, with plain SSH:** `ssh -L <port>:127.0.0.1:<port> <you>@<vm>`, then open
  `http://localhost:<port>`.

> Runs can be started only from a page opened as `127.0.0.1` or `localhost`. All three ways above do that.

## Every day

| To | Run (in the `SAI-Challenger-UI` folder) |
|---|---|
| Start, or restart | `./start.sh` |
| Stop | `./start.sh stop` |
| Update to the latest code | `git pull && ./setup.sh` (the port is remembered) |
| See the server log | `tail ~/.local/state/sai-challenger-ui/server-<port>.log` |

- `start.sh` takes the port from `PORT` if set, else from `.port`, else uses 8770.
- It stops only your own UI on that port, never someone else's.
- **Restarting or stopping the UI doesn't stop a test that is running.** The run carries on, and the UI picks it
  up again when it starts. A run that was still queued is dropped. See [Starting a Run](Starting-a-Run.md#queues-and-locks).

## Settings

Set these in `~/.bashrc`, open a new terminal, then run `./start.sh`.

| Variable | Default | What it sets |
|---|---|---|
| `SAI_CHALLENGER_UI_SC_ROOT` | `~/SAI-Challenger` | The checkout the UI reads and runs `run_poc.sh` in |
| `SAI_CHALLENGER_UI_CONFIG` | `~/.config/sai-challenger-ui` | Gap kinds, `gates.toml`, `target_facts.toml` |
| `SAI_CHALLENGER_UI_STATE` | `~/.local/state/sai-challenger-ui` | Records and console output of UI runs |
| `SAI_CHALLENGER_UI_LOCK_DIR` | `/opt/sai-poc/locks` | Where the target locks are (the same folder `run_poc.sh` uses) |
| `SAI_CHALLENGER_UI_MODE` | `local` | Any other value turns off starting runs and editing gap kinds |

**Whether a target forwards packets.** The profiles have no key for this yet, so the UI keeps it in its own
`target_facts.toml`: saivpp forwards packets, and saivs and saivs-thrift don't. To change it on your machine,
create `~/.config/sai-challenger-ui/target_facts.toml`:

```toml
[saivpp]
forwards_traffic = true
```

Your file overrides the built-in one, target by target.

## For developers

- Server tests: `cd server && .venv/bin/pytest -q`
- Hot reload: `cd server && .venv/bin/sai-challenger-ui` (API on port 8765), and in a second terminal
  `cd web && npm run dev` (open `http://localhost:5173`). If `setup.sh` installed Node.js, it's in
  `~/.local/node/bin`.
- The server's API is described at `http://127.0.0.1:<port>/api/docs`.

Next: [Targets](Targets.md).
