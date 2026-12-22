# Troubleshooting

**In short:** find the message or symptom below. Most problems are the port, the checkout path, Docker access, or a
target that is busy or stopped. When nothing here fits, read the server log:
`tail ~/.local/state/sai-challenger-ui/server-<port>.log`.

## Installing and opening

| You see | Why | Do this |
|---|---|---|
| `The UI did not start.` and the end of the log | The port is probably taken. | `./setup.sh 8772` (any free port). See which are taken: `ss -ltn \| grep 87` |
| `Warning: no SAI-Challenger checkout at …` | Your checkout isn't at `~/SAI-Challenger`. | Add `export SAI_CHALLENGER_UI_SC_ROOT=/path/to/SAI-Challenger` to `~/.bashrc`, open a new terminal, run `./start.sh`. |
| `Install Node.js 20 or newer, then run this again.` | The machine isn't x86_64, so `setup.sh` can't download Node.js. | Install Node.js 20 or newer, then run `./setup.sh` again. |
| The page stays on **Loading…** (VS Code) | The forwarded port went stale. | In VS Code's **Ports** panel, remove your port, forward it again, then reload the page. |
| The browser can't connect at all | The UI isn't running, or you're using the wrong port. | Run `./start.sh`. It prints the address. |
| `{"detail":"web build not found; run npm run build in web/"}` | The web app wasn't built. | Run `./setup.sh` again. |
| `Couldn't load this: … Is the server running?` | The page can't reach the server, or the item no longer exists. | Run `./start.sh`, then reload. Check the server log. |
| The footer shows the wrong checkout | `SAI_CHALLENGER_UI_SC_ROOT` points elsewhere, or isn't set. | Set it as above, then run `./start.sh`. |

## Targets

| You see | Why | Do this |
|---|---|---|
| Banner `Can't reach Docker. Is your user in the docker group?` | `docker ps` failed for your user. The error is shown after `docker ps said:`. | Ask the VM admin to give your user Docker access, then reload. |
| **Container stopped (ask the testbed admin)** or **No container (ask the testbed admin)** | The target's container isn't running, or doesn't exist. The UI can't start containers. | Ask the testbed admin. |
| **Busy: \<name\>'s CLI run since HH:MM** | Someone's run holds the target's lock. | Run anyway: your run queues and starts when theirs ends. Or wait. |
| A target is missing | The UI shows one card per `tests/poc/targets/*.json` in **your** checkout. | Check that the profile exists in your checkout. |
| **Never run** on a card | No report for that target in your `tests/poc/reports/`. | Start a run. |
| **Low memory: starting another container may fail** | Less than 1.5 GB free on the VM. | If a container needs to be started, tell the testbed admin about the low memory. |
| The card shows only a few tests, and **Gate: 1 of 6 rules fail** | The newest run was a small run. Cards always show the newest run. A partial run always fails **The full PoC suite ran**. | Expected. Run the full suite to see full results. |

## Starting runs

| You see | Why | Do this |
|---|---|---|
| **Run** is greyed out, with the hint `Runs can be started only in local mode` | `SAI_CHALLENGER_UI_MODE` is set to something other than `local`, **or** another UI server of yours manages runs (the server log says `another sai-challenger-ui server manages runs in …; this one only shows them.`). | Check with `echo $SAI_CHALLENGER_UI_MODE` and `pgrep -u $USER -af 'sai-challenger-ui --port'` (lists your UI servers and their ports). Remove the variable from `~/.bashrc` and open a new terminal, or stop the other server (`PORT=<its port> ./start.sh stop`), then `./start.sh`. |
| `Couldn't start: Runs can only be started from this machine (localhost)` | The page was opened under another name. | Open it as `http://127.0.0.1:<port>` or `http://localhost:<port>`. |
| `Couldn't start: Another sai-challenger-ui server on this machine manages runs: start them there` | Two UI servers of yours share one state folder. | Stop one of them. |
| `<target>: … It won't run.` | That target is blocked (container stopped, no container, no Docker). | See [Targets](#targets) above. |
| `Nothing can run with these choices.` | Every chosen target is blocked, or nothing was chosen. | Change **Where** or **What**. |
| `The last run on <target> has no failures to rerun.` | **Last run's failures** found nothing to rerun. | Choose something else under **What**. |
| `The test list is incomplete. …` | A test file has a syntax error, or imports tests in a way the UI can't follow (`import *`, `import … as …`, a name that isn't there). | Fix the file and line it names. Import tests by name: `from .l3_tests.test_vrf import test_poc_l3_vrf_remove`. |
| `… doesn't forward packets: its N traffic tests will be skipped.` | Traffic tests need a target that forwards packets. | Expected. Run traffic tests on saivpp. |

## During and after a run

| You see | Why | Do this |
|---|---|---|
| **Waiting for the lock** | Another run holds the target's lock. The banner names it. | Wait, or **Take off the queue**. |
| **Cancel** is greyed out | A started run can't be stopped from the UI. It carries on even if you close the page or stop the UI. | Wait for it to end. If it must be stopped, ask the testbed admin. |
| **Ended without a report** and `No report was written: pytest stopped before running tests, or run_poc.sh was interrupted. The console shows why.` | `run_poc.sh` ended before pytest wrote its report. | Open **Console** at the bottom of the page and read the end. |
| `run_poc.sh exited with N. Open the console below to see why.` | Same as above. | Open **Console**. |
| **Not run** · `Taken off the queue before it started. Nothing was run.` | You took it off the queue. | |
| **Not run** · `The UI server stopped before this run started. Nothing was run.` | The UI was restarted while the run was queued. | Start it again. |
| **Not run** · `The target's profile changed its lock while this run was queued.` | The profile was edited while the run waited. | Start it again. |
| `Not retried: <reason>` | **Retry failures** couldn't start a retry, for example because the container stopped. | Fix the reason, then use **Rerun › Failed only**. |
| No notification when a run ends | The browser blocked notifications for the site. | Allow notifications for the page in your browser's site settings. The note at the bottom of the page still appears. |

## Results

| You see | Why | Do this |
|---|---|---|
| **Cleanup error** | Objects may be left on the switch. The next run can fail with "already exists". | A container restart clears them. Containers are shared, so ask the testbed admin. |
| All traffic tests **Skipped**, reason `needs --traffic on a forwarding target` | Traffic was off, or the target doesn't forward packets. | Rerun on saivpp with **Traffic: On**. |
| A traffic check fails, with the hint `VPP's own MLD frame (to 33:33:…) arrived during the check.` | The MLD filter was off in that run. | Rerun with **MLD filter: On** or **Profile**. |
| **Gap now passes** | The target now passes a test recorded as an expected gap. | Remove the gap from `tests/poc/targets/<target>.json`. |
| Warning `Not in the current <target>.json: xfail was called inside the test.` | The test marked itself as an expected gap. | Move the gap into the profile. |
| **Compare** shows `not run` almost everywhere | Compare uses each target's newest run, and that run was small. | Run the full suite on each target. |
| **Run diff** shows `Couldn't load this: 404 two runs are needed …` | saivs or saivs-thrift has no run of PoC tests yet. | Run both targets. |

## Logs and packets

| You see | Why | Do this |
|---|---|---|
| `This run has no test logs.` | The run is older than 26 Nov 2026, or ran with `-p no:poc_testlog`. | **Rerun the same N tests** to get a run with logs. |
| `run_poc.sh wrote no log for this test in this run (a collection error leaves none).` | pytest couldn't collect the test. | Look at the run's **Console** (UI runs) or run the command from a terminal. |
| `This log is longer than the UI shows.` | The log is very long. | Click **Open as text**. |
| `N logs couldn't be matched to a test in the JUnit report` | A log file has no matching test in the report. | Open the index to find them. |
| `The pcap can't be read: …` | The file is damaged, or of a kind the UI can't read. | **Download the pcap** and open it in Wireshark. |
| No port column in Packets | The pcap is a classic pcap, which doesn't record the port. | Read the ports from the log's *Send and check* lines. |

## Gaps and gates

| You see | Why | Do this |
|---|---|---|
| No **Change kind** or **Edit** | The UI isn't in local mode. | Unset `SAI_CHALLENGER_UI_MODE` and run `./start.sh`. |
| `the link must start with http:// or https://` | The link isn't a web address. | Fix the link, or leave it empty. |
| Gates tab: `… has no usable rules: using the defaults` or `… can't be read (…): using the defaults` | `gates.toml` has a mistake. | Fix it. See [Gaps and Gates](Gaps-and-Gates.md#your-own-rules). Each rule needs `id` and a known `type`. |

## Where to look

| What | Where |
|---|---|
| Server log | `~/.local/state/sai-challenger-ui/server-<port>.log` |
| Records of UI runs | `~/.local/state/sai-challenger-ui/jobs/<run>.json`, and their console output in `<run>.log` |
| Reports, test logs and pcaps | `tests/poc/reports/` in your checkout |
| Gap kinds, gate rules, target facts | `~/.config/sai-challenger-ui/` |
