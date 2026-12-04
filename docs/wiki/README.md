# SAI Conformance UI

**In short:** a web page that shows your SAI-Challenger PoC runs and starts new ones through
`scripts/poc/run_poc.sh`. It reads your own SAI-Challenger checkout. It never changes your tests or target profiles.

![The Targets page](images/targets.png)

## What you can do with it

| I want to… | Go to |
|---|---|
| Install the UI and open it | [Install and Start](Install-and-Start.md) |
| Understand Pass, Fail, Expected gap and the other results | [Reading Results](Reading-Results.md) |
| See whether a target is ready, busy or stopped | [Targets](Targets.md) |
| Run the full suite, some tracks, the last failures or picked tests | [Starting a Run](Starting-a-Run.md) |
| Find a run, from the UI or from a terminal | [Runs](Runs.md) |
| See why a test failed: message, log, packets, history | [Run Page](Run-Page.md) and [Test Details](Test-Details.md) |
| See where targets disagree, and list the expected gaps | [Compare](Compare.md) |
| Browse the test suite and each target's latest result | [Tests](Tests.md) |
| Mark a gap as a known bug, or change the gate rules | [Gaps and Gates](Gaps-and-Gates.md) |
| Save a report or a summary of a run | [Exports](Exports.md) |
| Fix something that doesn't work | [Troubleshooting](Troubleshooting.md) |
| Look up a word | [FAQ and Glossary](FAQ-and-Glossary.md) |

## The top bar

| Item | What it does |
|---|---|
| **SAI Conformance** (logo) | Opens Targets. |
| **Targets · Runs · Compare · Tests** | The four pages. |
| **◷ N running · M queued** | Shown only while runs you started from the UI are running or queued. Click it for the list. |
| **⌘K** | Does nothing yet. A command palette comes later. |
| **Sun / moon button** | Switches between the dark theme (the default) and the light theme. This browser remembers your choice. |

Every **?** icon shows help text. Hover over it, or move to it with the Tab key. Clicking it does nothing.

The footer shows the checkout the UI reads, for example `reads /home/<you>/SAI-Challenger`.

## What it does not do

- It can't stop a run that has started. The **Cancel** button is disabled.
- It doesn't start, stop or restart containers. It only reads their state from Docker.
- It doesn't change test code or target profiles (`tests/poc/targets/*.json`). Gap kinds and gate rules are kept
  in the UI's own config folder.
- It doesn't run tests any other way than `run_poc.sh`. **Show command** in the run sheet prints the exact line,
  and it works the same from a terminal.

## What it reads and writes

| Reads | Writes |
|---|---|
| `tests/poc/test_*.py`: the test suite | Nothing in your checkout. Only `run_poc.sh`, when the UI starts it, writes its usual report files to `tests/poc/reports/`. |
| `tests/poc/targets/*.json`: the target profiles | `~/.local/state/sai-challenger-ui/`: records and console output of the runs it starts, and the server log |
| `tests/poc/reports/`: every report, test log and pcap | `~/.config/sai-challenger-ui/`: gap kinds (`gap_notes.json`), and the optional `gates.toml` and `target_facts.toml` |
| Docker (`docker ps -a`), the target locks in `/opt/sai-poc/locks`, free memory | |

## More

- How the UI works inside, and why it was built this way:
  [docs/HOW_THE_UI_WORKS.md](../HOW_THE_UI_WORKS.md)
