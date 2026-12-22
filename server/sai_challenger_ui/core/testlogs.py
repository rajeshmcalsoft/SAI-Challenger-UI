"""The per-test logs run_poc.sh writes (SAI-Challenger PR #22, 26 Nov 2026), found and matched to tests. Read only.

Beside each <run>.xml the recorder (tests/poc/lib/testlog.py) and the renderer (testlog_render.py) leave:

  <run>/                one plain-text .log per test (<profile>-<mmdd-hhmm>_<NN>_<test>.log), a .pcap with the same
                        base name for traffic tests, and <profile>-<mmdd-hhmm>_index.log
  <run>.rec             every SAI call of the run, in sairedis.rec grammar
  <run>.events.jsonl    the raw events the files above are made from

A log is matched to its JUnit test by the TEST and FILE lines at its top (pytest name with parameters, and the
module), not by its file name. A test imported from another file is matched by its run position and name.
The UI shows the files exactly as written; only paths found by the scan are served.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

# Top-level headings the renderer writes (testlog_render.WHY_TITLE and render_one). The web app splits a log at these.
WHY_HEADINGS = ("FAILED", "EXPECTED GAP", "GAP NOW PASSES", "SKIPPED", "SETUP ERROR", "CLEANUP ERROR", "INTERRUPTED")
HEADINGS = (*WHY_HEADINGS, "TEST BED", "SETUP", "TEST BODY", "CLEANUP", "CHECKS")

MAX_TEXT = 4 * 2**20  # a test log is a few kB; more than this is cut, with the whole file one click away

_HEAD_RE = re.compile(r"^(TEST|FILE|RUN|RESULT)\s+(.*)$")
_RUN_N_RE = re.compile(r"\btest (\d+) of (\d+)\b")
_INDEX_ROW_RE = re.compile(r"^(\d+)\s")


@dataclass
class TestLog:
    path: Path
    name: str | None  # TEST line: the pytest item name, parameters included
    module: str | None  # from the FILE line: tests/poc_rajesh/test_poc_l2.py:68 -> test_poc_l2
    line: int | None
    number: int | None  # RUN line: "test N of M"
    result: str  # RESULT line, first words: "Pass", "Expected gap"
    size: int
    pcap: Path | None = None
    key: str | None = None  # junit.TestResult.key, when matched


@dataclass
class RunLogs:
    folder: Path
    index: Path | None
    rec: Path | None
    events: Path | None
    logs: list = field(default_factory=list)  # TestLog, in file-name order (the run order)
    by_key: dict = field(default_factory=dict)
    by_number: dict = field(default_factory=dict)

    @property
    def pcaps(self):
        return [x.pcap for x in self.logs if x.pcap]


def folder_of(run):
    return run.xml.with_suffix("")


def read_head(path, lines=6):
    """The first lines of a file, each cut at 4 kB (a PARAMS line can hold a whole scapy frame)."""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for _ in range(lines):
                ln = f.readline(4096)
                if not ln:
                    break
                out.append(ln.rstrip("\n"))
    except OSError:
        pass
    return out


def parse_head(path):
    head = {}
    for ln in read_head(path):
        m = _HEAD_RE.match(ln)
        if m and m.group(1) not in head:
            head[m.group(1)] = m.group(2).strip()
    module = line = number = None
    file_value = head.get("FILE", "")
    if ".py" in file_value:
        file_part, _, rest = file_value.partition(".py")
        module = file_part.rsplit("/", 1)[-1]
        line = int(rest[1:]) if rest.startswith(":") and rest[1:].isdigit() else None
    m = _RUN_N_RE.search(head.get("RUN", ""))
    if m:
        number = int(m.group(1))
    result = head.get("RESULT", "").split("  ", 1)[0].strip()
    return head.get("TEST"), module, line, number, result


def match(logs, tests):
    """Set each log's key to the JUnit test with the same module and name; the run position decides a tie
    (the same function name in two classes of one module).

    A test imported into the collected file has a FILE line that names the file it is written in, while JUnit
    names the collecting file. Its log is matched by run position, only when the test there has the same name."""
    by_ident = {}
    for pos, t in enumerate(tests, 1):
        if t.name != "(collection)":
            by_ident.setdefault((t.module.rsplit("/", 1)[-1], t.name), []).append((pos, t))
    for log in logs:
        found = by_ident.get((log.module, log.name), [])
        if not found:
            if log.number and log.number <= len(tests) and tests[log.number - 1].name == log.name:
                log.key = tests[log.number - 1].key
            continue
        log.key = next((t.key for pos, t in found if pos == log.number), found[0][1].key)


def scan(folder, run):
    logs = []
    index = None
    for path in sorted(folder.glob("*.log")):
        if path.name.endswith("_index.log"):
            index = path
            continue
        name, module, line, number, result = parse_head(path)
        try:
            size = path.stat().st_size
        except OSError:
            continue
        pcap = path.with_suffix(".pcap")
        logs.append(TestLog(path, name, module, line, number, result, size, pcap if pcap.is_file() else None))
    if not logs and index is None:
        return None
    match(logs, run.tests)
    rec = run.xml.with_name(run.id + ".rec")
    events = run.xml.with_name(run.id + ".events.jsonl")
    out = RunLogs(folder, index, rec if rec.is_file() else None, events if events.is_file() else None, logs)
    for log in logs:
        if log.key and log.key not in out.by_key:
            out.by_key[log.key] = log
        if log.number is not None:
            out.by_number.setdefault(log.number, log)
    return out


class LogIndex:
    """RunLogs per run, rescanned only when the run's folder, its index or the run itself changes."""

    def __init__(self):
        self._cache = {}  # folder -> (signature, run, RunLogs or None)

    def of(self, run):
        folder = folder_of(run)
        try:
            st = folder.stat()
        except OSError:
            return None
        if not folder.is_dir():
            return None
        index = next(folder.glob("*_index.log"), None)
        try:
            sig = (st.st_mtime_ns, index.stat().st_mtime_ns if index else 0)
        except OSError:
            sig = (st.st_mtime_ns, 0)
        hit = self._cache.get(folder)
        if hit and hit[0] == sig and hit[1] is run:
            return hit[2]
        found = scan(folder, run)
        self._cache[folder] = (sig, run, found)
        return found


def read_text(path, limit=MAX_TEXT):
    """(text, cut): the file as written, cut at limit bytes."""
    with open(path, "rb") as f:
        data = f.read(limit + 1)
    cut = len(data) > limit
    return data[:limit].decode("utf-8", errors="replace"), cut


WHY_LIMIT = 256 * 1024  # the block sits under the header; a PARAMS line can hold a whole frame


def why_block(path):
    """The block the renderer writes under the header of a test that didn't pass (FAILED, EXPECTED GAP, SETUP
    ERROR…: where, got, last failed call…), as written: {"title": "FAILED", "lines": [...]}. None when the log
    has none (a pass) or can't be read."""
    try:
        text, _ = read_text(path, WHY_LIMIT)
    except OSError:
        return None
    lines = text.splitlines()
    first = next((i for i, ln in enumerate(lines) if ln in HEADINGS), None)
    if first is None or lines[first] not in WHY_HEADINGS:
        return None
    block = []
    for ln in lines[first + 1:]:
        if not ln.strip():
            break
        block.append(ln)
    return {"title": lines[first], "lines": block}


def index_rows(text, run_logs):
    """{line number in the index text: test key}: the rows of the index table, by their test number."""
    rows = {}
    in_table = False
    for i, ln in enumerate(text.splitlines()):
        if ln.startswith("#") and "result" in ln:
            in_table = True
            continue
        if not in_table:
            continue
        if not ln.strip():
            break
        m = _INDEX_ROW_RE.match(ln)
        log = run_logs.by_number.get(int(m.group(1))) if m else None
        if log and log.key:
            rows[i] = log.key
    return rows
