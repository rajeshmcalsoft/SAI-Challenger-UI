# Run Page

**In short:** one finished run. The list of tests is on the left and the chosen test is on the right. The tabs
group the run in five ways: Results, Causes, Gates, Test logs and Console. **Charts** shows trends. **Rerun** and
**Export** are in the header.

![Run page](images/run-page.png)

## The header

| Part | What it shows |
|---|---|
| `Run on <target> · <run ID>` | Click the copy icon to copy the run ID. |
| Headline | For example `1 test fails` |
| Line under it | Start time and duration, **CLI run** or **UI run**, the testbed. Hover over **?** for the report file, the container, the test counts (PoC and upstream) and the earlier run it's compared with. |
| Ring | Pass out of the tests that ran |
| **Results / Charts** | Switches between the test list and the [charts](#charts) |
| **Gate passed** / **Gate failed · N of M** | The [gate](Gaps-and-Gates.md#gates). Hover with the mouse to see which rules failed, or open the **Gates** tab. |
| **Rerun** | Opens the [run sheet](Starting-a-Run.md) with: *Failed only*, *Everything that needs attention*, *The same N tests*, or *Full PoC suite*, on this target |
| Compare icon | Opens [Compare](Compare.md) |
| **Export** | Reports and files: see [Exports](Exports.md) |

![Rerun menu](images/run-rerun-menu.png)

A run started from the UI has one more line: `Started by <name> from the UI`, the commit and branch,
`+ uncommitted changes in N files` if any, traffic and MLD settings, and `Run X of N` for repeats. A run with
**Retry failures** shows a banner linking each attempt.

## Results tab

| Part | Use |
|---|---|
| **Total**, **New tests**, counts per result | Click a count to show only that result. |
| Result strip | Click a cell to open that test. |
| `Against earlier runs on <target>:` | Chips such as `1 regressed`, `9 fixed`. Click one to show only those tests. See [marks](Reading-Results.md#marks-what-changed-since-earlier-runs). |
| Search | Title, test ID or message. Press **/** to jump to it. |
| **Retried**, **Flaky**, **Transition**, **Cause**, **Gap kind** | More filters. Retried, Cause and Gap kind appear only when the run has something for them (retried tests, causes, gaps with a recorded kind). |
| **Group** | Result (default), Track or File |
| **Sort** | Order run (default), Status, Duration or Name |
| Status chips | Total, Fail, Error, Gap now passes, Expected gap, Skipped, Pass. **Clear filters** resets everything. |

**The list.** Groups have a bar that counts their results. Pass and Skipped groups start closed, and the others
start open. Skipped tests are grouped by their reason. Each row shows the result icon, the test's
position in the run, its title, why it didn't pass (or its ID), its marks and its time.

Upstream tests (tests from outside `tests/poc`) are hidden unless you search.

## Choosing a test

- Click a row. In split view, the page opens on the first test that needs attention (or else the first expected
  gap) by itself.
- **j** and **k** move to the next and previous test. **↑** and **↓** in the test pane do the same.
- **Layout** (top right): split (list and test side by side) or full (one at a time, with **Back to the list**).
  The browser remembers your choice, and your Group and Sort choices.
- The page address keeps the chosen test and tab, so you can bookmark or share it:

  | Address part | Opens |
  |---|---|
  | `/runs/<run ID>` | the run |
  | `?tab=causes`, `gates`, `testlogs` or `console` | that tab |
  | `?view=charts` | the charts |
  | `?t=<test ID>` | that test, for example `t=test_poc_l2::test_poc_l2_vlan_duplicate_rejected` |
  | `&dt=log`, `history` or `targets` | that tab of the test |

What the test pane shows: [Test Details](Test-Details.md).

## Causes tab

Failures, errors and expected gaps, grouped by why they happened, in two families:

- **Target behaviour**: Fail, Expected gap, Gap now passes
- **Test or setup problems**: Setup error, Cleanup error

Within a family, tests are grouped by cause, in this order of preference: a known signature from `hints.toml`, the
SAI status the message names, a packet that did or didn't arrive, else the message itself.

![Causes tab](images/run-causes.png)

## Gates tab

The rules this run should meet to count as conforming, each with its actual and wanted value. Under a failed rule,
click a test to open it. The UI checks the rules itself, and they don't change what `run_poc.sh` returns. To
change them, see [Gaps and Gates](Gaps-and-Gates.md#gates).

![Gates tab](images/run-gates.png)

## Test logs tab

`run_poc.sh` writes one plain-text log per test into a folder next to the report. This tab lists that folder:

| File | What it is |
|---|---|
| **Index** | One line per test: number, result, time, name. Click a line to open that test's log. |
| **SAI calls** (`.rec`) | Every SAI call of the run, in sairedis.rec grammar |
| **Raw events** (`.events.jsonl`) | The events every log is made from |

Each file has **Open** and **Download**. Traffic tests also have a pcap.

![Test logs tab](images/run-testlogs.png)

If the tab says *This run has no test logs*, the run is older than 26 Nov 2026 or ran with `-p no:poc_testlog`.
Use **Rerun the same N tests** to get a run with logs.

## Console tab

Only for runs started from the UI: what `run_poc.sh` printed, searchable, with **Open as text**.

![Console tab](images/run-console.png)

## Charts

Click **Charts** in the header, or **Charts** on a target card.

| Chart | Shows |
|---|---|
| Current status | This run's ring and counts |
| Status dynamics | Results of the last runs on this target (up to 20) |
| Status transitions | Fixed against regressed or new error, each run against the one before |
| Stability by track | Share of tests with the same result in the last 10 runs |
| Run time | How long each run on this target took |
| Test durations | How many tests took how long in this run (skipped left out) |

![Charts](images/run-charts.png)

Next: [Test Details](Test-Details.md).
