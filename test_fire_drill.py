"""Check the 140-H fire drill (fire_drill.py / .yaml / .js): the yaml is
sound, a broken one is caught and then gives no drill (the 3D stays as it
was), the label is always there, nothing about a person goes in, nothing is
kept or sent, and the 3D page carries it through twin_rooms' one hook."""
import copy
import json
import os
import sys

import fire_drill as fd

FAILURES = []
HERE = os.path.dirname(os.path.abspath(__file__))


def ok(name, cond):
    if not cond:
        FAILURES.append(name)


# ------------------------------------------------------------ the yaml as it is
D = fd.load()
bad = fd.problems(D)
ok("fire_drill.yaml sound: %s" % bad, not bad)
ok("label says Drill / Training Simulation", all(w in D["label"] for w in fd.LABEL_WORDS))
ok("every stair and exit says where it comes from",
   all(x.get("source") for x in D["stairs"] + D["exits"]) and D["assembly"].get("source"))
ok("all four floors in the drill (14 Dec: the Cafe floor joined)", sorted(D["drill_floors"]) == [-1, 0, 1, 2])
ok("an extinguisher on the first floor (his 14 Dec photos)", any(x["level"] == 1 for x in D["extinguishers"]))
# 14 Dec, Shamroze: two ground-floor exits (main gate, genset gate), so none is blocked in a drill
ok("two ways out, none blockable", len(D["exits"]) >= 2 and not any(e.get("can_block") for e in D["exits"]))

# ------------------------------------------------------------ broken yamls are caught
def broken(fn):
    d = copy.deepcopy(D)
    fn(d)
    return fd.problems(d)


ok("no label", broken(lambda d: d.update(label="Fire game")))
ok("a stair on one floor", broken(lambda d: d["stairs"][0].update(at={"0": [28.3, 15.7, 2.7, 4.6]})))
ok("a floor with no stair", broken(lambda d: [s["at"].pop("-1", None) for s in d["stairs"]]))
ok("the basement has two ways up", sum("-1" in s["at"] for s in D["stairs"]) >= 2)
ok("a landing outside the building", broken(lambda d: d["stairs"][0]["at"].update({"1": [50, 50, 2, 2]})))
ok("a bad rect", broken(lambda d: d["exits"][0].update(rect=[1, 2, 3])))
ok("two exits and one blocked", broken(lambda d: [d.update(exits=d["exits"][:2])] + [e.update(can_block=True) for e in d["exits"]]))
ok("assembly point inside", broken(lambda d: d["assembly"].update(rect=[10, 20, 3, 3])))
ok("an unknown plan id", broken(lambda d: d["exits"][0].update(plan_id="140H-GF-XX")))
ok("arrival off the building", broken(lambda d: d["stairs"][0]["arrive"].update({"0": [26.2, 5.0]})))
ok("arrival on a floor the stair has not", broken(lambda d: d["stairs"][0]["arrive"].update({"3": [26.2, 16.8]})))
ok("a floor the walk has not", broken(lambda d: d.update(drill_floors=[0, 5])))

# ------------------------------------------------------------ the page's script
tag = fd.script_tag()
ok("script tag made", tag.startswith('<script type="application/json" id="drillData">'))
blob = tag.split('id="drillData">', 1)[1].split("</script>", 1)[0]
data = json.loads(blob.replace("<\\/", "</"))
ok("the label goes to the page", data["label"] == D["label"])
ok("only places in it (no person, desk or attendance)",
   set(data) == {"label", "walk_mps", "flight_s", "drill_floors", "stairs", "exits", "assembly", "fire_weight", "not_rooms", "extinguishers"})
low = json.dumps(data).lower()
ok("no person words in the data", not any(w in low for w in ("desk", "employee", "progress", "face", "attendance")))
ok("no closing tag inside the scripts", tag.count("</script>") == 2)
ok("no '__' in the drill (twin_rooms' placeholders; test_management checks the page has none)",
   "__" not in tag)

# a yaml with a problem gives no drill (never a broken 3D)
real = fd.load
fd.load = lambda path=fd.YAML: dict(D, label="no label words")
ok("a bad yaml gives no script", fd.script_tag() == "")
fd.load = real

with open(fd.JS, encoding="utf-8") as fh:
    JS = fh.read()
ok("the JS reads the walk only through twinWalk", "window.twinWalk" in JS)
ok("the label is drawn from the data", "DATA.label" in JS)
ok("nothing kept in the browser", "localStorage" not in JS and "sessionStorage" not in JS and "indexedDB" not in JS)
ok("nothing sent anywhere", "fetch(" not in JS and "XMLHttpRequest" not in JS and "sendBeacon" not in JS)
ok("the certificate's name is not kept", "certificate" in JS.lower() and "kahin save nahi" in JS)
ok("floors change only on stairs (E/Q caught first)", "addEventListener('keydown'" in JS and "stopImmediatePropagation" in JS)

# ------------------------------------------------------------ the hooks in the 3D
with open(os.path.join(HERE, "twin_rooms.js"), encoding="utf-8") as fh:
    TJS = fh.read()
ok("twin_rooms.js hands the walk over (one line)", TJS.count("window.twinWalk = {") == 1)
import twin_rooms  # noqa: E402

page = twin_rooms.page({"rooms": [], "campus": "140-H"}, js="/*x*/")
ok("the 3D page carries the drill", 'id="drillData"' in page and page.count("</body>") == 1)
ok("the drill comes after the 3D's own script", page.index("/*x*/") < page.index('id="drillData"'))

if FAILURES:
    print("FAILED (%d):" % len(FAILURES))
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("test_fire_drill: all good")
