# Test Details

**In short:** the right side of a run shows one test in that run. **Overview** says what went wrong and what the
test checks. **Log** is the test's own log, with its packets. **History** shows earlier runs of the test, and
**Targets** shows how it did on each target.

## The header

| Part | Use |
|---|---|
| Copy icon and full ID | Copies `file::class::test`, for example `test_poc_l2::test_poc_l2_vlan_duplicate_rejected` |
| **↑ / ↓** and `N/M` | Previous and next test in the list (keys **k** and **j**) |
| Title | The readable name |
| Meta line | Result, track, level · kind, time, `<Result> for N runs`, marks |
| **Rerun this test…** | Opens the [run sheet](Starting-a-Run.md) with this test on this target |

## Overview tab

![An expected gap](images/test-gap.png)

**The result block** (not shown for Pass):

- **Fail, Setup error, Cleanup error:** the first line of the error, the full message, and a copy button. Under it,
  **From the test log**: the failure block of the log (where it failed, what it got, and the last SAI call that
  failed, when there is one). Buttons:
  - **Show difference**: expected against actual. Shown only when both values can be read from the message.
  - **Open the test log**: switches to the Log tab.
  - **Show the full text pytest wrote**
- **Expected gap:** `Expected gap: recorded in <target>.json`, the reason, the pattern that matched, and the gap's
  kind with **Change kind** (see [Gaps and Gates](Gaps-and-Gates.md)). Then **From the test log**, and the
  **Show difference** and **Open the test log** buttons, as for a failure.
  If no profile entry matches, the title still reads `recorded in <target>.json`, but a warning under it says
  `Not in the current <target>.json: xfail was called inside the test.` The test marked itself as a gap. Gaps
  belong in the profile.
- **Gap now passes:** the reason and pattern it was recorded with.
- **Skipped:** the reason.

**Below the block:**

| Section | What it shows |
|---|---|
| **Hint** | A known cause and what to do, from `hints.toml`, for example `poc_ports is a factory: call poc_ports(n), not poc_ports[0].` Its button is disabled for now. |
| **Retries** | Each attempt's result, with **Open run** |
| **What it checks** | The test's description, from its docstring |
| **Labels** | Track, Level, Kind, Markers, File, Target, Run, and Gap pattern or Parameter where they apply |
| **Scenario steps** | For a step of a scenario: every step's result and what it needs. Click a failed step to see its message, or **Open** to open it. |
| **Where** | The file and line, and the source around it **as it is now** (not as it was when the run happened) |

### Show difference

![Comparison](images/diff-modal.png)

- **Unified** or **Side by side**.
- Compare by **chars**, **words** or **lines**.
- Expected is the SAI spec. Actual is what the target gave.
- The expand icon makes it full screen. **Esc** closes it.

## Log tab

The test's log as `run_poc.sh` wrote it. The text is never changed. Only result words are coloured. For a traffic
test, the [Packets](#packets-traffic-tests) table comes first, above the log.

![A test log](images/run-log.png)

| Control | Use |
|---|---|
| **Find in this log** | **Enter** for the next match, **Shift+Enter** for the previous one. Shows `3 of 12`. |
| **Sections / Whole file** | Sections folds the log at its own headings. Whole file shows it top to bottom. Remembered. |
| Copy icon | Copies the whole log |
| **Expand all / Collapse all** | Opens or closes every section |
| **Wrap long lines** | On by default. Remembered. |
| **Open as text**, **Download the log**, **Download the pcap** | The raw files |

**The sections** (in Sections view): the header (`TEST`, `FILE`, `RUN`, `RESULT`, `MARKERS` and the description),
then **FAILED** / **EXPECTED GAP** / **SKIPPED** / … when the test didn't pass, **TEST BED** (closed),
**SETUP** (closed), **TEST BODY** (Configure, Send and check, Undo), **CLEANUP**, and **CHECKS**. Each section line
shows a short summary on the right.

If there's no log: *run_poc.sh wrote no log for this test in this run (a collection error leaves none)*, or the
whole run has none (older than 26 Nov 2026, or run with `-p no:poc_testlog`).

### Packets (traffic tests)

![Packets](images/run-packets.png)

- One row per frame, in the order the sniffer saved them: number, time, bytes, source → destination MAC, VLAN
  tag (or `untagged`), Ethertype and a summary.
- Click a row to see the frame's bytes.
- **Hide MLD frames** is on by default when the pcap has MLD frames.
- There is no port column. The pcap is a classic pcap, which doesn't record the port. The log's *Send and check*
  lines name the ports.
- If the pcap can't be read, download it and open it in Wireshark.

## History tab

The pass rate of this test on this target (`passed X of Y`, skipped left out, an expected gap isn't a pass), a strip
of its results, and one row per run with its message and time. Click a date to open that run.

## Targets tab

This test's result on each target, from the newest run on that target that ran this test, with the message or gap
reason. Click the arrow to open it there. `never ran this test` means no run on that target has it.

## During a live run

A test that has finished shows only its message. Everything else appears when the run ends and the report is read.

Next: [Compare](Compare.md).
