# FAQ and Glossary

## FAQ

**Do I need the UI to run tests?**
No. `scripts/poc/run_poc.sh` from a terminal works as before, and its runs appear in the UI as **CLI** runs.

**Does the UI change my checkout?**
No. Only `run_poc.sh`, when the UI starts it, writes its usual report files to `tests/poc/reports/`. The UI's own
files are in `~/.local/state/sai-challenger-ui/` and `~/.config/sai-challenger-ui/`.

**Can my teammates see my runs?**
No. Each person's UI reads the reports folder of their own checkout. The target locks are shared, so the state
pill shows a teammate's run as **Busy: \<name\>'s CLI run**, even when they started it from their own UI.

**Why does a run with no failures say Gate failed?**
A run that isn't the full suite fails the rule **The full PoC suite ran**. Hover over the gate to see which rule
failed.

**Why is an Expected gap not counted as a pass?**
The target still doesn't do what the SAI spec says. The gap only records that this is known.

**Why does saivs show 100% when 29 tests were skipped?**
Percentages count Pass out of the tests that ran. Skipped tests didn't run.

**Can I stop a run?**
Only before it starts: **Take off the queue**. A started run can't be stopped from the UI.

**Can I compare any two runs?**
Not from the page. **Run diff** always compares the newest saivs and saivs-thrift runs. The server answers for any
two runs in JSON: `http://127.0.0.1:<port>/api/compare/diff?a=<run ID>&b=<run ID>`.

**Can I link someone to a test?**
Yes, if they open the same UI. The page address keeps the run, the test and the tab. Teammates' UIs read their own
checkouts, so the run may not exist there.

**Which time zone are times in?**
Your browser's. The long form shows the zone, for example `2 December 2026 at 09:11 UTC`.

**What do ⌘K, Add libSAI and Upstream baseline do?**
Nothing yet. They're placeholders for later phases.

**Where do the hints come from?**
From `server/sai_challenger_ui/hints.toml` in this repo. Each hint is a pattern searched in the failure message,
with a one-line hint and a cause title.

**How do I switch to the light theme?**
Click the sun icon at the top right. This browser remembers the choice.

## Glossary

| Word | Meaning |
|---|---|
| **Target** | A switch, real or virtual, under test. Today: saivs, saivs-thrift and saivpp. |
| **Profile** | `tests/poc/targets/<target>.json`: the target's ports, testbed, lock, filters and expected gaps |
| **Testbed** | The testbed file a profile names, for example `saivpp_standalone` |
| **Container** | The Docker container `run_poc.sh` runs the tests in, for example `sc-vpp-saivpp-run` |
| **Lock** | A file in `/opt/sai-poc/locks` that `run_poc.sh` holds while it runs, so only one run uses a target at a time |
| **Run** | One `run_poc.sh` run on one target, with one JUnit report |
| **Run ID** | The report's name: `<target>-<MMDD>-<HHMMSS>`, for example `saivpp-1202-091121` |
| **UI run / CLI run** | Started from this UI / any other way |
| **Track** | A group of tests: A · L2 & VLANs, B · L3 routing, C · ACL, C · Counters, Framework |
| **Framework** | Tests of the PoC's own helpers, not of a target |
| **Upstream tests** | Tests from outside `tests/poc`. Expected gaps never apply to them. |
| **Level** | L1 (control plane only) or L2 traffic (sends packets) |
| **Kind** | positive, or negative (checks that bad input is refused) |
| **Variant** | One parameter value of a parametrised test, for example `[4095]` |
| **Scenario / step** | A test split into ordered steps. A step can need earlier steps. |
| **Expected gap** | A known deviation from the SAI spec, recorded in the profile as a strict xfail |
| **Gap pattern** | The test name, or name pattern, a gap is recorded under in the profile |
| **Gap kind** | Limitation, Known bug or Temporary. Kept by the UI, not in the profile. |
| **Strict xfail** | pytest's "expected to fail". If such a test passes, pytest reports it as a failure (XPASS). The UI calls this **Gap now passes**. |
| **Gate** | Rules a run should meet to count as conforming |
| **Cause** | Why a group of tests failed, worked out from the messages |
| **Hint** | A known failure signature with advice, from `hints.toml` |
| **Traffic** | `--traffic`: lets L2 traffic tests send packets. Only on targets that forward packets. |
| **MLD filter** | Makes the traffic checks skip MLD frames, which VPP sends on its own (to `33:33:…`). The profile's `traffic_filters` turns it on; the run sheet can override it. |
| **Test log** | One plain-text `.log` per test, written by `run_poc.sh` next to the report |
| **`.rec`** | Every SAI call of a run, in sairedis.rec grammar |
| **`.events.jsonl`** | The raw events the test logs are made from |
| **pcap** | The packets a traffic test captured |
| **Catalogue** | The test suite as the UI reads it from `tests/poc/test_*.py` and the files they import tests from |
