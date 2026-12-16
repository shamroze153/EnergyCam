"""The anonymous demo mode (10 Dec, Shamroze: competitions never name or show
the company -- "a technology company's two office campuses in Karachi").

DEMO_ANON=1 in .env: the page shows "EnergyCam" for the company's name and
logo, "Campus A" / "Campus B" for the campuses, and drops the "141 " in
front of room names. Display only: what is stored, sent or computed is
unchanged, and the address bar still carries the campus code (record the
page, not the browser's bar). A small script on the page rewrites the text
every second, the 3D's and the other components' frames included (they are
the page's own origin); a picture or a canvas label is not text and is not
rewritten -- look before recording.
"""
import json
import os
import re

NAME = "EnergyCam"
# order matters: the longer names first
SWAPS = [
    (r"Disrupt\.com", NAME), (r"DISRUPT WORKPLACE", NAME.upper()),
    (r"Disrupt Workplace", NAME), (r"Disrupt", NAME), (r"DISRUPT", NAME.upper()),
    (r"141-C/D", "Campus B"), (r"141-C%2FD", "Campus B"),
    (r"\b141-[CD]\b", "Campus B"), (r"\b140-H\b", "Campus A"),
    (r"\b141 (?=[A-Z])", ""),
]


def on(live=False):
    """DEMO_ANON from the environment, else from .env (the page asks before
    it has loaded .env). live=True (the page, 16 Dec): the laptop's .env is
    read first on every run -- load_dotenv had put the start's value into
    the environment for good, so turning the demo off (Shamroze: "campus
    name A B araha hy, isko 140H, 141C/D kro") waited for a restart."""
    v = None
    if live and os.path.exists(".env"):
        try:
            from dotenv import dotenv_values
            v = dotenv_values(".env").get("DEMO_ANON")
        except Exception:                                   # noqa: BLE001
            v = None
    if v is None:
        v = os.environ.get("DEMO_ANON")
    if v is None:
        try:
            from dotenv import dotenv_values
            v = dotenv_values(".env").get("DEMO_ANON")
        except Exception:                                   # noqa: BLE001
            v = None
    return str(v or "").strip().lower() in ("1", "on", "true")


def swap(text):
    """The same rewriting in Python (tests, and the logo / page title)."""
    for pat, rep in SWAPS:
        text = re.sub(pat, rep, text)
    return text


def logo_html(color):
    return ('<span style="font-size:1.06rem;font-weight:650;color:%s;'
            'letter-spacing:-.02em;">%s</span>' % (color, NAME))


def script():
    """The page script (a components.html with height 0)."""
    rules = json.dumps([[p, r] for p, r in SWAPS])
    return """<script>
(function(){
  const rules = %s.map(([p, r]) => [new RegExp(p, 'g'), r]);
  function fix(s){ for (const [re, r] of rules) s = s.replace(re, r); return s; }
  function walk(doc){
    if (!doc || !doc.body) return;
    if (doc.title) { const t = fix(doc.title); if (t !== doc.title) doc.title = t; }
    const w = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT);
    let n; while ((n = w.nextNode())) {
      const v = n.nodeValue; if (!v || !/[0-9A-Za-z]/.test(v)) continue;
      const f = fix(v); if (f !== v) n.nodeValue = f;
    }
    doc.querySelectorAll('[title],[aria-label],input[placeholder]').forEach(e => {
      for (const a of ['title', 'aria-label', 'placeholder']) {
        const v = e.getAttribute(a); if (v) { const f = fix(v); if (f !== v) e.setAttribute(a, f); }
      }
    });
    doc.querySelectorAll('iframe').forEach(fr => {
      try { walk(fr.contentDocument); } catch (e) {}
    });
  }
  let top; try { top = window.parent.document; } catch (e) { top = document; }
  walk(top); setInterval(() => walk(top), 700);
})();
</script>""" % rules
