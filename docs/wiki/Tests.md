# Tests

**In short:** the whole test suite, read from `tests/poc/test_*.py` and the files they import tests from, with each target's latest result. Nothing runs
on this page, so no lock is taken. Pick a test to see what it checks, how it did on each target, and every log of
it.

![Tests page](images/tests.png)

## The list

- The count at the top is the number of test functions, for example `87`. On the right, `93 with variants` counts
  each parameter value separately.
- **Search** (press **/**) finds a test by title, ID, file or what it checks.
- **All tracks / L2 / L3 / ACL / Counters / Framework** narrows the list to one track.
- The list is a tree: Track › file › test. Click a track or a file to fold it. The bars count tests by their worst
  result on any target.
- Each test row shows its worst latest result, its title, tags (`traffic`, `negative`, `×3` for variants) and one
  icon per target (saivs, saivs-thrift, saivpp, in the order of the chips on the right). A hollow circle means the
  test wasn't in that target's newest run. A test with variants shows its worst variant.
- **j / k** move through the list. **Layout** (top right) switches between split and full view.

## A test

| Part | Shows |
|---|---|
| Header | Full ID with a copy icon, ↑ / ↓, the title, its worst latest result, level · kind |
| **Run this test…** | Opens the [run sheet](Starting-a-Run.md) with this test picked. The target is the first one that can run, so check **Where**. |

### Overview tab

- **What it checks**: the test's description.
- **Labels**: Track, File (with line), Class, Level, Kind, Markers, Needs (ports, traffic, variants, scenario step),
  Variants, Scenario.
- **Results by target**: for each target, the last 20 runs that ran this test (oldest first), `passed X of Y`, the gap
  reason if it has one, and **Open** links to the newest run (one per variant, up to 4).

### Logs tab

![Logs of a test](images/tests-logs.png)

- Every run of this test that has a log, on every target, newest first.
- Filter by target, and by variant when there are variants.
- Click a row to show its log below, with its packets for a traffic test. Click **Open run** to open that run on
  the test's Log tab.
- A note at the bottom says how many earlier runs have no log (before 26 Nov 2026, or run with
  `-p no:poc_testlog`).

Next: [Gaps and Gates](Gaps-and-Gates.md).
