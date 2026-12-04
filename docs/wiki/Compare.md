# Compare

**In short:** where do the targets disagree, and which gaps exist? **Matrix** puts the targets side by side.
**Run diff** compares saivs with saivs-thrift. **Gaps** lists every expected gap.

> Compare uses the **newest** run of each target that ran PoC tests, even a small one. If a target's newest run
> had 3 tests, every other row shows `not run` for that target. To compare whole suites, run the full suite on
> each target first.

## Matrix tab

![Matrix](images/compare-matrix.png)

**Pass rate by track** (top): one cell per track and target, showing Pass out of the tests that ran. The redder
the cell, the bigger the share that didn't pass. Hover over a cell for the counts. `not run` means the newest run
didn't include that track.

**Needs attention**: for each target, what to act on, or `nothing to act on`.

**The matrix:**

- One column per target. Under the name is the run's date and time stamp, for example `1202-091037` (the run ID
  without the target). Click it to open the run.
- One row per test. A step scenario is one row, and its cell says which step failed first.
- **Rows that differ** (the default) shows only rows whose results differ between targets, or that changed in a
  target's recent runs. **All rows** shows everything.
- Hover over a cell for its result, reason or message, gap pattern, recent results (newest first), time and run.
- A hollow circle means the test wasn't in that run.

**Notes** (right column):

| Note | Meaning |
|---|---|
| **New gap** | It fails, and the target's profile records no expected gap for it. |
| **Stale gap** | It's recorded as an expected gap, but it passed. Remove the gap. |
| **Gap not applied** | A gap is recorded, but the test still reports Fail, for example because the pattern doesn't match. |
| **Changed in recent runs** | Different results in the last three runs on that target. It may be flaky, or the test or the target changed. |

## Run diff tab

![Run diff](images/compare-diff.png)

- **A** is the newest saivs run and **B** is the newest saivs-thrift run. The page has no way to choose other
  runs.
- Both targets run libsaivs, so a difference comes from the thrift path, not the library.
- The line under the title gives both run IDs (click to open them), how many tests are in both, and how many are
  in only one.
- The differences are listed under: New failures, Fixed, Gap now passes, New expected gaps, Gaps removed, Became
  skipped, No longer skipped. Each line shows the result in A → B and the message.

To compare two other runs, ask the server directly. It answers in JSON:
`http://127.0.0.1:<port>/api/compare/diff?a=<run ID>&b=<run ID>`.

## Gaps tab

![Gaps](images/compare-gaps.png)

Every expected gap in every profile:

| Column | Shows |
|---|---|
| Gap (profile reason) | The reason text from each profile, the SAI statuses returned, and warnings (⚠) |
| Test or pattern | The pattern from the profile |
| Targets · latest status · kind | For each target that records it: its status in that target's newest run (see below), and its kind with **Edit** |

The status words:

| Status | Meaning in that target's newest run |
|---|---|
| **Still fails** | The tests the pattern matches were all Expected gap. |
| **Now passes** | At least one was Gap now passes, and the rest were Expected gap. Remove the gap. |
| **Not run in this run** | No test in that run matches the pattern. |
| **Recorded but reported as Fail** | They all reported Fail: the gap wasn't applied. |
| **Mixed results** | Any other mix, for example some matched tests got Pass. |

- **Copy as RUNBOOK table** copies a Markdown table with the columns Gap, Target, Test, What the target does,
  Expected and Evidence.
- **Not tested on these targets (out of scope)** lists the `scope_gaps` from the profiles, when there are any.
- To change a gap's kind (Limitation, Known bug, Temporary), see [Gaps and Gates](Gaps-and-Gates.md).

Next: [Tests](Tests.md).
