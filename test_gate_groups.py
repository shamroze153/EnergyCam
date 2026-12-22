"""Who walks through the gates, first without any name (gate_groups.py), and
what the gate's naming makes of it (gate_ada.everybody). Made-up people:
random directions, no face of anybody.

    python test_gate_groups.py
"""
import os
import tempfile
from collections import Counter

import numpy as np

import gate_ada
import gate_groups as gg

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


rng = np.random.default_rng(7)
DIM = 256


def away(n):
    return gg.unit(rng.normal(size=(n, DIM)))


def seen(person, n, noise=0.9):
    """n looks at one person: their direction and as much else."""
    return gg.unit(person + noise * gg.unit(rng.normal(size=(n, DIM))))


# six people walk: 0-3 on the list with a photo, 4 a guard on no list, 5 on
# the list and seldom here (three faces)
people = away(6)
listed = {"00%d" % i: gg.unit(people[i] + 1.1 * away(1)[0])
          for i in (0, 1, 2, 3, 5)}
listed["009"] = away(1)[0]                    # on the list, never at a gate
faces, truth = [], []
for i, n in ((0, 40), (1, 30), (2, 25), (3, 20), (4, 60), (5, 3)):
    faces.append(seen(people[i], n, 0.6 if i == 5 else 0.9))
    truth += [i] * n
faces, truth = np.concatenate(faces), np.array(truth)
quality = rng.uniform(15, 25, len(faces))
keys = [os.path.join("people", "entrance", "2026-12-21", "%03d.jpg" % i)
        for i in range(len(faces))]

print("-- sorting with no names")
mids, b = gg.group(faces, quality)
check("five people often there, five groups", len(mids), 5)
mixed = [len(set(truth[b == i])) for i in range(len(mids))]
check("  no group holds two people", mixed, [1] * 5)
check("  nearly every face of theirs is in one",
      np.mean(b[truth != 5] >= 0) > 0.95)
check("  the seldom one is in none", set(b[truth == 5]), {-1})
check("nothing to sort: nothing found",
      [len(gg.group(np.zeros((n, DIM), np.float32))[0]) for n in (0, 2)],
      [0, 0])

print("-- whose each group is")
walks, b, found = gg.sort_out(faces, quality, keys, listed, {})
check("the four on the list by name, the guard as nobody",
      (sorted(walks.theirs), Counter(walks.kind)),
      (["000", "001", "002", "003"], Counter(theirs=4, nobody=1)))
right = all(float(walks.theirs["00%d" % i] @ people[i]) > 0.9
            for i in range(4))
check("  each middle is that person", right)
check("the seldom one is found among the faces left over",
      {e: n for e, (_, n) in walks.seldom.items()}, {"005": 3})
one = gg.whose(np.array([people[0]]), [4], np.array(list(listed.values())))
check("four faces are not yet somebody", one[0][1], "unsure")

photos = np.array([gg.unit(people[0] * 0.5 + away(1)[0]),
                   gg.unit(people[0] * 0.5 + away(1)[0])])
near = gg.whose(np.array([people[0]]), [50], photos)
check("like two photos alike: used for nothing", near[0][1], "unsure")
side = away(4)
side = gg.unit(side - (side @ people[0])[:, None] * people[0])
fair = np.concatenate([gg.unit(people[0] * 0.40 + side[:1]), side[1:]])
one = gg.whose(np.array([people[0]]), [50], fair)[0]
check("not so near, but nobody else near: theirs",
      (one[1], one[0], round(one[2], 2)), ("theirs", 0, 0.37))
veil = gg.whose(np.array([people[0]]), [50], photos,
                {0: Counter({1: 4})})
check("  their own OUT punches say which one", veil[0][:2], (1, "theirs"))
check("  not two of them, nor a mix, nor against the photo",
      [gg.whose(np.array([people[0]]), [50], p, {0: Counter(c)})[0][1]
       for p, c in ((photos, {1: 2}), (photos, {0: 2, 1: 3}),
                    (away(2), {1: 5}))],
      ["unsure"] * 3)

print("-- what it is used for")
check("a face of the guard is another's, whoever it is said to be",
      [walks.anothers(seen(people[4], 1, 0.5)[0], "000"),
       walks.anothers(seen(people[1], 1, 0.5)[0], "000"),
       walks.anothers(seen(people[0], 1, 0.5)[0], "000"),
       walks.anothers(away(1)[0], "000")], [True, True, False, False])
refs = walks.references(listed)
check("a reference: the photo and the gates' middle",
      (sorted(refs), min(float(refs["00%d" % i] @ people[i])
                         for i in range(4)) > 0.9,
       round(float(np.linalg.norm(refs["005"])), 3)),
      (["000", "001", "002", "003", "005"], True, 1.0))

codes, rows = gate_ada.everybody(dict(listed, **refs), walks)
named = [gate_ada.name(v, codes, rows) for v in seen(people[4], 20, 0.7)]
check("the guard at the gate is named as nobody",
      {codes[n[0]] for n in named if n}, {""})
named = [gate_ada.name(v, codes, rows) for v in seen(people[2], 20, 0.7)]
check("  a colleague as themselves",
      {codes[n[0]] for n in named if n}, {"002"})
check("without the sorting it is as before",
      gate_ada.everybody(listed)[0], sorted(listed))

with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "g.npz")
    np.savez(path, mids=walks.mids, count=walks.count,
             who=np.array(walks.who), kind=np.array(walks.kind),
             few_who=np.array(list(walks.seldom), str),
             few_mids=np.array([m for m, _ in walks.seldom.values()]),
             few_count=np.array([n for _, n in walks.seldom.values()]))
    back = gg.load(path)
    check("kept and read back the same",
          (sorted(back.theirs), len(back.nobody), back.seldom["005"][1]),
          (sorted(walks.theirs), 1, 3))
    check("no file: None, and the references are as they were",
          gg.load(os.path.join(d, "none.npz")), None)

    print("-- a past day's names are written only when they change")
    path = os.path.join(d, "x", "2026-12-18.csv")
    row = {f: "1" for f in gate_ada.FIELDS}
    check("new, the same again, another", [
        gate_ada.write(path, [row]), gate_ada.write(path, [row]),
        gate_ada.write(path, [row, row])], [True, False, True])

with tempfile.TemporaryDirectory() as d:
    kept, gate_ada.ENTRANCE = gate_ada.ENTRANCE, d
    try:
        with open(os.path.join(d, "2026-12-05.csv"), "w",
                  encoding="utf-8") as fh:
            fh.write("time,recorder,status,stem\n10:00:00,nvr1,unknown,a\n"
                     "10:01:00,nvr1,unknown,b\n10:02:00,nvr1,named,c\n"
                     "10:03:00,cd_nvr2,unknown,d\n")
        os.makedirs(os.path.join(d, "2026-12-05"))
        for stem in "bc":
            open(os.path.join(d, "2026-12-05", stem + ".jpg"), "w").close()
        gone = {os.path.join(d, "2026-12-05", s + ".jpg") for s in "ad"}
        check("a day whose crops are gone keeps the faces it has numbers of",
              [[r["stem"] for r, _ in gate_ada.crops("2026-12-05", p, known)]
               for p, known in ((None, ()), (None, gone), ("", gone))],
              [["b"], ["a", "b", "d"], ["a", "b"]])
        old = {os.path.join(d, "2026-12-03", s) for s in (
            "102502-2_ch06_unknown.jpg", "073957_ch05_unknown.jpg",
            "073957_ch99_unknown.jpg", "x.jpg")}
        rows = gate_ada.crops("2026-12-03", None, old)
        check("  its file gone too: when and where from the crops' names",
              [(r["time"], r["recorder"], r["channel"]) for r, _ in rows],
              [("07:39:57", "nvr1", "5"), ("10:25:02", "cd_nvr2", "6")])
        check("  one campus's alone",
              [r["recorder"] for r, _ in gate_ada.crops(
                  "2026-12-03", "cd_", old)], ["cd_nvr2"])
    finally:
        gate_ada.ENTRANCE = kept

print()
print("ALL PASS" if not fails else "FAILED: %d" % len(fails))
raise SystemExit(1 if fails else 0)
