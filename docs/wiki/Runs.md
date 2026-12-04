# Runs

**In short:** every run in your checkout, newest first, grouped by day. Runs started from a terminal appear here
too, with no import step. Click a row to open the run. The list refreshes itself every 10 seconds.

![Runs page](images/runs.png)

## What counts as a run

Every `<target>-<stamp>.xml` report in `tests/poc/reports/` of your checkout. The run ID is that file's name, for
example `saivpp-1202-091121`: the target, then the month and day, then the hour, minute and second it started.

Nothing on this page is ever deleted. Reports are evidence.

The rows don't show the run ID. To open a run by its ID, go to `http://127.0.0.1:<port>/runs/<run ID>`, for
example `/runs/saivpp-1202-091121`.

## Filters

- **All targets** or one target. The list has every target name that has a report, so it can include an old or
  test profile that no longer has a card on [Targets](Targets.md).
- **Needs attention**: only runs with a Fail, Setup error, Cleanup error or Gap now passes.
- On the right: `N matching runs · M in all`.

The first 30 runs are listed. **Show 50 more** at the bottom loads more.

## A row

| Column | Meaning |
|---|---|
| Icon | The run's worst result |
| Time | When it started, in your browser's time zone |
| Target | |
| What | The tracks it covered and the number of tests, for example `L2 · 3 tests` |
| Result | The headline, and the result strip |
| Origin | **UI**: started from this UI. **CLI**: any other `run_poc.sh` run. |
| Duration | |

The bar beside each day counts that day's runs by their worst result.

## Running and queued

While runs started from this UI are running or queued, they're listed first under **Running and queued**,
with their progress. Click one to open its live page.

Next: [Run Page](Run-Page.md).
