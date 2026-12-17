"""Keep the laptop's C: drive from filling.

On 17 Dec C: had filled to 0 MB and nobody knew. Shamroze said: "khali
krdia kro c ki jaga bekar chezen khudi hatadia kro" -- clear what is of no
use, without asking.

The loop calls `step()` every pass:

* Below LOW_GB free, at most once an hour, it removes only leftovers that
  nothing reads:
  - Temp files older than a week (not Claude's own sessions' folder);
  - pip's download cache;
  - Windows crash dumps;
  - the project's field_audit_*.zip, where the folder of the same name
    lies beside it.
* Still below ALARM_GB after that, it returns a mail for the loop to send
  (with --alerts), once in COOLDOWN.

It never touches frames/, people/, progress/, models, twin_scans or the
user's own folders: the loop already prunes its own folders, and
everything else is for a person to decide.
"""
import glob
import os
import shutil
import time

LOW_GB = 15.0
ALARM_GB = 5.0
EVERY = 3600
COOLDOWN = 12 * 3600
KEEP_DAYS = 7
STATE = {"tidied": 0.0, "told": 0.0}
HERE = os.path.dirname(os.path.abspath(__file__))


def free_gb(path="C:\\"):
    return shutil.disk_usage(path).free / 1e9


def targets():
    """[(folder, keep files younger than this many days, subfolders to
    leave alone)]."""
    local = os.environ.get("LOCALAPPDATA", "")
    temp = os.environ.get("TEMP", "")
    out = []
    if temp:
        out.append((temp, KEEP_DAYS, ("claude",)))
    if local:
        out.append((os.path.join(local, "pip", "Cache"), 0, ()))
        out.append((os.path.join(local, "CrashDumps"), 0, ()))
    return out


def _remove(path):
    try:
        size = os.path.getsize(path)
        os.remove(path)
        return size
    except OSError:                       # in use, or gone: leave it
        return 0


def tidy(folders=None, root=HERE, clock=time.time):
    """Remove the leftovers; returns the bytes freed."""
    freed = 0
    for folder, keep_days, skip in (targets() if folders is None else folders):
        if not os.path.isdir(folder):
            continue
        cut = clock() - keep_days * 86400
        for dp, dn, fn in os.walk(folder):
            if dp == folder:
                dn[:] = [d for d in dn if d.lower() not in skip]
            for f in fn:
                p = os.path.join(dp, f)
                try:
                    if keep_days and os.path.getmtime(p) > cut:
                        continue
                except OSError:
                    continue
                freed += _remove(p)
    for z in glob.glob(os.path.join(root, "field_audit_*.zip")):
        if os.path.isdir(z[:-4]):
            freed += _remove(z)
    return freed


def step(free=free_gb, clean=tidy, clock=time.time, state=STATE):
    """Tidy when low; returns (subject, body) to mail when still very low,
    else None."""
    gb = free()
    if gb < LOW_GB and clock() - state["tidied"] >= EVERY:
        state["tidied"] = clock()
        freed = clean()
        gb = free()
        print(">> C: was low; removed %.1f GB of leftovers, %.1f GB free now"
              % (freed / 1e9, gb))
    if gb < ALARM_GB and clock() - state["told"] >= COOLDOWN:
        state["told"] = clock()
        return ("EnergyCam: the laptop's C: drive has only %.1f GB free" % gb,
                "The loop has already removed old Temp files, pip's cache and "
                "crash dumps, and it is still under %.0f GB. When C: is full "
                "the loop stops writing rooms.\n\nPlease look at the "
                "laptop's Downloads, Desktop and Videos, or ask Claude to "
                "find what is filling it." % ALARM_GB)
    return None
