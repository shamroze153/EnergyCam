"""The 3D twin page on its own, http://127.0.0.1:8652 (laptop only) -- for the walk_tools checks.

Serves twin_rooms.page() with this checkout's code and static/ and the 3D photos where
frames/twin has them. Run it in the background, stop it when done:
    python walk_tools/preview.py
TWIN_PORT (an environment variable) serves it on another port; the tools here read the same one.
"""
import http.server, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("TWIN_PORT") or 8652)
os.chdir(HERE); sys.path.insert(0, HERE)


def build(campus="140-H"):
    import importlib, twin_rooms, twin_look, twin_watch
    importlib.reload(twin_rooms); importlib.reload(twin_watch)
    data = twin_rooms.scene(campus=campus)
    try:                           # "Cut the bill": the real bills, a week's share made up
        import campus_bills, cut_bill, karachi_heat as kh
        data["bill"] = cut_bill.data(campus, campus_bills.load(), kh.load(), kh.load_sun(), {"2026-11": 6380.0},
                                     {"share": 0.07, "span": "16–22 Dec"})
    except Exception as e:
        print("no bill:", e)
    try:
        cl = twin_look.clouds(rooms=None)
        data["photos"] = {r: {k: c[k] for k in ("cam", "gw", "gh", "g", "eye", "photo")}
                          for r, c in cl.items() if c.get("photo")}
    except Exception:
        pass                       # (a machine without frames/twin: no 3D photos)
    return twin_rooms.page(data, height=900, phone_height=700)


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.split("?")[0]
        if p.startswith("/app/static/"):
            f = os.path.normpath(os.path.join(HERE, "static", p[12:]))
            if f.startswith(os.path.join(HERE, "static")) and os.path.isfile(f):
                self.send_response(200); self.end_headers()
                self.wfile.write(open(f, "rb").read()); return
        if p in ("/frame", "/frame141"):              # as on the page: in a frame, the live feed on the window round it
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(b'<meta name="viewport" content="width=device-width,initial-scale=1"><body style="margin:0"><iframe src="%s" style="border:0;width:100vw;height:100vh"></iframe>' % (b"/141" if p == "/frame141" else b"/")); return
        if p not in ("/", "/index.html", "/141"):      # /141: 141-C/D's rooms
            self.send_response(404); self.end_headers(); return
        try:
            body, code = build("141-C/D" if p == "/141" else "140-H").encode(), 200
        except Exception:
            import traceback; body, code = ("<pre>" + traceback.format_exc()).encode(), 500
        self.send_response(code); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
