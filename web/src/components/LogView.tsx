// The per-test logs run_poc.sh writes (one plain-text .log per test, SAI-Challenger PR #22), shown exactly as written.
// Two views of the same text: Sections folds the log at its own headings, like Allure's step tree (the part that went
// wrong and the test body open, the test bed and switch init closed); Whole file is the file top to bottom. Only result
// words get colour (PASS, FAIL, Expected gap…), as everywhere else in the app; nothing in the text is reworded.
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { logFileUrl, usePackets, useTestLog, type PcapFrame } from "../api";
import { I } from "../icons";
import { CopyButton, Empty, Failed, Loading, StatusIcon, useLocal } from "../ui";
import type { Result } from "../vocab";

// ------------------------------------------------------------------------------------------- reading the text

const LABELS = "Pass|Fail|Setup error|Cleanup error|Gap now passes|Expected gap|Skipped|Interrupted";
const LABEL_RESULT: Record<string, Result> = {
  Pass: "pass", Fail: "fail", "Setup error": "setup_error", "Cleanup error": "cleanup_error",
  "Gap now passes": "gap_passes", "Expected gap": "expected_gap", Skipped: "skipped", Interrupted: "setup_error",
};
const WHY_RESULT: Record<string, Result> = {
  FAILED: "fail", "EXPECTED GAP": "expected_gap", "GAP NOW PASSES": "gap_passes", SKIPPED: "skipped",
  "SETUP ERROR": "setup_error", "CLEANUP ERROR": "cleanup_error", INTERRUPTED: "setup_error",
};
const PHASE_RESULT: Record<string, Record<string, Result>> = {
  setup: { PASSED: "pass", FAILED: "setup_error", SKIPPED: "skipped" },
  teardown: { PASSED: "pass", FAILED: "cleanup_error", SKIPPED: "skipped" },
};
// Fallback when the server's list isn't there: the headings testlog_render.py writes.
const HEADINGS = ["FAILED", "EXPECTED GAP", "GAP NOW PASSES", "SKIPPED", "SETUP ERROR", "CLEANUP ERROR", "INTERRUPTED",
  "TEST BED", "SETUP", "TEST BODY", "CLEANUP", "CHECKS"];
const CLOSED_BY_DEFAULT = new Set(["TEST BED", "SETUP"]);

export type Region = "head" | "body" | "index";
type Span = { s: number; e: number; cls: string };

const VERDICT_RE = /\b(?:(?:FAIL|ERROR(?: \([\w.]+\))?) \(expected gap\)|ERROR \([\w.]+\)|FAIL|PASS(?: x\d+)?)(?![\w])/g;
const verdictResult = (w: string): Result =>
  w.endsWith("(expected gap)") ? "expected_gap" : w.startsWith("ERROR") ? "setup_error" : w.startsWith("FAIL") ? "fail" : "pass";

function spansOf(line: string, region: Region): Span[] {
  const out: Span[] = [];
  const add = (s: number, e: number, cls: string) => { if (e > s) out.push({ s, e, cls }); };
  let m: RegExpExecArray | null;
  if (region === "head") {
    if ((m = /^(TEST|FILE|RUN|RESULT|PARAMS|MARKERS)\s/.exec(line))) add(0, m[1].length, "lk");
    if ((m = new RegExp(`^RESULT\\s+(${LABELS})\\b`).exec(line))) add(m[0].length - m[1].length, m[0].length, `rw r-${LABEL_RESULT[m[1]]}`);
    return out;
  }
  if (region === "index") {
    if ((m = /^(RUN|STARTED|COMMIT|PROFILE|VERSIONS|SAI LIB|RESULTS)\s/.exec(line))) add(0, m[1].length, "lk");
    if (line.startsWith("#")) add(0, line.length, "lk");
    if (line.startsWith("RESULTS")) {
      const re = new RegExp(`(${LABELS}) \\d+`, "g");
      while ((m = re.exec(line))) add(m.index, m.index + m[1].length, `rw r-${LABEL_RESULT[m[1]]}`);
    }
    if ((m = new RegExp(`^(\\d+\\s+)(${LABELS})\\b`).exec(line))) add(m[1].length, m[0].length, `rw r-${LABEL_RESULT[m[2]]}`);
    return out;
  }
  if ((m = /^(\s+)(\d\d:\d\d:\d\d\.\d{3})/.exec(line))) add(m[1].length, m[0].length, "lt");
  if ((m = /\b(setup|teardown): (PASSED|FAILED|SKIPPED)\b/.exec(line))) {
    const r = PHASE_RESULT[m[1]][m[2]];
    add(m.index + m[1].length + 2, m.index + m[0].length, `rw r-${r}`);
  }
  if ((m = /-> status [A-Z][A-Z0-9_]+/.exec(line))) add(m.index, m.index + m[0].length, "lst");
  VERDICT_RE.lastIndex = 0;
  while ((m = VERDICT_RE.exec(line))) add(m.index, m.index + m[0].length, `rw r-${verdictResult(m[0])}`);
  out.sort((a, b) => a.s - b.s);
  return out.filter((x, i) => !out.slice(0, i).some((y) => x.s < y.e && y.s < x.e)); // first one wins on overlap
}

function matchesOf(line: string, q: string): [number, number][] {
  if (!q) return [];
  const out: [number, number][] = [];
  const low = line.toLowerCase();
  for (let i = low.indexOf(q); i >= 0; i = low.indexOf(q, i + q.length)) out.push([i, i + q.length]);
  return out;
}

/** One line: result words coloured, search matches marked (numbered from base, for "3 of 12"). */
export function paint(line: string, region: Region, q: string, base: number): ReactNode[] {
  const spans = spansOf(line, region);
  const ms = matchesOf(line, q);
  const cuts = [...new Set([0, line.length, ...spans.flatMap((x) => [x.s, x.e]), ...ms.flat()])].sort((a, b) => a - b);
  const nodes: ReactNode[] = [];
  for (let i = 0; i < cuts.length - 1; i++) {
    const [a, b] = [cuts[i], cuts[i + 1]];
    if (a === b) continue;
    let node: ReactNode = line.slice(a, b);
    const sp = spans.find((x) => x.s <= a && a < x.e);
    if (sp) node = <span className={sp.cls}>{node}</span>;
    const mi = ms.findIndex(([s, e]) => s <= a && a < e);
    if (mi >= 0) node = <mark data-m={base + mi}>{node}</mark>;
    nodes.push(<span key={a}>{node}</span>);
  }
  return nodes.length ? nodes : [line];
}

/** Wrapped lines keep their indent: continuation rows start two columns in from the line's own text. */
const hang = (line: string, wrap: boolean) => {
  if (!wrap) return undefined;
  const n = (line.match(/^ */)?.[0].length ?? 0) + 2;
  return { paddingLeft: `calc(var(--s-3) + ${n}ch)`, textIndent: `-${n}ch` };
};

// first: the heading's line; start: the first line shown under it (the blank line after a heading is left out).
type Section = { title: string; first: number; start: number; lines: string[]; result: Result | null; summary: string };

function worstVerdict(lines: string[]): Result | null {
  let found: Result | null = null;
  for (const ln of lines) {
    if (/\(skipped: /.test(ln) && !found) found = "skipped";
    VERDICT_RE.lastIndex = 0;
    let m: RegExpExecArray | null;
    while ((m = VERDICT_RE.exec(ln))) {
      const r = verdictResult(m[0]);
      const rank: Result[] = ["pass", "skipped", "expected_gap", "setup_error", "fail"];
      if (!found || rank.indexOf(r) > rank.indexOf(found)) found = r;
    }
  }
  return found;
}

function summaryOf(title: string, lines: string[]): [Result | null, string] {
  const body = lines.filter((l) => l.trim());
  const find = (re: RegExp) => body.find((l) => re.test(l))?.trim() ?? "";
  if (title in WHY_RESULT) return [WHY_RESULT[title], find(/^\s+(profile says|where|got)\s/)];
  if (title === "TEST BED") return [null, find(/^\s+profile\s/).replace(/^profile\s+/, "")];
  if (title === "SETUP") {
    const m = /setup: (\w+)/.exec(body.join("\n"));
    return [m ? PHASE_RESULT.setup[m[1]] ?? null : null, m ? `setup: ${m[1]}` : ""];
  }
  if (title === "CLEANUP") {
    const m = /teardown: (\w+)/.exec(body.join("\n"));
    const left = find(/^\s+left behind\s/).replace(/\s+/g, " ");
    return [m ? PHASE_RESULT.teardown[m[1]] ?? null : null, [left, m ? `teardown: ${m[1]}` : ""].filter(Boolean).join(" · ")];
  }
  if (title === "TEST BODY") {
    const parts = body.filter((l) => /^[A-Z][a-z]/.test(l)).map((l) => l.split(" (")[0]);
    const skipped = find(/\(skipped: |\(did not run\)/);
    return [worstVerdict(body), skipped || [...new Set(parts)].join(" · ")];
  }
  if (title === "CHECKS") {
    let pass = 0, other = 0;
    for (const l of body) { if (/^\s+PASS\b/.test(l)) pass++; else if (/^\s+(FAIL|ERROR)\b/.test(l)) other++; }
    return [worstVerdict(body), `${pass} passed${other ? ` · ${other} not passed` : ""}`];
  }
  return [null, ""];
}

function parse(lines: string[], headings: string[]) {
  const known = new Set(headings);
  const first = lines.findIndex((l) => known.has(l));
  const headEnd = first < 0 ? lines.length : first;
  const sections: Section[] = [];
  for (let i = headEnd; i < lines.length; i++) {
    if (known.has(lines[i])) sections.push({ title: lines[i], first: i, start: i + 1, lines: [], result: null, summary: "" });
    else sections[sections.length - 1].lines.push(lines[i]);
  }
  for (const s of sections) {
    while (s.lines.length && !s.lines[s.lines.length - 1].trim()) s.lines.pop(); // the blank line between sections
    while (s.lines.length && !s.lines[0].trim()) { s.lines.shift(); s.start++; }
    [s.result, s.summary] = summaryOf(s.title, s.lines);
  }
  return { headEnd, sections };
}

// ------------------------------------------------------------------------------------------- the viewer

function Lines({ lines, from, region, q, offsets, wrap, headings }: {
  lines: string[]; from: number; region: (i: number) => Region; q: string; offsets: number[]; wrap: boolean; headings: Set<string>;
}) {
  return (
    <div className={`logtext${wrap ? " wrap" : ""}`}>
      {lines.map((ln, j) => {
        const i = from + j;
        // Headings and the test body's parts (Configure, Send and check, Undo) in bold; the text itself is unchanged.
        const cls = region(i) === "body" && (headings.has(ln) || /^[A-Z][a-z]/.test(ln)) ? " ls" : "";
        return <span key={i} className={`l${cls}`} style={hang(ln, wrap)}>{paint(ln, region(i), q, offsets[i])}</span>;
      })}
    </div>
  );
}

export function LogViewer({ text, headings = HEADINGS, file, size, links, cut = false }: {
  text: string; headings?: string[]; file: string; size: number; links: ReactNode; cut?: boolean;
}) {
  const [mode, setMode] = useLocal<"sections" | "file">("logview", "sections", ["sections", "file"]);
  const [wrapPref, setWrap] = useLocal<"wrap" | "nowrap">("logwrap", "wrap", ["wrap", "nowrap"]);
  const wrap = wrapPref === "wrap";
  const [search, setSearch] = useState("");
  const [cur, setCur] = useState(0);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const box = useRef<HTMLDivElement>(null);
  const q = search.trim().toLowerCase();

  const lines = useMemo(() => text.replace(/\n$/, "").split("\n"), [text]);
  const { headEnd, sections } = useMemo(() => parse(lines, headings), [lines, headings]);
  const known = useMemo(() => new Set(headings), [headings]);
  const offsets = useMemo(() => {
    const out: number[] = [];
    let n = 0;
    for (const ln of lines) { out.push(n); n += matchesOf(ln, q).length; }
    out.push(n);
    return out;
  }, [lines, q]);
  const total = offsets[offsets.length - 1];
  const region = (i: number): Region => (i < headEnd ? "head" : "body");
  const hasMatch = (s: Section) => offsets[s.start + s.lines.length] > offsets[s.first];
  const isOpen = (s: Section) => (q && hasMatch(s)) || (open[s.title] ?? !CLOSED_BY_DEFAULT.has(s.title));

  useEffect(() => setCur(0), [q, text]);
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    el.querySelectorAll("mark.cur").forEach((m) => m.classList.remove("cur"));
    if (!total) return;
    const marks = el.querySelectorAll(`mark[data-m="${cur}"]`);
    marks.forEach((m) => m.classList.add("cur"));
    marks[0]?.scrollIntoView({ block: "center" });
  }, [cur, total, mode, q, text]);

  const step = (d: number) => total && setCur((cur + d + total) % total);
  const allOpen = sections.every(isOpen);
  const setAll = (v: boolean) => setOpen(Object.fromEntries(sections.map((s) => [s.title, v])));

  return (
    <div className="logview">
      <div className="logbar">
        <div className="searchbox"><I.search />
          <input className="search" type="search" placeholder="Find in this log" aria-label="Find in this log" value={search}
            onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); step(e.shiftKey ? -1 : 1); } }} />
        </div>
        {q && <span className="mcount" role="status">{total ? `${cur + 1} of ${total}` : "no match"}</span>}
        {q && (
          <>
            <button type="button" className="btn ghost icon sm" disabled={!total} onClick={() => step(-1)} aria-label="Previous match (Shift+Enter)" title="Previous match (Shift+Enter)"><I.chevronUp /></button>
            <button type="button" className="btn ghost icon sm" disabled={!total} onClick={() => step(1)} aria-label="Next match (Enter)" title="Next match (Enter)"><I.chevron /></button>
          </>
        )}
        <span className="seg" role="group" aria-label="Log view">
          <button type="button" aria-pressed={mode === "sections"} onClick={() => setMode("sections")} title="Folded at the log's own headings">Sections</button>
          <button type="button" aria-pressed={mode === "file"} onClick={() => setMode("file")} title="The file top to bottom, as written">Whole file</button>
        </span>
      </div>
      <div className="logfile">
        <I.file />
        <span className="name" title={file}>{file}</span>
        <CopyButton text={text} label="Copy the whole log" />
        <span>{size < 1024 ? `${size} B` : `${(size / 1024).toFixed(1)} kB`} · {lines.length} lines</span>
        <span className="spacer" />
        {mode === "sections" && sections.length > 0 && (
          <button type="button" className="linkbtn" onClick={() => setAll(!allOpen)}>{allOpen ? "Collapse all" : "Expand all"}</button>
        )}
        <label className="toggle small"><input type="checkbox" checked={wrap} onChange={(e) => setWrap(e.target.checked ? "wrap" : "nowrap")} />Wrap long lines</label>
      </div>
      <div className="loglinks">{links}</div>
      {cut && <div className="banner warn small">This log is longer than the UI shows. Open it as text for the whole file.</div>}
      <div ref={box}>
        {mode === "file" ? (
          <Lines lines={lines} from={0} region={region} q={q} offsets={offsets} wrap={wrap} headings={known} />
        ) : (
          <>
            {headEnd > 0 && <Lines lines={lines.slice(0, headEnd).filter((_, i, a) => i < a.length - 1 || a[i].trim())} from={0} region={region} q={q} offsets={offsets} wrap={wrap} headings={known} />}
            <div className="lsecs">
              {sections.map((s) => {
                const o = isOpen(s);
                return (
                  <div key={s.first} className="lsec">
                    <button type="button" className="lsec-h" aria-expanded={o} onClick={() => setOpen({ ...open, [s.title]: !o })}>
                      <I.chevron className="chev" />
                      {s.result ? <StatusIcon r={s.result} /> : s.title === "TEST BED" ? <I.server className="info" /> : <span className="sicon-none" aria-hidden="true" />}
                      <span className="ttl">{paint(s.title, "body", q, offsets[s.first])}</span>
                      <span className="sum" title={s.summary}>{s.summary}</span>
                    </button>
                    {o && s.lines.length > 0 && (
                      <div className="lsec-b"><Lines lines={s.lines} from={s.start} region={region} q={q} offsets={offsets} wrap={wrap} headings={known} /></div>
                    )}
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

/** The block the log writes under its header when a test didn't pass (where, got, last failed call…), as written.
 *  Shown in the Overview's result block: the JUnit message has only the assert, the log also has the SAI call the
 *  target refused and the status it returned. */
// "  where            test_poc_l2.py:79  assert …": the renderer pads labels to 17 columns (testlog_render.LABEL_W),
// so a wrapped row continues under its value, as the log's own continuation rows do.
const WHY_VALUE_COL = 19;
const whyHang = (line: string) => {
  const labelled = /^ {2}\S/.test(line) && line[WHY_VALUE_COL - 1] === " " && line[WHY_VALUE_COL] !== " ";
  const n = labelled ? WHY_VALUE_COL : (line.match(/^ */)?.[0].length ?? 0) + 2;
  return { paddingLeft: `calc(var(--s-3) + ${n}ch)`, textIndent: `-${n}ch` };
};

export function LogWhy({ why, file }: { why: { title: string; lines: string[] }; file?: string }) {
  if (!why.lines.length) return null;
  return (
    <div className="logwhy">
      <div className="logwhy-h" title={file}><I.file />From the test log<span className="mono">{why.title}</span></div>
      <div className="logtext wrap">
        {why.lines.map((ln, i) => <span key={i} className="l" style={whyHang(ln)}>{paint(ln, "body", "", 0)}</span>)}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------------------------------- packets

const vlanText = (f: PcapFrame) =>
  f.vlan.map((v) => `${v.id}${v.pcp ? ` p${v.pcp}` : ""}${v.tpid !== "0x8100" ? ` (${v.tpid})` : ""}`).join(" · ");

// One frame: a row of columns, and its summary as a last column when the panel is wide or as a second line when it's
// narrow (split view); CSS picks one with a container query. The frame's bytes open under it.
function FrameRow({ f, ports }: { f: PcapFrame; ports: boolean }) {
  const [open, setOpen] = useState(false);
  const toggle = () => setOpen(!open);
  const cols = ports ? 8 : 7;
  const summary = <>{f.summary}{f.mld && <span className="tag">MLD</span>}</>;
  return (
    <tbody className="pframe" onClick={toggle}>
      <tr className="prow" aria-expanded={open} tabIndex={0} title="Show the frame's bytes"
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } }}>
        <td className="n"><I.chevron className="chev" />{f.n}</td>
        <td className="t">{f.time}</td>
        {ports && <td>{f.port ?? "?"}</td>}
        <td className="num" title={f.caplen !== f.length ? `${f.caplen} of ${f.length} bytes captured` : undefined}>{f.length}</td>
        <td className="macs">{f.src ?? "?"} <span className="arrow">→</span> {f.dst ?? "?"}</td>
        <td className="vl">{f.vlan.length ? <b>vlan {vlanText(f)}</b> : <span className="faint">untagged</span>}</td>
        <td className="et">{f.etherName ?? "?"}{f.ethertype && <span className="faint"> {f.ethertype}</span>}</td>
        <td className="sum wide">{summary}</td>
      </tr>
      <tr className="psub"><td /><td className="sum" colSpan={cols - 2}>{summary}</td></tr>
      {open && (
        <tr className="phex" onClick={(e) => e.stopPropagation()}><td colSpan={cols}>
          <pre>{f.hex.join("\n")}{f.hexCut ? `\n… (first ${f.hex.length * 16} of ${f.caplen} bytes)` : ""}</pre>
        </td></tr>
      )}
    </tbody>
  );
}

/** A traffic test's pcap as a table (design §6.4): one row per frame in the order the sniffer saved them, the VLAN
 *  tag of each, and the frame's bytes one click away. Read by the server (core/pcap.py); the file is never changed. */
export function PacketsPanel({ runId, testKey, sniffer }: { runId: string; testKey: string; sniffer?: string | null }) {
  const q = usePackets(runId, testKey);
  const [fold, setFold] = useLocal<"open" | "closed">("packets", "open", ["open", "closed"]);
  const [mld, setMld] = useLocal<"hide" | "show">("packets-mld", "hide", ["hide", "show"]);
  const open = fold === "open";
  const d = q.data;
  const frames = d ? (mld === "hide" ? d.frames.filter((f) => !f.mld) : d.frames) : [];
  return (
    <div className="packets">
      <button type="button" className="lsec-h" aria-expanded={open} onClick={() => setFold(open ? "closed" : "open")}>
        <I.chevron className="chev" />
        <I.ports className="info" />
        <span className="ttl">PACKETS</span>
        <span className="sum">{d ? (d.error ? "can't be read" : `${d.frames.length + d.more} frame${d.frames.length + d.more === 1 ? "" : "s"} in the pcap${d.mld ? ` · ${d.mld} MLD` : ""}`) : ""}</span>
      </button>
      {open && (
        <div className="packets-b">
          {q.isPending ? <Loading what="the pcap" /> : q.error || !d ? <Failed error={q.error} /> : d.error ? (
            <div className="banner warn small">The pcap can't be read: {d.error}. Download it to open it in Wireshark.</div>
          ) : (
            <>
              <div className="pbar">
                <span className="mono faint ellipsis" title={d.file}>{d.file}</span>
                <span className="spacer" />
                {d.mld > 0 && (
                  <label className="toggle small"><input type="checkbox" checked={mld === "hide"} onChange={(e) => setMld(e.target.checked ? "hide" : "show")} />
                    Hide MLD frames{mld === "hide" ? ` (${d.mld} hidden)` : ""}</label>
                )}
              </div>
              {d.frames.length === 0 ? <p className="faint small">The sniffer saved no frames for this test.</p> : (
                <div className="ptable-wrap">
                  <table className="ptable">
                    <thead><tr>
                      <th>#</th><th>Time</th>{d.ports && <th>Port</th>}<th className="num">Bytes</th><th>Source → destination MAC</th>
                      <th>VLAN</th><th>Ethertype</th><th className="wide">Summary</th>
                    </tr></thead>
                    {frames.map((f) => <FrameRow key={f.n} f={f} ports={d.ports} />)}
                  </table>
                </div>
              )}
              <p className="faint xs pnote">
                In the order the sniffer saved them{sniffer ? ` (${sniffer})` : ""}.{" "}
                {d.ports ? "" : "The pcap doesn't say which port saw each frame: it's a classic pcap, which has no interface field. The log's Send and check lines name the ports. "}
                {d.more > 0 && `The first ${d.frames.length} frames are shown; download the pcap for all ${d.frames.length + d.more}. `}
                {d.cut && "The file ends in the middle of a frame. "}
              </p>
            </>
          )}
        </div>
      )}
    </div>
  );
}

/** Open as text, download, and the pcap of a traffic test. */
export function LogLinks({ runId, testKey, pcap }: { runId: string; testKey: string; pcap: string | null }) {
  return (
    <>
      <a className="btn ghost sm" href={logFileUrl(runId, "log", testKey)} target="_blank" rel="noreferrer"><I.external />Open as text</a>
      <a className="btn ghost sm" href={logFileUrl(runId, "log", testKey, true)}><I.download />Download the log</a>
      {pcap && <a className="btn ghost sm" href={logFileUrl(runId, "pcap", testKey)} title={pcap}><I.download />Download the pcap</a>}
    </>
  );
}

/** One test's log in one run, or why there is none, with the next step. */
export function TestLogPanel({ runId, testKey, hasLog, runHasLogs, onRerun }: {
  runId: string; testKey: string; hasLog: boolean; runHasLogs: boolean; onRerun?: () => void;
}) {
  const q = useTestLog(runId, testKey, hasLog);
  if (!hasLog) {
    return (
      <Empty icon={<I.file />}>
        {runHasLogs
          ? <>run_poc.sh wrote no log for this test in this run (a collection error leaves none).</>
          : <>This run has no test logs. run_poc.sh writes one log per test since 26 Nov 2026 (SAI-Challenger PR #22); this run is older, or ran with <code>-p no:poc_testlog</code>.</>}
        {onRerun && <div style={{ marginTop: 12 }}><button type="button" className="btn sm" onClick={onRerun}><I.retry />Rerun this test…</button></div>}
      </Empty>
    );
  }
  if (q.isPending) return <Loading what="the test log" />;
  if (q.error || !q.data) return <Failed error={q.error} />;
  const d = q.data;
  const sniffer = /^\s+pcap capture\s+(sniffer .*)$/m.exec(d.text)?.[1] ?? null;
  return (
    <>
      {d.pcap && <PacketsPanel runId={runId} testKey={testKey} sniffer={sniffer} />}
      <LogViewer text={d.text} headings={d.headings} file={d.file} size={d.size} cut={d.cut}
        links={<LogLinks runId={runId} testKey={testKey} pcap={d.pcap} />} />
    </>
  );
}
