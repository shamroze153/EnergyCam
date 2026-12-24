"""Play (office_games.py, static/games/*.js): that the games stay a layer the 3D
can live without, that nothing comes before somebody asks for it, and that no
game goes where none may. How they play is walk_tools/games_try.py's."""
import os
import re
import shutil
import subprocess
import tempfile

import ask_building
import office_games as og
import twin_rooms

failed = 0


def check(name, got, want):
    global failed
    if got == want:
        print("ok   %s" % name)
    else:
        failed += 1
        print("FAIL %s\n     got  %r\n     want %r" % (name, got, want))


JS = {n: open(os.path.join(og.DIR, n + ".js"), encoding="utf-8").read()
      for n in og.FILES}
shell, games = JS["shell"], {n: t for n, t in JS.items() if n != "shell"}

# ---- what the page carries before the tap
tag = og.script_tag()
check("the loader is a few hundred bytes", 200 < len(tag) < 900, True)
check("the files' own mark is in their address", og.mark() in tag, True)
page = twin_rooms.page(twin_rooms.scene())
check("the page carries the loader once", page.count("window.officeGames={"), 1)
check("and nothing of the games themselves",
      any(t[2000:2200] in page for t in JS.values()), False)
kept = og.FILES
og.FILES = kept + ("nothing_there",)
check("a file missing: no loader, the 3D as before", og.script_tag(), "")
og.FILES = kept

# ---- the way in
check("the ask box has its chip", "play" in dict(ask_building.CHIPS), True)
check("and its words", bool(ask_building.WORDS.get("play")), True)

# ---- every game: whole, and in the menu as it is here
menu = shell[shell.index("const GAMES"):shell.index("const KEY")]
rows = re.findall(r"\{id: '(\w+)', name: '([^']+)', line: '([^']+)', "
                  r"levels: \[([^\]]*)\]", menu)
check("the menu's games are the files'", sorted(r[0] for r in rows),
      sorted(games))
check("and their levels", {r[0]: len(re.findall(r"'[^']+'", r[3]))
                           for r in rows}, og.LEVELS)
check("each has its picture", [r[0] for r in rows if
                               "\n  %s: '<svg" % r[0] not in shell], [])
check("a line in the menu is short", [r[2] for r in rows if len(r[2]) > 36],
      [])
check("no file in the folder that no game uses",
      sorted(f[:-3] for f in os.listdir(og.DIR) if f.endswith(".js")),
      sorted(og.FILES))

# ---- where nobody plays
for n, t in games.items():
    m = re.search(r"^const OUT = /(.+)/i;$", t, re.M)
    rx = re.compile(m.group(1), re.I) if m else None
    check("%s: keeps out of what is no place for a game" % n,
          [r for r in og.OUT + ("Mosque", "Ablution Area", "Washroom")
           if not rx or not rx.search(r)], [])
    rest = t.replace(m.group(0), "") if m else t
    check("%s: names none of them as a place to go" % n,
          re.findall(r"'[^'\n]*(?:Mosque|Ablution|Washroom|Gym)[^'\n]*'", rest),
          [])

# ---- what must never be in the code
for n, t in JS.items():
    left = t.replace("window.__rooms", "").replace("window.__twinLive", "")
    check("%s: no placeholder of the 3D's" % n, "__" in left, False)
    check("%s: nothing fetched, nothing sent" % n, re.findall(
        r"fetch\(|XMLHttpRequest|sendBeacon|WebSocket|https?://(?!www\.w3\.org)",
        t), [])
    check("%s: scores through the shell alone" % n,
          "localStorage" in t and n != "shell", False)
    check("%s: one style block at most on a line" % n,
          [i for i, q in enumerate(t.split("\n")) if q.count("<style") > 1], [])
    check("%s: no word of a weapon or blood" % n, re.findall(
        r"'[^'\n]*\b(?:gun|rifle|pistol|bullet|blood|kill|dead|bomb)\b[^'\n]*'",
        t, re.I), [])
check("the store is asked for with care", len(re.findall("localStorage", shell)),
      len(re.findall(r"try \{ (?:return JSON\.parse\()?localStorage", shell)))
check("the dashboard's people are never asked for",
      [n for n, t in JS.items() if re.search(r"__twinLive|\bD\.(?:people|ask|ops|hist|bill)\b", t)], [])

# ---- 24 Dec, evening: a phone (his stood still at the shared page's first look)
import sys  # noqa: E402
sys.path.insert(0, "walk_tools")
import export_3d  # noqa: E402
first = export_3d.start()
check("a phone's first page: all nine games", all("id: '%s'" % n in first for n in og.LEVELS), True)
check("  and no 3D in it", re.findall(r"three|import |fetch\(|https?://(?!www\.w3\.org)", first), [])
check("  nothing left open in it", re.findall(r"__(?:CSS|GAMES|ART|STAR)__", first), [])
twin = open("twin_rooms.js", encoding="utf-8").read()
check("the 3D waits for a tap where the page has such a start", twin.index("await window.__twinGate") < twin.index("new THREE.WebGLRenderer"), True)
check("a phone's short light: before the first surface is made", twin.index("const LITE = phone") < twin.index("new THREE.MeshStandardMaterial"), True)
check("a game's floor is made in steps", [n for n, t in JS.items() if re.search(r"S\.scene\('floor", t) and "S.make(" not in t], [])

# ---- it is JavaScript
node = shutil.which("node")
if node:
    with tempfile.TemporaryDirectory() as d:
        for n, t in JS.items():
            p = os.path.join(d, n + ".mjs")
            open(p, "w", encoding="utf-8").write(t)
            r = subprocess.run([node, "--check", p], capture_output=True,
                               text=True)
            check("%s.js parses" % n, r.returncode, 0)

print("\n%s" % ("ALL GOOD" if not failed else "%d FAILED" % failed))
raise SystemExit(1 if failed else 0)