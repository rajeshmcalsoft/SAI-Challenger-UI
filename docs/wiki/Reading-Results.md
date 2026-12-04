# Reading Results

**In short:** every test ends with one of seven results. Four of them need attention: Fail, Setup error,
Cleanup error and Gap now passes. Percentages count Pass out of the tests that ran. Skipped tests are left out, and
an expected gap is never counted as a pass.

## The seven results

| Result | Icon | Colour | What it means | What to do |
|---|---|---|---|---|
| **Pass** | ✓ | green | The target did what the SAI spec says. | Nothing. |
| **Fail** | ✕ | red | The target did not do what the spec says, and its profile records no expected gap for this test. | If the target is at fault, add an expected gap to its profile. If the test is wrong, fix the test. Expected results follow the spec, never a target. |
| **Setup error** | ! | yellow | The test couldn't get going: a fixture or its setup raised an error before the check ran. It says nothing about the target. | Fix the cause and rerun. |
| **Cleanup error** | ! | yellow | The check finished, but its cleanup failed. Objects may be left on the switch, so the next run can fail with "already exists". | A container restart clears them. The containers are shared, so ask the testbed admin. |
| **Gap now passes** | ↑ | purple | The test is recorded as an expected gap, but it passed (pytest's strict XPASS). The target was fixed, or the gap is wrong. | Remove the gap from the profile, so the test counts as a pass again. |
| **Expected gap** | ◆ | blue | A known deviation from the SAI spec, recorded in the target's profile (`tests/poc/targets/<target>.json`) as a strict xfail. It failed as recorded. | Nothing. Optionally record its kind: see [Gaps and Gates](Gaps-and-Gates.md). |
| **Skipped** | – | grey | Not run, on purpose. The reason is always shown. Traffic tests skip on targets that don't forward packets. Scenario steps skip when a step they need did not pass. | Read the reason. |

**Needs attention** always means Fail, Setup error, Cleanup error or Gap now passes.

## How a run is summed up

- **Headline:** for example `1 test fails · 1 setup error`, `Pass except 4 expected gaps`, or `Pass`.
- **Run status:** the worst result in the run. If nothing needs attention, it's Expected gap when the run has
  any, else Pass.
- **Donut (ring):** the percentage is Pass ÷ tests that ran. A run with 64 passed and 29 skipped shows **100%**.
  A run with 83 passed, 9 expected gaps and 1 setup error shows **89%**.
- **Result strip:** one cell per test, in suite order. Hover over a cell to see the test. On the
  [Run Page](Run-Page.md) you can click a cell to open that test, and letters under the strip mark where each track
  starts: A = L2 & VLANs, B = L3 routing, C = ACL and Counters, F = Framework.

## Marks: what changed since earlier runs

Marks compare a test with **the last run on the same target that ran it**.

| Mark | Meaning |
|---|---|
| **Regressed** | Fail now, and not Fail last time. |
| **New error** | A setup or cleanup error now, and not before. |
| **Fixed** | Pass now, after a fail, error or expected gap. |
| **New** | The first time this test ran on this target. |
| **Flaky** | Its outcome changed at least twice in its last results on this target. |
| **Retried** | It was run again by **Retry failures**. Hover to see each attempt. A test that passes only on a retry may be unstable. Don't treat it as fixed. |

A test's header can also say, for example, **Pass for 6 runs**: the same result since the date shown on hover.

## Labels you'll see on tests

| Label | Values |
|---|---|
| **Track** | A · L2 & VLANs, B · L3 routing, C · ACL, C · Counters, Framework (tests of the PoC's own helpers). Short forms: L2, L3, ACL, Counters, Framework. |
| **Level** | **L1**: checks the control plane only. **L2 traffic**: sends packets, and needs traffic turned on and a target that forwards packets. |
| **Kind** | **positive**, or **negative**: checks that bad input is refused. |
| **Variants** | A parametrised test runs once per value, for example `[0]`, `[4095]`, `[4096]`. Each variant has its own result. |
| **Scenario step** | Some tests are steps of one scenario. A step can need earlier steps. In lists, a scenario is shown as one group with its steps inside. |

Next: [Targets](Targets.md).
