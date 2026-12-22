"""The per-test logs run_poc.sh writes (core/testlogs.py) and their endpoints, on a synthetic reports folder."""
import os
import struct
import tempfile
import time
import unittest
import warnings
from pathlib import Path
from unittest import mock

from test_api import SOURCE
from test_core import JUNIT

from sai_challenger_ui.core import junit, pcap, reports, testlogs
from sai_challenger_ui.settings import Settings

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

    from sai_challenger_ui.api.app import create_app

RUN = "saivpp-1117-103309"


def log_text(name, path, n, result, body="  12:00:00.000  npu.create(VLAN, VLAN_ID=20)   -> VLAN#1 oid:0x26", why=""):
    return (f"TEST     {name}\nFILE     tests/poc_rajesh/{path}\nRUN      {RUN}, test {n} of 9, commit abc\n"
            f"RESULT   {result}  (1 check passed, 2 SAI calls, 0.1 s)\nMARKERS  l2\n\nWhat it checks.\n\n{why}"
            f"TEST BED\n  profile          saivpp\n\nSETUP\n  setup: PASSED\n\nTEST BODY\n\nTest steps (lines 5-6)\n{body}\n\n"
            "CLEANUP\n  left behind          0\n  teardown: PASSED\n\nCHECKS\n  PASS  test_poc_l2.py:6  assert ok\n")


FAILED_BLOCK = [
    "  where            test_poc_l2.py:79  assert status == EXISTS",
    "  got              AssertionError: duplicate VLAN 20 returned SAI_STATUS_INVALID_PARAMETER",
    "                   assert 'SAI_STATUS_INVALID_PARAMETER' == 'SAI_STATUS_I...LREADY_EXISTS'",
    "  last failed call npu.create(VLAN, VLAN_ID=20) -> status INVALID_PARAMETER",
]


# ---- frames and pcaps, built by hand (the reader must not need scapy)

def eth(dst, src, ethertype, payload, tags=()):
    out = bytes.fromhex(dst.replace(":", "")) + bytes.fromhex(src.replace(":", ""))
    for tpid, vid, pcp in tags:
        out += struct.pack("!HH", tpid, (pcp << 13) | vid)
    return out + struct.pack("!H", ethertype) + payload


def ipv4_tcp(src=(192, 168, 0, 1), dst=(10, 0, 0, 1), sport=1234, dport=80):
    tcp = struct.pack("!HHIIBBHHH", sport, dport, 0, 0, 5 << 4, 0x02, 8192, 0, 0) + bytes(range(46))
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), 1, 0, 64, 6, 0, bytes(src), bytes(dst))
    return ip + tcp


def mldv2_report():
    hbh = bytes([58, 0, 5, 2, 0, 0, 1, 0])  # next header ICMPv6, router alert
    icmp = bytes([143, 0, 0, 0, 0, 0, 0, 0])
    ip6 = struct.pack("!IHBB", 6 << 28, len(hbh) + len(icmp), 0, 1) + bytes(15) + b"\x01" + bytes.fromhex("ff02" + "00" * 13 + "16")
    return ip6 + hbh + icmp


A, B = "00:11:11:11:11:11", "00:22:22:22:22:22"
FRAMES = [
    eth(B, A, 0x0800, ipv4_tcp()),
    eth(B, A, 0x0800, ipv4_tcp(), tags=[(0x8100, 20, 0)]),
    eth("33:33:00:00:00:16", A, 0x86DD, mldv2_report()),
]


def pcap_bytes(frames, endian="<", magic=0xA1B2C3D4, t0=1764585172):
    out = struct.pack(endian + "IHHiIII", magic, 2, 4, 0, 0, 65535, 1)
    for i, f in enumerate(frames):
        out += struct.pack(endian + "IIII", t0, 217024 + i, len(f), len(f)) + f
    return out


def pcapng_bytes(frames, names=("veth1", "veth2")):
    def block(btype, body):
        body += bytes(-len(body) % 4)
        return struct.pack("<II", btype, len(body) + 12) + body + struct.pack("<I", len(body) + 12)

    def opt(code, value):
        return struct.pack("<HH", code, len(value)) + value + bytes(-len(value) % 4)

    out = block(0x0A0D0D0A, struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1))
    for name in names:
        out += block(1, struct.pack("<HHI", 1, 0, 65535) + opt(2, name.encode()) + opt(0, b""))
    for i, f in enumerate(frames):
        ts = 1764585172_000000 + i
        out += block(6, struct.pack("<IIIII", i % len(names), ts >> 32, ts & 0xFFFFFFFF, len(f), len(f)) + f)
    return out


INDEX = f"""RUN       {RUN}
RESULTS   Fail 1, Pass 1

#   result            time  test
01  Pass             0.5 s  test_poc_l2_vlan_readback
02  Fail             0.4 s  test_poc_l2_vlan_duplicate_rejected
03  Expected gap     0.1 s  test_poc_l2_vlan_invalid_id_rejected[4095]

Each test's log is <name>.log in this folder.
"""


def make_reports(reports_dir):
    (reports_dir / f"{RUN}.xml").write_text(JUNIT)
    folder = reports_dir / RUN
    folder.mkdir()
    stem = "saivpp-1117-1033"
    (folder / f"{stem}_01_test_poc_l2_vlan_readback.log").write_text(
        log_text("test_poc_l2_vlan_readback", "test_poc_l2.py:4", 1, "Pass"))
    (folder / f"{stem}_02_test_poc_l2_vlan_duplicate_rejected.log").write_text(
        log_text("test_poc_l2_vlan_duplicate_rejected", "test_poc_l2.py:7", 2, "Fail",
                 why="FAILED\n" + "\n".join(FAILED_BLOCK) + "\n\n"))
    (folder / f"{stem}_03_test_poc_l2_vlan_invalid_id_rejected_4095_.log").write_text(
        log_text("test_poc_l2_vlan_invalid_id_rejected[4095]", "test_poc_l2.py:12", 3, "Expected gap"))
    (folder / f"{stem}_05_test_poc_l2_broadcast_flood.log").write_text(
        log_text("test_poc_l2_broadcast_flood", "test_poc_l2_traffic.py:90", 5, "Skipped"))
    (folder / f"{stem}_05_test_poc_l2_broadcast_flood.pcap").write_bytes(pcap_bytes(FRAMES))
    (folder / f"{stem}_07_test_poc_acl_drop_01_l2_configured.log").write_text(
        log_text("test_poc_acl_drop_01_l2_configured", "test_poc_acl.py:30", 7, "Pass"))
    (folder / f"{stem}_99_stray.log").write_text("not a test log\n")
    (folder / f"{stem}_index.log").write_text(INDEX)
    (reports_dir / f"{RUN}.rec").write_text("2026-11-17.10:33:12.000000|c|SAI_OBJECT_TYPE_VLAN:oid:0x26|VLAN_ID=20\n")
    (reports_dir / f"{RUN}.events.jsonl").write_text('{"k": "run"}\n')
    # An older run of the same target, from before the logs: no folder.
    (reports_dir / "saivpp-1116-090000.xml").write_text(JUNIT.replace("2026-11-17T10:33", "2026-11-16T09:00"))


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        make_reports(self.dir)
        self.index = reports.RunIndex(self.dir, ("saivpp",))
        self.index.refresh()
        self.run = self.index.get(RUN)

    def tearDown(self):
        self.tmp.cleanup()

    def test_logs_match_tests_by_their_header(self):
        logs = testlogs.LogIndex().of(self.run)
        self.assertEqual(set(logs.by_key), {
            "test_poc_l2::test_poc_l2_vlan_readback", "test_poc_l2::test_poc_l2_vlan_duplicate_rejected",
            "test_poc_l2::test_poc_l2_vlan_invalid_id_rejected[4095]", "test_poc_l2_traffic::test_poc_l2_broadcast_flood",
            "test_poc_acl::TestPocAclDrop::test_poc_acl_drop_01_l2_configured",  # the class comes from the report
        })
        flood = logs.by_key["test_poc_l2_traffic::test_poc_l2_broadcast_flood"]
        self.assertEqual((flood.result, flood.number, flood.line), ("Skipped", 5, 90))
        self.assertEqual(flood.pcap.name, "saivpp-1117-1033_05_test_poc_l2_broadcast_flood.pcap")
        self.assertEqual([x.path.name for x in logs.logs if not x.key], ["saivpp-1117-1033_99_stray.log"])
        self.assertEqual((logs.index.name, logs.rec.name, logs.events.name),
                         ("saivpp-1117-1033_index.log", f"{RUN}.rec", f"{RUN}.events.jsonl"))

    def test_imported_test_matches_by_position_and_name(self):
        def scan_with(path, n):
            log = self.dir / RUN / "saivpp-1117-1033_01_test_poc_l2_vlan_readback.log"
            log.write_text(log_text("test_poc_l2_vlan_readback", path, n, "Pass"))
            return testlogs.scan(self.dir / RUN, self.run)

        key = "test_poc_l2::test_poc_l2_vlan_readback"
        before = {k: x.path.name for k, x in testlogs.scan(self.dir / RUN, self.run).by_key.items()}
        logs = scan_with("l2_tests/test_vlan.py:4", 1)  # written in one file, collected through test_poc_l2.py
        self.assertEqual({k: x.path.name for k, x in logs.by_key.items()}, before)
        path = self.dir / RUN / "saivpp-1117-1033_07_test_poc_acl_drop_01_l2_configured.log"
        path.write_text(log_text("test_poc_acl_drop_01_l2_configured", "acl_tests/test_drop.py:3", 7, "Pass"))  # a class
        self.assertEqual({k: x.path.name for k, x in testlogs.scan(self.dir / RUN, self.run).by_key.items()}, before)
        for n in (0, 2, 999):  # another test, or none, at that position: never guess
            self.assertNotIn(key, scan_with("l2_tests/test_vlan.py:4", n).by_key)
        self.assertIn(key, scan_with("test_poc_l2.py:4", 2).by_key)  # same module: the name alone still decides

    def test_index_rows_open_their_tests(self):
        logs = testlogs.LogIndex().of(self.run)
        rows = testlogs.index_rows(INDEX, logs)
        lines = INDEX.splitlines()
        self.assertEqual({lines[i][:2]: key for i, key in rows.items()}, {
            "01": "test_poc_l2::test_poc_l2_vlan_readback", "02": "test_poc_l2::test_poc_l2_vlan_duplicate_rejected",
            "03": "test_poc_l2::test_poc_l2_vlan_invalid_id_rejected[4095]"})

    def test_no_folder_is_no_logs_and_a_rerender_is_seen(self):
        cache = testlogs.LogIndex()
        self.assertIsNone(cache.of(self.index.get("saivpp-1116-090000")))
        first = cache.of(self.run)
        self.assertIs(cache.of(self.run), first)  # cached
        index = first.index
        later = time.time() + 5
        os.utime(index, (later, later))  # the renderer rewrites the index last
        self.assertIsNot(cache.of(self.run), first)

    def test_text_is_returned_as_written_and_cut_when_huge(self):
        path = self.dir / "big.log"
        path.write_bytes(b"x" * 100)
        self.assertEqual(testlogs.read_text(path, limit=40), ("x" * 40, True))
        self.assertEqual(testlogs.read_text(path), ("x" * 100, False))

    def test_the_failure_block_comes_as_written(self):
        logs = testlogs.LogIndex().of(self.run)
        fail = logs.by_key["test_poc_l2::test_poc_l2_vlan_duplicate_rejected"]
        self.assertEqual(testlogs.why_block(fail.path), {"title": "FAILED", "lines": FAILED_BLOCK})
        self.assertIsNone(testlogs.why_block(logs.by_key["test_poc_l2::test_poc_l2_vlan_readback"].path))
        self.assertIsNone(testlogs.why_block(self.dir / "missing.log"))

    def test_head_of_a_parametrised_test(self):
        name, module, line, number, result = testlogs.parse_head(
            next(self.dir.glob(f"{RUN}/*_4095_.log")))
        self.assertEqual((name, module, line, number, result),
                         ("test_poc_l2_vlan_invalid_id_rejected[4095]", "test_poc_l2", 12, 3, "Expected gap"))
        self.assertEqual(junit.TestResult("k", "test_poc_l2", None, name, None, 0).param, "4095")


class PcapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def read(self, data):
        path = self.dir / "x.pcap"
        path.write_bytes(data)
        return pcap.read(path)

    def test_classic_pcap_frames_and_columns(self):
        cap = self.read(pcap_bytes(FRAMES))
        self.assertEqual((cap.format, cap.linktype, len(cap.frames), cap.cut, cap.ports), ("pcap", 1, 3, False, False))
        rows = pcap.frames_json(cap)
        first, tagged, mld = rows
        self.assertEqual((first["src"], first["dst"], first["vlan"], first["etherName"], first["ethertype"]),
                         (A, B, [], "IPv4", "0x0800"))
        self.assertEqual(first["summary"], "192.168.0.1->10.0.0.1 ttl 64 TCP 1234->80 [S]")
        self.assertEqual((first["length"], first["ts"]), (100, 1764585172.217024))
        self.assertEqual(first["hex"][0], "0000  00 22 22 22 22 22 00 11 11 11 11 11 08 00 45 00")
        self.assertEqual(tagged["vlan"], [{"id": 20, "pcp": 0, "dei": 0, "tpid": "0x8100"}])
        self.assertEqual((tagged["etherName"], tagged["length"]), ("IPv4", 104))
        self.assertEqual((mld["mld"], mld["etherName"]), (True, "IPv6"))
        self.assertIn("ICMPv6 MLDv2 report", mld["summary"])
        self.assertEqual([r["mld"] for r in rows], [False, False, True])

    def test_big_endian_and_nanoseconds(self):
        cap = self.read(pcap_bytes(FRAMES[:1], endian=">", magic=0xA1B23C4D))
        self.assertAlmostEqual(cap.frames[0].ts, 1764585172 + 217024e-9)

    def test_pcapng_names_the_port(self):
        cap = self.read(pcapng_bytes(FRAMES[:2]))
        self.assertEqual((cap.format, cap.ports, [f.port for f in cap.frames]), ("pcapng", True, ["veth1", "veth2"]))
        self.assertEqual(pcap.frames_json(cap)[1]["vlan"][0]["id"], 20)

    def test_cut_short_and_not_a_pcap(self):
        whole = pcap_bytes(FRAMES)
        cap = self.read(whole[:-10])
        self.assertEqual((len(cap.frames), cap.cut), (2, True))
        with self.assertRaises(pcap.PcapError):
            self.read(b"\xd4\xc3\xb2\xa1pcap")
        with self.assertRaises(pcap.PcapError):
            self.read(b"TEST     not a pcap\n")

    def test_frame_limit(self):
        path = self.dir / "x.pcap"
        path.write_bytes(pcap_bytes(FRAMES * 4))
        cap = pcap.read(path, max_frames=5)
        self.assertEqual((len(cap.frames), cap.more), (5, 7))

    def test_arp_and_qinq(self):
        arp = struct.pack("!HHBBH6s4s6s4s", 1, 0x0800, 6, 4, 1, bytes.fromhex("001111111111"), bytes([10, 0, 0, 2]),
                          bytes(6), bytes([10, 0, 0, 1]))
        d = pcap.decode(eth("ff:ff:ff:ff:ff:ff", A, 0x0806, arp))
        self.assertEqual((d["etherName"], d["summary"]), ("ARP", "who has 10.0.0.1? tell 10.0.0.2"))
        d = pcap.decode(eth(B, A, 0x0800, ipv4_tcp(), tags=[(0x88A8, 100, 3), (0x8100, 20, 0)]))
        self.assertEqual([(v["id"], v["pcp"], v["tpid"]) for v in d["vlan"]], [(100, 3, "0x88a8"), (20, 0, "0x8100")])
        self.assertTrue(pcap.is_mld(eth("33:33:00:00:00:16", A, 0x86DD, mldv2_report(), tags=[(0x8100, 20, 0)])))
        self.assertFalse(pcap.is_mld(FRAMES[0]))


class LogApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        poc = root / "tests" / "poc"
        (poc / "targets").mkdir(parents=True)
        (poc / "reports").mkdir()
        (poc / "targets" / "saivpp.json").write_text(
            '{"name": "saivpp", "testbed": "saivpp_standalone", "exec_args": ["-a", "vpp", "-t", "saivpp"],'
            ' "lock": "saivpp", "expected_gaps": {}}')
        (poc / "test_poc_l2.py").write_text(SOURCE)
        make_reports(poc / "reports")
        settings = Settings(sc_root=root, lock_dir=root / "locks", config_dir=root / "cfg")
        cls.patch = mock.patch("sai_challenger_ui.core.testbed.containers", return_value={})
        cls.patch.start()
        cls.client = TestClient(create_app(settings, dist=root / "nodist"))

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.tmp.cleanup()

    def get(self, path, status=200, **params):
        r = self.client.get(path, params=params)
        self.assertEqual(r.status_code, status, (path, r.text[:200]))
        return r

    def test_run_page_and_test_page_say_where_logs_are(self):
        run = self.get(f"/api/runs/{RUN}").json()
        self.assertEqual(run["logs"], {"count": 6, "folder": RUN, "pcaps": 1})
        self.assertIsNone(self.get("/api/runs/saivpp-1116-090000").json()["logs"])
        page = self.get(f"/api/runs/{RUN}/detail", key="test_poc_l2::test_poc_l2_vlan_duplicate_rejected").json()
        self.assertEqual(page["log"]["file"], "saivpp-1117-1033_02_test_poc_l2_vlan_duplicate_rejected.log")
        self.assertTrue(page["runHasLogs"])
        self.assertEqual(page["logWhy"], {"title": "FAILED", "lines": FAILED_BLOCK})
        page = self.get(f"/api/runs/{RUN}/detail", key="test_poc_l2::test_poc_l2_vlan_readback").json()
        self.assertIsNone(page["logWhy"])  # a pass has no failure block, and none is looked for
        page = self.get(f"/api/runs/{RUN}/detail", key="test_poc_counters::test_poc_counters_clear_read").json()
        self.assertEqual((page["log"], page["runHasLogs"], page["logWhy"]), (None, True, None))

    def test_the_test_log_comes_back_as_written(self):
        key = "test_poc_l2::test_poc_l2_vlan_readback"
        d = self.get(f"/api/runs/{RUN}/logs/test", key=key).json()
        written = next((self.client.app.state.ui.s.reports_dir / RUN).glob("*_01_*.log")).read_text()
        self.assertEqual(d["text"], written)
        self.assertIn("TEST BODY", d["headings"])
        self.get(f"/api/runs/{RUN}/logs/test", status=404, key="test_poc_l2::nope")
        self.get("/api/runs/saivpp-1116-090000/logs/test", status=404, key=key)

    def test_files_are_only_those_the_scan_found(self):
        key = "test_poc_l2_traffic::test_poc_l2_broadcast_flood"
        r = self.get(f"/api/runs/{RUN}/logs/file/log", key=key)
        self.assertTrue(r.headers["content-type"].startswith("text/plain"))
        self.assertTrue(r.headers["content-disposition"].startswith("inline"))
        r = self.get(f"/api/runs/{RUN}/logs/file/log", key=key, download="true")
        self.assertTrue(r.headers["content-disposition"].startswith("attachment"))
        r = self.get(f"/api/runs/{RUN}/logs/file/pcap", key=key)
        self.assertEqual(r.content, pcap_bytes(FRAMES))
        self.assertTrue(r.headers["content-disposition"].startswith("attachment"))
        for kind in ("index", "rec", "events"):
            self.get(f"/api/runs/{RUN}/logs/file/{kind}")
        self.get(f"/api/runs/{RUN}/logs/file/pcap", status=404, key="test_poc_l2::test_poc_l2_vlan_readback")
        self.get(f"/api/runs/{RUN}/logs/file/xml", status=404)
        self.get(f"/api/runs/{RUN}/logs/file/log", status=404, key="../../../etc/passwd")
        self.get("/api/runs/saivpp-1116-090000/logs/file/index", status=404)

    def test_packets_of_a_traffic_test(self):
        key = "test_poc_l2_traffic::test_poc_l2_broadcast_flood"
        d = self.get(f"/api/runs/{RUN}/logs/packets", key=key).json()
        self.assertEqual((d["error"], d["format"], d["ports"], d["mld"], d["more"], d["cut"]), (None, "pcap", False, 1, 0, False))
        self.assertEqual([f["vlan"] and f["vlan"][0]["id"] for f in d["frames"]], [[], 20, []])
        self.assertEqual(d["file"], "saivpp-1117-1033_05_test_poc_l2_broadcast_flood.pcap")
        self.get(f"/api/runs/{RUN}/logs/packets", status=404, key="test_poc_l2::test_poc_l2_vlan_readback")
        self.get("/api/runs/saivpp-1116-090000/logs/packets", status=404, key=key)

    def test_run_logs_tab(self):
        d = self.get(f"/api/runs/{RUN}/logs").json()
        self.assertTrue(d["available"])
        self.assertEqual([f["kind"] for f in d["files"]], ["index", "rec", "events"])
        self.assertEqual(set(d["rows"].values()), {"test_poc_l2::test_poc_l2_vlan_readback",
                                                   "test_poc_l2::test_poc_l2_vlan_duplicate_rejected",
                                                   "test_poc_l2::test_poc_l2_vlan_invalid_id_rejected[4095]"})
        self.assertEqual(d["unmatched"], ["saivpp-1117-1033_99_stray.log"])
        self.assertEqual(d["pcaps"], [{"key": "test_poc_l2_traffic::test_poc_l2_broadcast_flood",
                                       "file": "saivpp-1117-1033_05_test_poc_l2_broadcast_flood.pcap"}])
        self.assertFalse(self.get("/api/runs/saivpp-1116-090000/logs").json()["available"])

    def test_every_run_of_a_catalogue_test(self):
        d = self.get("/api/tests/logs", module="test_poc_l2", name="test_poc_l2_vlan_invalid_id_rejected").json()
        self.assertEqual([(r["runId"], r["param"], r["result"]) for r in d["rows"]], [(RUN, "4095", "expected_gap")])
        self.assertEqual((d["withoutLog"], d["more"], d["targets"]), (1, 0, ["saivpp"]))  # the 16 Nov run has none
        self.get("/api/tests/logs", status=404, module="test_poc_l2", name="test_nope")


if __name__ == "__main__":
    unittest.main()
