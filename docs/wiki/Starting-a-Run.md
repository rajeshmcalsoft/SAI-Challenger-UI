# Starting a Run

**In short:** open the run sheet, choose where and what, check the line at the bottom, then press the button.
The UI runs `scripts/poc/run_poc.sh` for each target, exactly as you would from a terminal. A run that has started
can't be stopped from the UI.

> The testbed is shared. A run takes the target's lock for as long as it runs, and other people's runs wait
> behind it.

## Opening the run sheet

| From | Button | The sheet opens with |
|---|---|---|
| [Targets](Targets.md) card | **Run** / **Queue** / **Run full suite** | that target, Full PoC suite |
| [Run Page](Run-Page.md) | **Rerun** menu: *Failed only*, *Everything that needs attention*, *The same N tests*, *Full PoC suite* | that target, those tests |
| A test, in a run | **Rerun this test…** | that target, that test |
| [Tests](Tests.md) page | **Run this test…** | the first target that can run, that test |

Nothing starts until you press the button at the bottom of the sheet. Press **Esc**, click outside the sheet, or
click **✕** to close it.

![Run sheet](images/run-sheet.png)

## The choices

### Where

Click the target chips to choose one or more targets. Each target gets its own run, on its own lock.

- A greyed-out chip can't run, and says why, for example `Container stopped`.
- `busy: will queue` means the run waits for the lock. See [Queues and locks](#queues-and-locks).

### What

| Option | Runs |
|---|---|
| **Full PoC suite** | Every test in `tests/poc`. |
| **Tracks** | The tracks you pick: L2 & VLANs (picked at first), L3 routing, ACL, Counters. Click a track to add or remove it. Uses `pytest -m` with the track markers. |
| **Last run's failures** | The tests that need attention in the newest run on each chosen target (Fail, Setup error, Cleanup error, Gap now passes). The count per target is shown beside it. Tests renamed since then are dropped. |
| **Pick tests…** | The tests you tick. See below. |
| **Upstream baseline** | Not available yet. |

**Pick tests…** shows the suite as Track › file › test, with a search box. Tick a track or a file to tick all its
tests. Badges show `traffic`, `N ports` (more than 2) and `×N` (variants). The icons on the right are the test's
latest result on each chosen target.

![Picking tests, with Show command open](images/run-sheet-pick.png)

Two rules always apply:

- Tests run in file order, whatever order you picked them in.
- If you pick a scenario step that needs earlier steps, those steps are added, and a line says which.

### Traffic

- A checkbox labelled **On** (it reads **Off** when cleared) appears only when a chosen target forwards packets
  (today, saivpp). It's ticked at first. On adds `--traffic`.
- Traffic tests on targets that don't forward packets are skipped. The sheet says so, for example
  `saivs doesn't forward packets: its 6 traffic tests will be skipped.`

### MLD filter

Shown only when traffic is on and traffic tests are chosen.

- **Profile: on/off** (the default): use what the profile says.
- **On** or **Off**: overrides it for this run (`--mld-filter on|off`). Off is for diagnosis: VPP's own MLD frames
  make traffic checks fail now and then.

### Repeat

- **1× / 2× / 3×**: run the same thing again, as separate runs, one after another. 2× shows whether results are
  stable. Traffic tests need 3× for the definition of done.
- **Retry failures: Off / 1× / 2× / 3×**: after the run, only the tests that got Fail, Setup error or Cleanup error
  run again, as a new run, up to this many times. Tests that pass on a retry are marked **Retried**.
- **Notify me when done**: a browser notification when the run ends. The browser asks for permission the first
  time.

## Before you press the button

The bottom of the sheet shows:

- **What will run:** for example `93 tests on saivpp · 8 expected gaps · about 2 min`. The expected-gap part is
  left out when there are none. The time is the sum of each test's time in its newest run on that target, plus
  about 15 seconds. Runs on different targets go side by
  side. Repeats go one after another.
- **Queue lines:** when a target is busy, which run it waits for.
- **Warnings** (⚠), and targets that won't run, with the reason.
- **Show command:** the exact `run_poc.sh` line for each target, with **Copy**. It works the same from a terminal
  in the checkout root. Expected gaps come from the profile when the run starts.

  How to read the line, for example
  `scripts/poc/run_poc.sh saivpp poc_<you>/test_poc_l2.py::test_poc_l2_vlan_member_readback --traffic`:
  the first argument is the target. Inside the container, your `tests/poc` folder is mounted as
  `tests/poc_<your user name>`. So the next arguments name what to run inside it: the whole folder (`poc_<you>`),
  a file, or single tests. Any options come last (`-m l2`, `--traffic`, `--mld-filter off`). Test logs show the
  same path, for example `FILE tests/poc_<you>/test_poc_l2.py:69`.

The button says what it will do, for example **Run 93 tests on saivpp**, **Run on 2 targets**, or **Queue …**.
Press it to start. The sheet closes and the live run page opens.

## Watching a live run

| Part | What it shows |
|---|---|
| Headline | **Queued**, **Starting…**, **Waiting for the lock**, **Running · X of Y · time**, **Finished · reading the report…**, **Ended without a report**, or **Not run** |
| Line under it | What runs, traffic on/off, MLD filter, who started it, the commit and branch, and **+ uncommitted changes** if files under `tests/poc` or `scripts/poc` were changed |
| Progress | A bar, the counts so far, the result strip, and the tests that are done (click one to see its message) |
| Still to run | The test running now, with its seconds so far, then the rest |
| **Command** | The `run_poc.sh` line |
| **Console** (at the bottom) | What `run_poc.sh` prints, as it prints it. Search it, or **Open as text**. The page remembers whether you left it open. |

When `run_poc.sh` has written its report, the page turns into the finished [Run Page](Run-Page.md) by itself.

While runs are active, the top bar shows **◷ N running · M queued**. When a run you watched ends, a note appears at
the bottom of the page for 12 seconds: `<target> finished: <headline>`, with **Open**.

## Queues and locks

- Every target has a lock, and each lock has its own queue. A UI run starts when no other UI run uses the lock and
  nobody else holds it. `run_poc.sh` still takes the lock itself.
- While the lock is taken, a banner says why, for example `Waiting for saivpp: <name>'s run holds the lock (since
  HH:MM). Your run starts …`, or how many UI runs are ahead.
- A queued run that hasn't started can be removed: **Take off the queue**. It ends as **Not run**.
- **A started run can't be stopped from the UI.** The **Cancel** button is disabled. The run carries on even if you
  close the page or stop the UI.
- If the UI stops and starts again, a running run is picked up again. A queued run is dropped with the note
  `The UI server stopped before this run started. Nothing was run.`

## Running from a terminal instead

Copy the line from **Show command** and run it from the checkout root. The run appears on the [Runs](Runs.md) page
as a **CLI** run. It has everything a UI run has, except the Console tab and the line saying who started it.

Next: [Runs](Runs.md).
