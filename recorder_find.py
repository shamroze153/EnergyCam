"""Find a recorder by its network card when DHCP moves it (5 Dec 2026).

dvr2 and xvr3 take their addresses from DHCP. On 2 Dec xvr3 left .23 for
.86; on 4 Dec dvr2 left .74 and took .23. rooms.yaml still had the old
addresses, so 22 rooms read "unknown" for days while every camera was in
fact recording -- and from 4 Dec the loop opened .23, which was now dvr2,
with xvr3's password, again and again, until dvr2 locked its account.

So a recorder in rooms.yaml may carry `mac:` -- its network card's address,
which DHCP does not change. Before the loop trusts an address it asks the
laptop's own ARP table (`arp -a`) which card answers there:

* the right card: carry on;
* nothing, or another card, and the right card is at another address on
  the same network: use that address ("moved"), and keep it in
  recorder_hosts.json (this machine only) for the next start and for the
  other tools that read rooms.yaml;
* another card, and the right one is nowhere: "other" -- the recorder is
  set aside and nothing logs in there (rule 4: a refused login can lock it).

Finding a card that is not in the ARP table means touching every address
of the /24 once (a TCP connect to the RTSP port and close: nothing is sent,
no user, no password), at most once in SWEEP_EVERY seconds. Nothing here
ever logs in or changes anything on a recorder.
"""
import ipaddress
import json
import os
import re
import socket
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

PKT = timezone(timedelta(hours=5))
HERE = os.path.dirname(os.path.abspath(__file__))
HOSTS_FILE = os.path.join(HERE, "recorder_hosts.json")
ARP_TTL = 20.0          # seconds a read of the ARP table is reused
SWEEP_EVERY = 300.0     # at most one sweep of a network in this many seconds
TOUCH_SECONDS = 0.35
RTSP_PORT = 554

_lock = threading.Lock()
_arp = {"at": -1e18, "table": {}}
_swept = {}             # network -> when it was last swept

_PAIR = re.compile(r"(\d{1,3}(?:\.\d{1,3}){3})\D+?"
                   r"([0-9a-fA-F]{2}(?:[-:][0-9a-fA-F]{2}){5})")


def norm_mac(mac):
    """'FC-B6-9D-72-8F-48' / 'fc:b6:9d:72:8f:48' -> 'fcb69d728f48'; '' if not one."""
    hexes = re.sub(r"[^0-9a-f]", "", str(mac or "").lower())
    return hexes if len(hexes) == 12 else ""


def parse_arp(text):
    """{ip: mac} from `arp -a` (Windows) or `arp -an` (Linux / macOS) output.
    Broadcast and multicast entries are left out."""
    table = {}
    for line in (text or "").splitlines():
        m = _PAIR.search(line)
        if not m:
            continue
        ip, mac = m.group(1), norm_mac(m.group(2))
        if not mac or mac == "ffffffffffff" or mac.startswith("01005e"):
            continue
        table[ip] = mac
    return table


def _run_arp():
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    args = ["arp", "-a"] if os.name == "nt" else ["arp", "-an"]
    out = subprocess.run(args, capture_output=True, text=True, timeout=15,
                         creationflags=flags)
    return out.stdout


def arp_table(fresh=False, now=None, run=None):
    """The laptop's ARP table as {ip: mac}, read again when older than ARP_TTL."""
    now = time.time() if now is None else now
    with _lock:
        if fresh or now - _arp["at"] > ARP_TTL:
            _arp["table"] = parse_arp((run or _run_arp)())
            _arp["at"] = now
        return dict(_arp["table"])


def split(host, default=RTSP_PORT):
    """'192.168.67.23' -> ('192.168.67.23', None); '1.2.3.4:8554' -> (.., 8554)."""
    name, _, port = str(host).partition(":")
    return name, (int(port) if port else None)


def join(ip, port):
    return ip if port is None else "%s:%d" % (ip, port)


def touch(ip, port=RTSP_PORT, timeout=TOUCH_SECONDS):
    """A TCP connect and close, so the ARP table learns who is at `ip`.
    Nothing is sent. True when the port took the connection."""
    try:
        with socket.create_connection((ip, port or RTSP_PORT), timeout):
            return True
    except OSError:
        return False


def sweep(ip, touch=touch, workers=64):
    """Touch every address of ip's /24 once (private networks only), so cards
    that have moved show up in the ARP table. Returns how many answered."""
    try:
        net = ipaddress.ip_network(ip + "/24", strict=False)
    except ValueError:
        return 0
    if not net.is_private:
        return 0
    hosts = [str(h) for h in net.hosts()]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return sum(1 for ok in pool.map(touch, hosts) if ok)


def _may_sweep(ip, now):
    net = ".".join(ip.split(".")[:3])
    with _lock:
        if now - _swept.get(net, -1e18) < SWEEP_EVERY:
            return False
        _swept[net] = now
        return True


def locate(name, rec, up, now=None, read=arp_table, touch=touch,
           sweep=sweep):
    """Where is this recorder's card? (verdict, new host or None):

    'ok'      the right card is at rec['host']
    'moved'   it is at the returned host instead (checked by touching it)
    'other'   another card answers at rec['host'] and the right one is nowhere
    'missing' nothing at rec['host'] and the right card is nowhere
    'unknown' no mac: in rooms.yaml, or the ARP table cannot tell (a routed
              network) while the port answers -- behave as before
    """
    want = norm_mac(rec.get("mac"))
    if not want:
        return "unknown", None
    now = time.time() if now is None else now
    ip, port = split(rec["host"])
    table = read(fresh=True)
    have = table.get(ip)
    if have == want:
        return "ok", None
    if up and have is None:
        return "unknown", None
    found = [i for i, m in table.items() if m == want and i != ip]
    if not found and _may_sweep(ip, now):
        sweep(ip, touch=touch)
        table = read(fresh=True)
        found = [i for i, m in table.items() if m == want and i != ip]
    for cand in found:
        touch(cand, port or RTSP_PORT)
        if read(fresh=True).get(cand) == want:
            return "moved", join(cand, port)
    return ("other", None) if have else ("missing", None)


def save_host(name, rec, path=None):
    """Keep where a recorder was found (this machine only, git-ignored)."""
    path = path or HOSTS_FILE
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = {}
    saved[name] = {"host": rec["host"], "mac": norm_mac(rec.get("mac")),
                   "since": datetime.now(PKT).isoformat(timespec="seconds")}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(saved, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def apply_saved(recorders, path=None):
    """Use the addresses recorders were last found at, where the card is the
    same one rooms.yaml names. Returns the lines to say."""
    path = path or HOSTS_FILE
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return []
    said = []
    for name, got in sorted(saved.items()):
        rec = recorders.get(name)
        if not rec or not got.get("host"):
            continue
        if not norm_mac(rec.get("mac")) or norm_mac(rec.get("mac")) != got.get("mac"):
            continue
        if got["host"] != rec.get("host"):
            said.append(">> %s: using %s, where its network card was last found"
                        " (rooms.yaml says %s)" % (name, got["host"], rec.get("host")))
            rec["yaml_host"] = rec.get("host")
            rec["host"] = got["host"]
    return said


def odd_card(rec, read=arp_table):
    """Cheap, from the cached table (nothing touched): does the ARP table show
    another card at this recorder's address? Then it is worth a full look."""
    want = norm_mac(rec.get("mac"))
    if not want:
        return False
    have = read().get(split(rec["host"])[0])
    return bool(have) and have != want
