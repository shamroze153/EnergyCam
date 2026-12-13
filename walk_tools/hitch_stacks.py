"""The long busy runs of a CPU profile (no idle sample for > 120 ms) and what was on the stack in each."""
import sys, json, collections

prof = json.load(open(sys.argv[1]))
nodes = {n["id"]: n for n in prof["nodes"]}; parent = {}
for n in prof["nodes"]:
    for c in n.get("children", []): parent[c] = n["id"]
nm = lambda n: (n["callFrame"]["functionName"] or "(anon)") + ":" + str(n["callFrame"]["lineNumber"] + 1)
t = prof["startTime"]; runs = []; cur = None
for sid, d in zip(prof["samples"], prof["timeDeltas"]):
    t += d; top = nm(nodes[sid])
    if top.startswith("(idle)"):
        if cur and cur["t1"] - cur["t0"] > 120000: runs.append(cur)
        cur = None; continue
    if not cur: cur = {"t0": t, "t1": t, "s": []}
    cur["t1"] = t; cur["s"].append(sid)
t0 = prof["startTime"]
for r in runs:
    c = collections.Counter()
    for sid in r["s"]:
        seen = set(); k = sid
        while k in nodes: seen.add(nm(nodes[k])); k = parent.get(k)
        for s in seen: c[s] += 1
    n = len(r["s"]); app = [(k, v) for k, v in c.most_common(60) if not k.startswith("(") and len(k.split(":")[0]) > 3 and not k.startswith("loop:")]
    print("%6.1fs  %4d ms  " % ((r["t0"] - t0) / 1e6, (r["t1"] - r["t0"]) / 1000) + ", ".join("%s %d%%" % (k, 100 * v // n) for k, v in app[:9]))
