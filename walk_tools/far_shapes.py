"""The 3D's plants and people as they are drawn from far off (23 Dec 2026).

From "Whole building" a person is ten pixels tall and was drawn with eight thousand triangles, a potted
plant with sixteen thousand: two million triangles a frame, most of them smaller than a pixel. This makes a
light copy of each (edges folded away where the shape changes least, the texture's seams kept), which
twin_rooms.js draws beyond some 14 m; nearer, the full one. Only shapes: the textures are the full ones'.

    python walk_tools/far_shapes.py            -> static/far/far.bin (phones) and static/far/far_hd.bin

Needs numpy only; about five minutes on one core. Run it again only when static/humans or static/plants change.
The files: a 4-byte length, a JSON head, then for each item its positions (int16 within min..max), normals
(int8), uvs (float32 for plants, uint16 for people), colours (uint8, people) and indices (uint16), each
padded to 4 bytes."""
import heapq, json, os, struct, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "static")


def fold(pos, tri, uv, want):
    """The triangles of a lighter shape: an edge's one end is folded onto the other, the cheapest first
    (its quadric error), until `want` are left. Vertices are only chosen among, never moved, so uvs and
    normals stay true. -> an index array into the same vertices."""
    key = {}; cls = np.empty(len(pos), int)
    for i, p in enumerate(np.round(pos, 5).tolist()): cls[i] = key.setdefault(tuple(p), len(key))
    P = np.zeros((len(key), 3)); P[cls] = pos
    T = [list(t) for t in tri.tolist() if len({cls[t[0]], cls[t[1]], cls[t[2]]}) == 3]
    n = len(P); Q = np.zeros((n, 4, 4)); at = [set() for _ in range(n)]; edges = {}
    size = float(np.linalg.norm(pos.max(0) - pos.min(0))) or 1.0
    def plane(a, b, c):
        nn = np.cross(b - a, c - a); L = np.linalg.norm(nn)
        return (nn / L, L / 2) if L > 1e-14 else (None, 0)
    for f, t in enumerate(T):
        c = [cls[k] for k in t]; nn, ar = plane(P[c[0]], P[c[1]], P[c[2]])
        for k in c: at[k].add(f)
        if nn is not None:
            q = np.append(nn, -nn @ P[c[0]]); K = np.outer(q, q) * ar
            for k in c: Q[k] += K
        for i in range(3):
            e = (min(c[i], c[(i + 1) % 3]), max(c[i], c[(i + 1) % 3])); edges.setdefault(e, []).append(f)
    # a border (a leaf's rim, a sleeve's end) is held by a plane standing on it
    for (a, b), fs in edges.items():
        if len(fs) == 1:
            c = [cls[k] for k in T[fs[0]]]; nn, ar = plane(P[c[0]], P[c[1]], P[c[2]])
            if nn is None: continue
            d = P[b] - P[a]; m = np.cross(d, nn); L = np.linalg.norm(m)
            if L < 1e-14: continue
            m /= L; q = np.append(m, -m @ P[a]); K = np.outer(q, q) * float(d @ d) * 0.6
            Q[a] += K; Q[b] += K
    alive = [True] * len(T); live = len(T); ver = [0] * n; heap = []
    H = np.ones(4)
    def cost(u, v):
        H[:3] = P[v]; return float(H @ (Q[u] + Q[v]) @ H) + 1e-7 * float(((P[u] - P[v]) ** 2).sum()) * size
    def push(u):
        nb = set()
        for f in at[u]: nb.update(cls[k] for k in T[f])
        nb.discard(u)
        for v in nb:
            heapq.heappush(heap, (cost(u, v), u, v, ver[u], ver[v])); heapq.heappush(heap, (cost(v, u), v, u, ver[v], ver[u]))
    seen = set()
    for (a, b) in edges:
        for u, v in ((a, b), (b, a)): heapq.heappush(heap, (cost(u, v), u, v, 0, 0))
    while live > want and heap:
        c, u, v, a, b = heapq.heappop(heap)
        if ver[u] != a or ver[v] != b or not at[u]: continue
        both = [f for f in at[u] if any(cls[k] == v for k in T[f])]
        if not both: continue
        # each corner of u (a uv seam splits a point into several) goes onto the corner of v it shares a face with
        go = {}
        for f in both:
            wu = next(k for k in T[f] if cls[k] == u); wv = next(k for k in T[f] if cls[k] == v); go.setdefault(wu, wv)
        rest = [f for f in at[u] if f not in both]; bad = False
        for f in rest:
            wu = next(k for k in T[f] if cls[k] == u)
            if wu not in go: bad = True; break
            q = [P[cls[k]] for k in T[f]]; r = [P[v] if cls[k] == u else P[cls[k]] for k in T[f]]
            n0, _ = plane(*q); n1, _ = plane(*r)
            if n0 is not None and (n1 is None or float(n0 @ n1) < 0.15): bad = True; break
        if bad: continue
        for f in both:
            alive[f] = False; live -= 1
            for k in T[f]: at[cls[k]].discard(f)
        for f in rest:
            T[f] = [go[k] if cls[k] == u else k for k in T[f]]; at[v].add(f)
        at[u] = set(); Q[v] = Q[u] + Q[v]; ver[u] += 1; ver[v] += 1; push(v)
    return np.array([t for f, t in enumerate(T) if alive[f]], int)


def pack(items, path):
    head, body = [], b""
    pad = lambda b: b + b"\0" * (-len(b) % 4)
    for name, pos, nor, uv, col, tri in items:
        used, inv = np.unique(tri.ravel(), return_inverse=True); p = pos[used]; lo, hi = p.min(0), p.max(0); d = np.where(hi > lo, hi - lo, 1)
        q = np.round((p - lo) / d * 65535 - 32768).astype("<i2"); nn = nor[used] / np.maximum(np.linalg.norm(nor[used], axis=1, keepdims=True), 1e-9)
        body += pad(q.tobytes()) + pad(np.round(nn * 127).astype("i1").tobytes()) + pad(uv[used].tobytes())
        if col is not None: body += pad(col[used].tobytes())
        body += pad(inv.astype("<u2").tobytes())
        head.append({"name": name, "v": len(used), "i": int(tri.size), "min": lo.round(6).tolist(), "max": hi.round(6).tolist(), "uv": "u2" if uv.dtype == np.uint16 else "f4", "col": col is not None})
    h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-(len(h)) % 4)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f: f.write(struct.pack("<I", len(h)) + h + body)
    print(path, os.path.getsize(path), "bytes", len(items), "shapes", flush=True)


def people(name, want):
    b = open(os.path.join(STATIC, "humans", name), "rb").read(); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); off = (4 + n + 3) & ~3
    for a in h["atlases"]: off += (a + 3) & ~3
    out = []
    for it in h["items"]:
        def take(dt, cnt):
            nonlocal off
            a = np.frombuffer(b, dt, cnt, off); off += (a.nbytes + 3) & ~3; return a
        v = it["v"]; p = take("<i2", v * 3).reshape(-1, 3); nn = take("i1", v * 3).reshape(-1, 3); uv = take("<u2", v * 2).reshape(-1, 2); c = take("u1", v * 3).reshape(-1, 3)
        i = take("<u4" if it.get("big") else "<u2", it["i"]).astype(int).reshape(-1, 3)
        if it.get("skin"): take("u1", v * 4); take("u1", v * 4)
        if it["pose"] not in ("s", "u"): continue
        lo, hi = np.array(it["min"]), np.array(it["max"]); pos = lo + (p.astype(float) + 32768) / 65535 * (hi - lo)
        t = fold(pos, i, uv, want); print("  ", it["name"], len(i), "->", len(t), flush=True)
        out.append((it["pose"] + ":" + it["name"], pos, nn.astype(float), uv, c, t))
    return out


def plants(want):
    out = []
    for folder, n in want.items():
        d = os.path.join(STATIC, "plants", folder); j = json.load(open(os.path.join(d, folder + ".gltf"))); raw = open(os.path.join(d, j["buffers"][0]["uri"]), "rb").read()
        def acc(k):
            a = j["accessors"][k]; v = j["bufferViews"][a["bufferView"]]; w = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[a["type"]]; dt = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
            return np.frombuffer(raw, dt, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w)
        for node in j["nodes"]:
            if "mesh" not in node: continue
            q = j["meshes"][node["mesh"]]["primitives"][0]; at = q["attributes"]; pos = acc(at["POSITION"]).astype(float); tri = acc(q["indices"]).astype(int).reshape(-1, 3)
            k = next((v for s, v in n.items() if s in node["name"]), 900)
            t = fold(pos, tri, None, k); print("  ", node["name"], len(tri), "->", len(t), flush=True)
            out.append(("p:" + node["name"], pos, acc(at["NORMAL"]).astype(float), acc(at["TEXCOORD_0"]).astype("<f4"), None, t))
    return out


if __name__ == "__main__":
    P = plants({"anthurium": {"": 900}})      # (24 Dec: the trees have their own: make_trees.py)
    pack(people("figures.bin", 750) + P, os.path.join(STATIC, "far", "far.bin"))
    pack(people("figures_hd.bin", 900) + P, os.path.join(STATIC, "far", "far_hd.bin"))
