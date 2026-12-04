# Gaps and Gates

**In short:** expected gaps live in the target profiles, and the UI never edits them. In the UI you can record
what *kind* of gap each one is. The gate is a set of rules every run is checked against. Both are kept in the UI's
own config folder, `~/.config/sai-challenger-ui/`, so only your own UI sees them.

## Expected gaps

- An expected gap is a test the target is known to fail. It's recorded in `tests/poc/targets/<target>.json`
  under `expected_gaps` (pattern → reason) and runs as a strict xfail.
- It shows as **Expected gap** (blue ◆). If it starts passing, it shows as **Gap now passes** (purple ↑), and the
  gap should be removed from the profile.
- To add, change or remove a gap, edit the profile in your checkout. The UI only reads it. A run picks up the
  profile as it is when the run starts.

## Gap kinds

Each expected gap can have a kind:

| Kind | Meaning | Extra fields |
|---|---|---|
| **Limitation** (the default) | The target can't or won't do this. Not expected to change. | none |
| **Known bug** | A known bug in the target, tracked somewhere | a link (optional, `http://` or `https://`) |
| **Temporary** | Expected to be fixed by a date | a link (optional) and a review-by date. After that date it shows as **Temporary · overdue since …** |

Until you set a kind, a gap shows **Limitation (default)**.

**To set a kind:**

1. Open the gap in either place:
   - a run: click an Expected gap test, then **Change kind** in its result block, or
   - [Compare](Compare.md) › **Gaps**: **Edit** beside the target.
2. Choose the kind, and fill in the link and date if you want them.
3. Click **Save**. **Cancel** discards the change.

![Changing a gap's kind](images/gap-kind-form.png)

- The kind is saved per target and pattern in `~/.config/sai-challenger-ui/gap_notes.json`, not in the profile.
- **Change kind** and **Edit** appear only when the UI runs in local mode (the default).
- On the [Run Page](Run-Page.md), the **Gap kind** filter shows Limitation, Known bug, Temporary or Overdue for review.
  In the list, a bug or hourglass icon marks Known bug and Temporary gaps.

## Gates

A gate is a list of rules a run should meet to count as conforming. The UI checks every run against it. It doesn't
change what `run_poc.sh` returns.

You see the gate on each target card (`Gate passed` / `Gate: N of M rules fail`), in the run header, and in full on
the run's **Gates** tab.

### The default rules

| Rule | Passes when |
|---|---|
| No test fails | at most 0 Fail |
| No expected gap passes (stale gaps removed) | at most 0 Gap now passes |
| No setup or cleanup errors | at most 0 Setup error or Cleanup error |
| The full PoC suite ran | every test in the suite ran |
| Every expected gap is recorded in the profile | no test was an expected gap without a profile entry |
| No test takes longer than 120 s | the longest test took 120 s or less |

> Any run that isn't a full-suite run fails **The full PoC suite ran**. A 3-test run therefore shows
> `Gate failed · 1 of 6` even when all 3 tests pass.

### Your own rules

Create `~/.config/sai-challenger-ui/gates.toml`. It **replaces** the default rules. Each rule needs an `id` and a
`type`. The `title` is what the UI shows.

| `type` | Settings | Passes when |
|---|---|---|
| `max_results` | `results` (any of `fail`, `setup_error`, `cleanup_error`, `gap_passes`, `expected_gap`, `skipped`, `pass`), `max` | at most `max` tests have those results |
| `full_suite` | none | every test in the suite ran |
| `all_tracks` | none | L2, L3, ACL and Counters each had at least one test in the run |
| `gaps_in_profile` | none | every expected gap is in the profile |
| `max_test_seconds` | `max` (default 120) | no test took longer than `max` seconds |
| `min_pass_rate` | `min` (default 0.9) | Pass ÷ tests that ran is at least `min` |

Example:

```toml
[[rule]]
id = "no-fail"
type = "max_results"
results = ["fail"]
max = 0
title = "No test fails"

[[rule]]
id = "pass-rate"
type = "min_pass_rate"
min = 0.95
title = "At least 95% pass"
```

The file is read again on every page load, so reload the page to see a change. If the file can't be read, or has
no usable rules, the UI uses the defaults, and the Gates tab says why.

Next: [Exports](Exports.md).
