# Targets

**In short:** one card per target profile in `tests/poc/targets/`. Each card shows whether the target can take a
run now, and the result of its newest run. This is the page the UI opens on. It refreshes itself every 5 seconds.

![Targets page](images/targets.png)

## A target card, top to bottom

| Part | What it shows |
|---|---|
| Top line | `Reference · forwards packets · L1 + L2`, `Reference · no dataplane · L1 only`, or `dataplane not known` |
| Name | Click it to open the newest run. |
| State pill | Whether the target can run now: see the table below. While your UI run is going, click the pill to open it. |
| Date | When the newest run started, or **Never run**. |
| Result | Pass, Pass except gaps, or the worst result, then the run time and the headline (click it to open the run). |
| Icon row | Tests in the newest run · runs in the reports folder · expected gaps in the profile · ports in the profile · the gate result (hover to see failing rules). |
| Ring, counts and strip | The newest run, as explained in [Reading Results](Reading-Results.md). |
| Last N PoC runs | Up to 12 small bars, one per run, oldest on the left. Click a bar to open that run. |
| Bottom line | Testbed · container name, then **Charts** (opens the newest run's charts), **History** (opens the [Runs](Runs.md) page for all targets) and the **Run** button. |

> The card always shows the **newest** run, even a small one. After a 3-test run, the card shows those 3 tests.
> To see full-suite results on the card, the newest run must be a full-suite run.

## The state pill

| Text | Meaning | Can you run? |
|---|---|---|
| **Ready** | The container is running and nobody holds the target's lock. | Yes |
| **Busy: \<name\>'s CLI run since HH:MM** | Someone's `run_poc.sh` holds the lock. This includes runs a teammate started from their own UI. | Yes, your run queues |
| **Busy: your CLI run since HH:MM** | Your own `run_poc.sh`, started from a terminal, holds the lock. | Yes, your run queues |
| **Running: your UI run · X of Y** | A run you started from this UI. Click the pill to watch it. | Yes, your run queues |
| **Busy: your UI run on \<target\> (same lock)** | Your UI run on another target that shares this lock. | Yes, your run queues |
| `… · N waiting` / `… · N queued in the UI` | Added when other runs wait for the same lock. | |
| **Container stopped (ask the testbed admin)** | The container exists but isn't running. | No |
| **No container (ask the testbed admin)** | No container with the expected name. | No |
| **Can't reach Docker** | `docker ps` failed. A banner at the top shows its error. | No |

## The Run button

- It reads **Run** when the target has a run, **Run full suite** when it has never run, and **Queue** when it's
  busy.
- It opens the [run sheet](Starting-a-Run.md), set to this target and the full suite. Nothing starts until you press
  the button at the bottom of the sheet.
- It's disabled when the target can't run (see the state pill), or when this UI can't start runs. Hover over
  it to see why.

## Target details

Hover over the **?** in a card's top-right corner.

![Target details](images/target-details.png)

| Row | Meaning |
|---|---|
| Profile | The profile file, for example `tests/poc/targets/saivpp.json` |
| Testbed | The testbed the profile names |
| Container | Container name and Docker status, for example `Up 6 weeks` |
| Lock | The lock file, and `free`, `not created yet`, or `held by <name> (pid N)`, plus how many wait |
| Ports | The ports in the profile |
| Traffic filters | For example `mld`, or `none` |
| Expected gaps | How many the profile records, and how many are out of scope when there are any |
| Forwards packets | yes / no / not known, and where that comes from |
| History | Runs of this target in the reports folder |

A card also shows a warning if its profile can't be read, or if a name is listed twice in the profile.

## The rest of the page

- **VM: X of Y GB free** (top right): free memory on the VM. Below 1.5 GB it adds **Low memory: starting
  another container may fail**.
- **Add libSAI** card: a placeholder for a later phase. It does nothing yet.
- **Results and what they mean**: the result legend. See [Reading Results](Reading-Results.md).

Next: [Starting a Run](Starting-a-Run.md).
