"""The pcap a traffic test leaves beside its log, read frame by frame for the Packets panel. Read only, pure Python.

The conftest's pcap_capture fixture sniffs the dataplane veths (PCAP_IFACES) during a traffic test and saves what it
saw with scapy's wrpcap: a classic pcap of Ethernet frames, in the order the sniffer handed them over. A classic pcap
has no interface field, so it can't say which veth (PTF port) saw a frame; the test log's "Send and check" lines name
the ports. pcapng is read too: when a file names its interfaces (if_name), each frame gets its port.

Each frame comes back as the columns the panel shows (time, length, MACs, VLAN tags, ethertype, a one-line summary)
plus its bytes in hex. Nothing is written back: the file is served as is by the logs/file/pcap endpoint.
"""
import ipaddress
import struct
from dataclasses import dataclass, field
from datetime import datetime

MAX_BYTES = 32 * 2**20  # a test's pcap is a few hundred bytes; past this the reader stops
MAX_FRAMES = 2000
HEX_BYTES = 256  # the hex shown for one frame

LINKTYPE_ETHERNET = 1
VLAN_TPIDS = {0x8100: "802.1Q", 0x88A8: "802.1ad", 0x9100: "QinQ"}
ETHERTYPES = {0x0800: "IPv4", 0x0806: "ARP", 0x86DD: "IPv6", 0x88CC: "LLDP", 0x8809: "Slow protocols",
              0x8847: "MPLS", 0x8848: "MPLS multicast", 0x88F7: "PTP", 0x8035: "RARP", **VLAN_TPIDS}
IP_PROTOS = {1: "ICMP", 2: "IGMP", 6: "TCP", 17: "UDP", 47: "GRE", 58: "ICMPv6", 89: "OSPF", 132: "SCTP"}
ICMP6_TYPES = {1: "destination unreachable", 2: "packet too big", 3: "time exceeded", 128: "echo request",
               129: "echo reply", 130: "MLD query", 131: "MLDv1 report", 132: "MLD done", 133: "router solicitation",
               134: "router advertisement", 135: "neighbor solicitation", 136: "neighbor advertisement",
               143: "MLDv2 report"}
ICMP4_TYPES = {0: "echo reply", 3: "destination unreachable", 8: "echo request", 11: "time exceeded"}
# The same rule as tests/poc/lib/l2.is_mld, which the MLD filter uses: ICMPv6 type 130/131/132/143, found after
# any VLAN tags and the IPv6 hop-by-hop, routing and destination-options headers.
MLD_TYPES = frozenset({130, 131, 132, 143})
IPV6_EXT_HDRS = (0, 43, 60)
TCP_FLAGS = "FSRPAUEC"


class PcapError(ValueError):
    """The file isn't a pcap or pcapng the reader understands."""


@dataclass
class Frame:
    n: int
    ts: float  # seconds since the epoch
    caplen: int
    length: int  # on the wire
    data: bytes
    port: str | None = None  # the interface, when the file records it (pcapng if_name)


@dataclass
class Capture:
    format: str  # "pcap" or "pcapng"
    linktype: int
    frames: list = field(default_factory=list)
    more: int = 0  # frames past MAX_FRAMES, not read
    cut: bool = False  # the file ends in the middle of a frame
    ports: bool = False  # the file names the interface of its frames


# ------------------------------------------------------------------------------------------------ reading

def read(path, max_frames=MAX_FRAMES):
    with open(path, "rb") as f:
        data = f.read(MAX_BYTES)
    if len(data) < 4:
        raise PcapError("the file is too short to be a pcap")
    magic = data[:4]
    if magic == b"\x0a\x0d\x0d\x0a":
        return _pcapng(data, max_frames)
    for endian in ("<", ">"):
        (m,) = struct.unpack(endian + "I", magic)
        if m in (0xA1B2C3D4, 0xA1B23C4D):
            return _pcap(data, endian, 1e-9 if m == 0xA1B23C4D else 1e-6, max_frames)
    raise PcapError("not a pcap or pcapng file (unknown magic number)")


def _pcap(data, e, unit, max_frames):
    if len(data) < 24:
        raise PcapError("the pcap header is cut short")
    linktype = struct.unpack(e + "I", data[20:24])[0] & 0xFFFF
    cap = Capture("pcap", linktype)
    pos = 24
    while pos < len(data):
        if pos + 16 > len(data):
            cap.cut = True
            break
        sec, frac, incl, orig = struct.unpack(e + "IIII", data[pos:pos + 16])
        if pos + 16 + incl > len(data):
            cap.cut = True
            break
        if len(cap.frames) < max_frames:
            cap.frames.append(Frame(len(cap.frames) + 1, sec + frac * unit, incl, orig, data[pos + 16:pos + 16 + incl]))
        else:
            cap.more += 1
        pos += 16 + incl
    return cap


def _pcapng(data, max_frames):
    cap = Capture("pcapng", LINKTYPE_ETHERNET)
    e = "<"
    ifaces = []  # (linktype, snaplen, ts unit, name)
    pos = 0
    count = 0
    while pos + 12 <= len(data):
        btype = struct.unpack(e + "I", data[pos:pos + 4])[0]
        if data[pos:pos + 4] == b"\x0a\x0d\x0d\x0a":  # section header: the byte order may change
            bom = data[pos + 8:pos + 12]
            e = "<" if bom == b"\x4d\x3c\x2b\x1a" else ">" if bom == b"\x1a\x2b\x3c\x4d" else None
            if e is None:
                raise PcapError("pcapng section header with an unknown byte order")
            ifaces = []
            btype = 0x0A0D0D0A
        blen = struct.unpack(e + "I", data[pos + 4:pos + 8])[0]
        if blen < 12 or blen % 4 or pos + blen > len(data):
            cap.cut = True
            break
        body = data[pos + 8:pos + blen - 4]
        if btype == 1 and len(body) >= 8:  # interface description
            linktype, _, snaplen = struct.unpack(e + "HHI", body[:8])
            opts = _options(body[8:], e)
            unit = 1e-6
            if opts.get(9):
                r = opts[9][0]
                unit = 2.0 ** -(r & 0x7F) if r & 0x80 else 10.0 ** -r
            name = opts.get(2, b"").split(b"\0")[0].decode("utf-8", "replace") or None
            ifaces.append((linktype, snaplen, unit, name))
        elif btype in (6, 3):  # enhanced / simple packet
            if btype == 6 and len(body) >= 20:
                iid, hi, lo, incl, orig = struct.unpack(e + "IIIII", body[:20])
                frame = body[20:20 + incl]
            elif btype == 3 and len(body) >= 4:
                iid, hi, lo = 0, 0, 0
                orig = struct.unpack(e + "I", body[:4])[0]
                frame = body[4:4 + orig]
                incl = len(frame)
            else:
                cap.cut = True
                break
            if iid >= len(ifaces):
                raise PcapError("pcapng frame for an interface the file doesn't describe")
            linktype, _, unit, name = ifaces[iid]
            cap.linktype = linktype
            count += 1
            if len(cap.frames) < max_frames:
                cap.frames.append(Frame(count, ((hi << 32) | lo) * unit, incl, orig, frame, name))
            else:
                cap.more += 1
        pos += blen
    if pos < len(data) and not cap.cut:
        cap.cut = True
    cap.ports = any(f.port for f in cap.frames)
    return cap


def _options(buf, e):
    out = {}
    pos = 0
    while pos + 4 <= len(buf):
        code, length = struct.unpack(e + "HH", buf[pos:pos + 4])
        if code == 0:
            break
        out.setdefault(code, buf[pos + 4:pos + 4 + length])
        pos += 4 + length + (-length % 4)
    return out


# ------------------------------------------------------------------------------------------------ decoding

def mac(b):
    return ":".join(f"{x:02x}" for x in b)


def is_mld(frame):
    off = 12
    if len(frame) < 14:
        return False
    ethertype = int.from_bytes(frame[off:off + 2], "big")
    while ethertype in VLAN_TPIDS:
        off += 4
        if len(frame) < off + 2:
            return False
        ethertype = int.from_bytes(frame[off:off + 2], "big")
    if ethertype != 0x86DD:
        return False
    pos = off + 2 + 40
    if len(frame) < pos:
        return False
    nxt = frame[off + 2 + 6]
    while nxt in IPV6_EXT_HDRS:
        if len(frame) < pos + 8:
            return False
        nxt = frame[pos]
        pos += (frame[pos + 1] + 1) * 8
    return nxt == 58 and len(frame) > pos and frame[pos] in MLD_TYPES


def _ports(proto, b):
    if proto in (6, 17) and len(b) >= 4:
        sport, dport = struct.unpack("!HH", b[:4])
        text = f"{IP_PROTOS[proto]} {sport}->{dport}"
        if proto == 6 and len(b) >= 14:
            flags = "".join(c for i, c in enumerate(TCP_FLAGS) if b[13] & (1 << i))
            text += f" [{flags}]" if flags else ""
        return text
    return None


def _l4(proto, b, icmp_types):
    text = _ports(proto, b)
    if text:
        return text
    name = IP_PROTOS.get(proto, f"proto {proto}")
    if proto in (1, 58) and b:
        what = icmp_types.get(b[0], f"type {b[0]}")
        return f"{name} {what}"
    return name


def _ipv4(b):
    if len(b) < 20 or b[0] >> 4 != 4:
        return "IPv4 (cut short)"
    ihl = (b[0] & 0x0F) * 4
    ttl, proto = b[8], b[9]
    src, dst = ipaddress.IPv4Address(b[12:16]), ipaddress.IPv4Address(b[16:20])
    frag = struct.unpack("!H", b[6:8])[0] & 0x1FFF
    rest = _l4(proto, b[ihl:], ICMP4_TYPES) if not frag else f"{IP_PROTOS.get(proto, f'proto {proto}')} fragment"
    return f"{src}->{dst} ttl {ttl} {rest}"


def _ipv6(b):
    if len(b) < 40:
        return "IPv6 (cut short)"
    nxt, hlim = b[6], b[7]
    src, dst = ipaddress.IPv6Address(b[8:24]), ipaddress.IPv6Address(b[24:40])
    pos = 40
    while nxt in (*IPV6_EXT_HDRS, 44) and len(b) >= pos + 8:
        size = 8 if nxt == 44 else (b[pos + 1] + 1) * 8
        nxt = b[pos]
        pos += size
    return f"{src}->{dst} hlim {hlim} {_l4(nxt, b[pos:], ICMP6_TYPES)}"


def _arp(b):
    if len(b) < 28:
        return "ARP (cut short)"
    op = struct.unpack("!H", b[6:8])[0]
    sha, spa, tpa = mac(b[8:14]), ipaddress.IPv4Address(b[14:18]), ipaddress.IPv4Address(b[24:28])
    if op == 1:
        return f"who has {tpa}? tell {spa}"
    if op == 2:
        return f"{spa} is at {sha}"
    return f"op {op}"


def decode(frame):
    """The panel's columns for one Ethernet frame: src, dst, vlan tags, ethertype, summary, mld."""
    out = {"src": None, "dst": None, "vlan": [], "ethertype": None, "etherName": None, "summary": "", "mld": False}
    if len(frame) < 14:
        out["summary"] = "shorter than an Ethernet header"
        return out
    out["dst"], out["src"] = mac(frame[0:6]), mac(frame[6:12])
    off = 12
    ethertype = struct.unpack("!H", frame[off:off + 2])[0]
    while ethertype in VLAN_TPIDS and len(frame) >= off + 6:
        tci = struct.unpack("!H", frame[off + 2:off + 4])[0]
        out["vlan"].append({"id": tci & 0x0FFF, "pcp": tci >> 13, "dei": (tci >> 12) & 1, "tpid": f"0x{ethertype:04x}"})
        off += 4
        ethertype = struct.unpack("!H", frame[off:off + 2])[0]
    payload = frame[off + 2:]
    if ethertype < 0x0600:
        out["etherName"] = "802.3 length"
        out["ethertype"] = f"{ethertype}"
        out["summary"] = "LLC frame" + (" (STP)" if payload[:2] == b"\x42\x42" else "")
        return out
    out["ethertype"] = f"0x{ethertype:04x}"
    out["etherName"] = ETHERTYPES.get(ethertype)
    if ethertype == 0x0800:
        out["summary"] = _ipv4(payload)
    elif ethertype == 0x86DD:
        out["summary"] = _ipv6(payload)
    elif ethertype == 0x0806:
        out["summary"] = _arp(payload)
    out["mld"] = is_mld(frame)
    return out


def hexdump(data, limit=HEX_BYTES):
    """Rows of 16 bytes, as the test log writes them: 0000  00 22 22 22 ..."""
    rows = []
    for off in range(0, min(len(data), limit), 16):
        chunk = data[off:off + 16]
        rows.append(f"{off:04x}  " + " ".join(f"{x:02x}" for x in chunk))
    return rows


def frames_json(cap):
    rows = []
    for f in cap.frames:
        d = decode(f.data) if cap.linktype == LINKTYPE_ETHERNET else {
            "src": None, "dst": None, "vlan": [], "ethertype": None, "etherName": None,
            "summary": f"link type {cap.linktype}: not decoded", "mld": False}
        t = datetime.fromtimestamp(f.ts)  # local time, as the test log and tcpdump print it
        rows.append({"n": f.n, "time": t.strftime("%H:%M:%S.%f"), "ts": f.ts, "caplen": f.caplen, "length": f.length,
                     "port": f.port, **d, "hex": hexdump(f.data), "hexCut": len(f.data) > HEX_BYTES})
    return rows
