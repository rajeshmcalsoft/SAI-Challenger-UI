# Exports

**In short:** the **Export** menu on a [Run Page](Run-Page.md) gives a one-file HTML report, a Markdown summary, and
the files `run_poc.sh` wrote. Gap tables and single logs have their own buttons.

![Export menu](images/run-export-menu.png)

## The Export menu

| Item | What you get |
|---|---|
| **Conformance report (one HTML file)** | Opens the report in a new tab. It's one self-contained file in the light theme: the result and ring, the gate, what needs attention, causes, the last runs on the target, and every test. |
| **Download the conformance report** | The same file, saved to your computer |
| **Copy the summary (Markdown)** | Copies a text summary of the run (needs attention, causes, expected gaps, skipped tests by reason), ready to paste into Claude Code or a review. The button shows **Copied**, or **Copy blocked: open it instead** if the browser blocks the clipboard. |
| **Open the summary** | The same summary, in a new tab |
| **pytest HTML report** | The HTML report `run_poc.sh` wrote, when there is one |
| **JUnit XML** | The report the UI reads all results from |
| **Test logs: the index** | The run's index of test logs (when the run has logs) |
| **Every SAI call (.rec)** | All SAI calls of the run (when the run has logs) |
| **Console output** | What `run_poc.sh` printed (UI runs only) |

## Other places to copy or download

| Where | Button |
|---|---|
| Run page header | Copy icon beside the run ID |
| Test pane header | Copy icon beside the full test ID |
| A failed test's result block | **Copy the message** icon |
| Log tab | Copy the whole log, **Open as text**, **Download the log**, **Download the pcap** |
| Test logs tab | **Open** / **Download** for the index, the `.rec` file and the raw events |
| Run sheet | **Copy** beside each `run_poc.sh` line, under **Show command** |
| Compare › Gaps | **Copy as RUNBOOK table** |

> Exports contain test names, target names, file paths and results from your checkout. Check them before you share
> them outside your team.

Next: [Troubleshooting](Troubleshooting.md).
