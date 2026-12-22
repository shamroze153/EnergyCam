"""The building at a glance: one tile per room, read by shape and colour.

A table of thirty rows is accurate and nobody reads it. What someone opening
this wants to know is which rooms want attention, and they want to know it
before they have read a single word. So every room is a tile with three things
drawn on it rather than written:

  people     one figure per person, so four people look different from one at
             arm's length
  the unit   an air conditioner badge: lit when running, dim when off, and
             dashed with a question mark while nothing has measured it
  the day    a strip under each tile covering the last eight hours, green where
             the room was occupied and grey where it was not, so "empty since
             eleven" is a shape instead of a sentence

Rooms are grouped by zone and sorted by how much attention they want, and
anything needing action is lifted to the top as well.

    streamlit run rooms_dashboard.py

Connects as energycam_dashboard, which reads and cannot write, via
DASHBOARD_DATABASE_URL in .env. The camera machine's own credential will not
work here by design: it is granted the timestamp column and nothing more.
"""
import hmac
import html
import os
import sys
import time
import warnings
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import streamlit as st


SELF = os.path.abspath(globals().get("__file__") or "rooms_dashboard.py")


def guarded(what, fn, *args, **kwargs):
    """Draw one part of a page; if it fails, say so in one line and carry
    on (26 Nov: one TypeError took the whole hosted Progress tab). The
    traceback goes to the server's log, never onto the page -- it can
    name a file or a person. Streamlit's own rerun and stop pass through
    (they are not Exceptions)."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:                                  # noqa: BLE001
        import traceback
        print(">> %s could not be drawn:\n%s" % (what, traceback.format_exc()),
              file=sys.stderr, flush=True)
        # where, never what: the error's kind and our own file and line
        # (no value from the data), so a phone's screenshot says enough
        ours = [f for f in traceback.extract_tb(e.__traceback__)
                if os.path.dirname(os.path.abspath(f.filename))
                == os.path.dirname(SELF)]
        at = ours[-1] if ours else None
        st.warning("%s could not be drawn just now. The rest of the page "
                   "works; reload in a minute. (%s%s)" % (
                       what, type(e).__name__,
                       " in %s line %d, %s" % (os.path.basename(at.filename),
                                               at.lineno, at.name)
                       if at else ""), icon="⚠️")
        return None




def boot_screen(mode, campus=None, delay=.3):
    """The whole screen while a visit's first run builds the page.

    13 Nov, Shamroze: opening a campus sat on a black screen for seconds, and
    nobody could tell it was loading. So the very first thing a new visit
    paints -- before pandas, plotly and the database are even imported -- is
    this: the name, where it is taking you, a few lines that change while it
    works, and a moving bar. It covers the page until the page is built, and
    comes in after a third of a second so a quick page never flickers.
    Colours are its own: the palette further down is not loaded yet.
    17 Dec night: in disrupt.com's look (brand.py) -- its type, the line
    in its serif, the bar its horizon.
    """
    import brand
    p = ({"page": "#f5f6f8", "text": "#0f172a", "muted": "#64748b",
          "line": "#e3e7ee"} if mode == "light" else
         {"page": "#1a1e25", "text": "#f3f5f8", "muted": "#aab3c0",
          "line": "#363d48"})
    p.update(font=brand.FONT, serif=brand.SERIF, imp=brand.FONT_IMPORT,
             bar=brand.BAR, sand=brand.brand(mode))
    where = ("Opening %s" % campus) if campus else "Opening both campuses"
    lines = ["Counting people on every camera&hellip;",
             "Reading the air conditioners&hellip;",
             "Adding up today&rsquo;s electricity&hellip;",
             "Finding the rooms worth a look&hellip;"]
    stack = "".join(
        "<span style='position:absolute;left:0;right:0;opacity:0;"
        "animation:ecline 8s %.1fs infinite'>%s</span>" % (i * 2.0, line)
        for i, line in enumerate(lines))
    return (
        "<style>%(imp)s@keyframes ecin{to{opacity:1}}"
        "@keyframes ecslide{0%%{transform:translateX(-100%%)}"
        "100%%{transform:translateX(260%%)}}"
        "@keyframes ecline{0%%,2%%{opacity:0;transform:translateY(6px)}"
        "6%%,22%%{opacity:1;transform:none}26%%,100%%{opacity:0}}"
        "@keyframes ecpulse{50%%{opacity:.45}}"
        ".ecboot b{font-weight:500;color:%(sand)s}</style>"
        "<div class='ecboot' style='position:fixed;inset:0;z-index:999990;"
        "background:%(page)s;"
        "display:flex;align-items:center;justify-content:center;opacity:0;"
        "animation:ecin .35s %(delay)ss forwards;font-family:%(font)s;"
        "-webkit-font-smoothing:antialiased'>"
        "<div style='width:min(460px,86vw);text-align:center;color:%(muted)s'>"
        "<div style='font-size:.72rem;letter-spacing:.34em;font-weight:600;"
        "color:%(sand)s;animation:ecpulse 2.4s ease-in-out infinite'>"
        "DISRUPT.COM &middot; WORKPLACE</div>"
        "<div style='font-family:%(serif)s;font-size:1.7rem;font-weight:400;"
        "letter-spacing:-.02em;color:%(text)s;margin:16px 0 8px'>%(where)s"
        "</div>"
        "<div style='font-family:%(serif)s;font-style:italic;font-size:1.02rem;"
        "line-height:1.5'>%(punch)s</div>"
        "<div style='position:relative;height:1.4em;margin:20px 0 14px;"
        "font-size:.82rem'>%(stack)s</div>"
        "<div style='height:2px;border-radius:2px;overflow:hidden;"
        "background:%(line)s'><div style='width:38%%;height:100%%;"
        "border-radius:2px;background:%(bar)s;animation:ecslide 1.15s "
        "ease-in-out infinite'></div></div>"
        "</div></div>" % dict(p, where=where, stack=stack,
                              punch=punch_line(), delay="%g" % delay))


# 3 Dec (Shamroze: "jb b kch kholo same opening line ati ... punch line
# change honi chayye"): a different line each time the page opens
PUNCH_LINES = (
    "Every room, every few minutes &mdash; from the cameras already on the "
    "walls. No badges, no sensors.",
    "Who is in, which ACs run, and what it costs &mdash; live.",
    "An AC cooling an empty room is money walking out. Let&rsquo;s catch it.",
    "Measured, not guessed: what no camera sees is said, never assumed.",
    "Your campus at a glance &mdash; people, space and power, room by room.",
    "Meeting rooms as they are really used, not as they were booked.",
    "Smarter space, cooler rupees.",
    "The office, counted quietly: rooms and teams, never a ranking of people.",
    "Today&rsquo;s office, live &mdash; and where tomorrow&rsquo;s savings "
    "are hiding.",
)
# 17 Dec night (Shamroze: "disrupt.com ki theme ... 5 tagline ... sab kuch
# jab hum alag karte hain to ye kyun nahi"): five in disrupt.com's voice,
# on the curtain with the rest and one a day on the front door
BRAND_LINES = (
    "We do everything differently. <b>Why not the office?</b>",
    "We don&rsquo;t guess who&rsquo;s in. <b>We count.</b>",
    "Built on evidence: <b>every room, every AC, every rupee.</b>",
    "Operators run ventures on evidence. <b>Now the building does too.</b>",
    "We engineer ventures. <b>This time, the venture is our own office.</b>",
)
PUNCH_LINES = PUNCH_LINES + BRAND_LINES


def punch_line():
    import random
    return random.choice(PUNCH_LINES)


def brand_footer(mode):
    """The page's signature (20 Dec): disrupt.com's horizon as a hairline,
    the wordmark in its serif, the day's line in its voice, and what the
    product is in plain international words."""
    import brand
    from datetime import date as _d
    line = BRAND_LINES[_d.today().toordinal() % len(BRAND_LINES)]
    muted = "#8a94a6" if mode == "light" else "#8d97a7"
    ink = "#0f172a" if mode == "light" else "#f3f5f8"
    return (
        "<div style='margin:48px auto 8px;max-width:760px;text-align:center;"
        "font-family:%s'><div style='height:1px;background:%s;opacity:.7;"
        "margin-bottom:18px'></div><div style='font-family:%s;font-size:"
        "17px;color:%s;letter-spacing:-.01em'>Disrupt.com <span style='"
        "color:%s;font-family:%s;font-size:11px;letter-spacing:.28em;"
        "margin-left:6px'>WORKPLACE</span></div><div style='font-family:%s;"
        "font-style:italic;font-size:14px;color:%s;margin:6px 0 4px'>%s"
        "</div><div style='font-size:11.5px;color:%s'>Occupancy, cooling and "
        "energy, read from the cameras already on the walls &middot; no "
        "camera picture leaves the building unblurred</div></div>"
        % (brand.FONT, brand.HORIZON, brand.SERIF, ink, muted, brand.FONT,
           brand.SERIF, muted,
           line.replace("<b>", "<b style='color:%s;font-weight:500'>"
                        % brand.brand(mode)), muted))


def opening_note(mode, what):
    """A small note at the top while a tab builds (1 Dec, Shamroze: "jab
    kuch khule to show ho raha ho ke khul raha hai"): "Opening <tab>..." and
    the curtain's moving bar, over the old page, gone when the tab has
    drawn (it lives in _BOOT, which every way out of the page clears)."""
    dark = mode == "dark"
    what = str(what).replace("&", "&amp;").replace("<", "&lt;")
    return (
        "<style>@keyframes ecslide2{0%%{transform:translateX(-100%%)}"
        "100%%{transform:translateX(260%%)}}@keyframes ecin2{to{opacity:1}}"
        "</style><div role='status' style='position:fixed;top:12px;left:50%%;"
        "transform:translateX(-50%%);z-index:999991;background:%s;color:%s;"
        "border-radius:14px;padding:10px 20px 9px;min-width:230px;"
        "max-width:86vw;box-shadow:0 12px 32px -12px rgba(0,0,0,.45);"
        "font:600 14px 'Geist',system-ui,-apple-system,'Segoe UI',Roboto,"
        "sans-serif;"
        "text-align:center;opacity:0;animation:ecin2 .2s .12s forwards'>"
        "Opening %s&hellip;<div style='height:3px;border-radius:3px;"
        "overflow:hidden;background:rgba(127,127,127,.22);margin-top:8px'>"
        "<div style='width:38%%;height:100%%;border-radius:3px;background:"
        "linear-gradient(90deg,#2b45ff,#f3d5ba,#ff8a3d);animation:ecslide2 "
        "1.15s ease-in-out infinite'></div></div></div>"
        % ("#2a303a" if dark else "#ffffff", "#f0efec" if dark else "#0b0b0b",
           what))


def skeleton_html(height, words):
    """A grey shimmering block of the size of what is coming, with a line
    saying what is being built (10 Dec: a page is never blank). Light on
    either theme; still for a reader who asked for less motion."""
    words = str(words).replace("&", "&amp;").replace("<", "&lt;")
    return (
        "<style>@keyframes ecshim{0%%{background-position:120%% 0}"
        "100%%{background-position:-20%% 0}}"
        "@media (prefers-reduced-motion:reduce){.ec-skel{animation:none"
        " !important}}</style>"
        "<div class='ec-skel' role='status' style='height:%dpx;"
        "border-radius:16px;display:flex;align-items:center;"
        "justify-content:center;text-align:center;padding:0 24px;"
        "font:600 14px system-ui,-apple-system,Segoe UI,Roboto,sans-serif;"
        "color:rgba(127,127,127,.95);background:linear-gradient(100deg,"
        "rgba(127,127,127,.10) 30%%,rgba(127,127,127,.22) 50%%,"
        "rgba(127,127,127,.10) 70%%);background-size:250%% 100%%;"
        "animation:ecshim 1.4s linear infinite'>%s</div>" % (height, words))


try:                       # the anonymous demo mode (anon_demo, DEMO_ANON=1)
    import anon_demo as _anon
    ANON = _anon.on(live=True)
except Exception:                                           # noqa: BLE001
    ANON = False
# 20 Dec (Shamroze: "messy lagta"): the sidebar starts folded -- the tray
# along the top is the same list; the arrow at the left still opens it
st.set_page_config(page_title=_anon.NAME if ANON else "Disrupt Workplace",
                   layout="wide", page_icon="🏢",
                   initial_sidebar_state="collapsed")
if ANON:
    import streamlit.components.v1 as _anon_c
    _anon_c.html(_anon.script(), height=0)
# The look a visit opens in, the toggle at the top still switching it
# (17 Dec night, Shamroze: "dashboard bhi dark hi achha lag raha tha";
# 20 Dec: "bht dark by default ... thori light krna mobile p ajeeb lagti" --
# light by default, and the dark one lifted to a dim slate).
DEFAULT_THEME = "light"
# Only a visit's first run: the half-minute refresh and a click on a tab
# rerun with the old page still on screen, and need no curtain.
_BOOT = st.empty()
if not st.session_state.get("_booted"):
    st.session_state["_booted"] = True
    # Straight after the password door there is no flicker to avoid: the
    # door's form is what would show, so the curtain comes at once.
    _BOOT.markdown(boot_screen(st.query_params.get("theme", DEFAULT_THEME),
                               st.query_params.get("campus"),
                               0 if st.session_state.pop("_from_door", False)
                               else .3),
                   unsafe_allow_html=True)
elif st.session_state.get("view") and (st.session_state.get("view")
                                       != st.session_state.get("_drawn_view")):
    # a tab clicked: say at once that it is opening (above)
    _BOOT.markdown(opening_note(st.query_params.get("theme", DEFAULT_THEME),
                                st.session_state["view"]),
                   unsafe_allow_html=True)
st.session_state["_drawn_view"] = st.session_state.get("view")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import psycopg2  # noqa: E402

# pandas prefers SQLAlchemy and says so once per query. Four lines every time
# the page refreshes is how a real message gets missed, and the connection
# works: these are plain SELECTs against psycopg2, which is what the loop
# uses too.
warnings.filterwarnings(
    "ignore", message="pandas only supports SQLAlchemy connectable",
    category=UserWarning)
import yaml  # noqa: E402
from streamlit_autorefresh import st_autorefresh  # noqa: E402

# 3 Dec: rooms.yaml (111 KB) is read by a dozen helpers on every page, each
# with yaml.safe_load. PyYAML's wheels carry the C parser (libyaml): 0.02 s
# a read against 0.16 s, the same SafeLoader rules and so the same data.
if getattr(yaml, "__with_libyaml__", False):
    def _fast_safe_load(stream):
        return yaml.load(stream, Loader=yaml.CSafeLoader)  # noqa: S506
    yaml.safe_load = _fast_safe_load


def _fresh_modules(here=None, modules=None, state=None):
    """Load this project's own modules as they are on disk now.

    Streamlit reruns this script on every visit, but a module it imported
    on an earlier run stays in memory. On 12 Nov the cloud app pulled a
    rooms_dashboard.py that called analysis_view.cooled_while_empty with
    seven arguments while still holding yesterday's analysis_view, which
    took five -- every page showed a TypeError until the app was rebooted.
    The fix then reloaded a fixed list of fourteen modules -- and on 26 Nov
    08:19 the hosted Progress tab stopped the same way: the new script
    called productivity_view.top_html with an argument the old, still
    loaded productivity_view did not take, and it was not on the list.

    So no list: each run looks at the time of every .py file of the app,
    and on a process's first run, or when any of them changed since the
    last look, lets go of ALL of the app's loaded modules, so each is read
    again on its next import -- together, so none keeps the old copy of
    another. They are plain pandas code; reading them again costs a
    moment, once per change. Returns the names let go.
    """
    import glob
    # The tests run this half of the file through exec, with no __file__.
    here = here or os.path.dirname(SELF)
    modules = sys.modules if modules is None else modules
    state = vars(sys) if state is None else state
    now = {}
    for f in glob.glob(os.path.join(here, "*.py")):
        try:
            now[os.path.abspath(f)] = os.path.getmtime(f)
        except OSError:
            pass
    if state.get("_energycam_files") == now:
        return []
    gone = []
    for name, mod in list(modules.items()):
        f = getattr(mod, "__file__", None)
        if name == "__main__" or not f:
            continue
        f = os.path.abspath(f)
        if f in now and f != SELF:
            modules.pop(name, None)
            gone.append(name)
    state["_energycam_files"] = now
    return sorted(gone)


_fresh_modules()

from schedule import (AFTER_HOURS, DAY_NAMES, WEEKEND, WORKING,  # noqa: E402
                      describe, split_by_period, wait_before_reporting)
import come_back  # noqa: E402  (22 Dec: which rooms are done for the day)
import overview  # noqa: E402  (the front pages: welcome and campus overview)
import nav_sections  # noqa: E402  (9 Dec: six sections, each a row of chips)

PKT = timezone(timedelta(hours=5))

# The loop beats every five minutes. Two missed beats is a real gap rather than
# a slow cycle, and past that nothing here should be acted on: the tiles would
# still be sitting in their last known state, looking perfectly current.
# The loop beats once a minute, so three missed beats is something to say
# out loud. This used to allow eleven, which was two missed beats when the
# loop beat every five minutes -- the same judgement, at the new cadence.
STALE_AFTER_MINUTES = 3

SNAPSHOT_DIR = "snapshots"

STRIP_HOURS = 8
STRIP_SLOTS = 96                      # five minutes each

# A day is the window a person actually reasons in: "nobody came in before
# eleven", "it emptied at seven". Eight hours is right for a tile at a glance,
# and far too short for the question of what a room's day looks like.
DETAIL_HOURS = 24
DETAIL_SLOTS = 288                    # five minutes each, again

# Two palettes, one set of meanings. The same red means the same thing in
# both; only the surface under it changes. They live together here because
# they were scattered through the file as literals, and a colour you cannot
# find is a colour you cannot change -- which is how a page ends up half dark
# and half white.
#
# Dark is the default: this page is read in the evening, when the rooms empty,
# and a mostly-white screen at nine at night is one people stop opening. Light
# is for daylight, a projector, and anyone printing it.

THEMES = {
    # The neutrals and the blue of the front pages (overview.TOKENS), so a
    # view opened from the overview does not change colour under the reader.
    # Blue is people; green is fine; red and amber are the two grades of
    # "go and check", always with words beside them.
    # 17 Dec night: overview.TOKENS' cooler neutrals, here too
    # 20 Dec: a dim slate, not near-black (it looked odd on phones)
    "dark": {
        "page": "#1a1e25", "surface": "#232831", "sunken": "#2a303a",
        "line": "#363d48", "text": "#f3f5f8", "muted": "#aab3c0",
        "faint": "#7f8898",
        "band": "#1f242c", "band_line": "#323843", "band_text": "#f0efec",
        "room_fill": "#262c35", "ac_on": "#0ca30c", "ac_off": "#747a84",
        "slot_occupied": "#3987e5", "slot_empty": "#343b46",
        "slot_unknown": "#545b67", "slot_none": "#2a3039",
        "rank_bar": "#d03b3b", "good_bg": "#1f3324", "good_line": "#2f5236",
        "good_fg": "#8fdc8f",
        "ink": {
            "Red":   {"bg": "#3a2427", "fg": "#f4a3a1", "edge": "#5a3236",
                      "bar": "#d03b3b"},
            "Amber": {"bg": "#3a3122", "fg": "#f4cd7c", "edge": "#5c4a28",
                      "bar": "#fab219"},
            "Green": {"bg": "#1f3324", "fg": "#8fdc8f", "edge": "#2f5236",
                      "bar": "#0ca30c"},
            "Cool":  {"bg": "#1f2d3e", "fg": "#9cc3f2", "edge": "#2d4868",
                      "bar": "#3987e5"},
            "Fault": {"bg": "#2a2e35", "fg": "#b3b8c0", "edge": "#3b404a",
                      "bar": "#747a84"},
        },
    },
    "light": {
        "page": "#f5f6f8", "surface": "#ffffff", "sunken": "#f1f3f6",
        "line": "#e3e7ee", "text": "#0f172a", "muted": "#64748b",
        "faint": "#94a3b8",
        "band": "#0b0b0b", "band_line": "#0b0b0b", "band_text": "#f0efec",
        "room_fill": "#ffffff", "ac_on": "#0ca30c", "ac_off": "#9a998f",
        "slot_occupied": "#2a78d6", "slot_empty": "#e1e0d9",
        "slot_unknown": "#c3c2b7", "slot_none": "#f0efec",
        "rank_bar": "#d03b3b", "good_bg": "#eef7ee", "good_line": "#c9e6c9",
        "good_fg": "#006300",
        "ink": {
            "Red":   {"bg": "#fdf0f0", "fg": "#9b2c2c", "edge": "#efc4c4",
                      "bar": "#d03b3b"},
            "Amber": {"bg": "#fdf6e7", "fg": "#8a5209", "edge": "#ecd6a6",
                      "bar": "#eda100"},
            "Green": {"bg": "#eef7ee", "fg": "#006300", "edge": "#c9e6c9",
                      "bar": "#0ca30c"},
            "Cool":  {"bg": "#edf3fa", "fg": "#184f95", "edge": "#bcd3e8",
                      "bar": "#2a78d6"},
            "Fault": {"bg": "#eef1f5", "fg": "#475569", "edge": "#dde2ea",
                      "bar": "#94a3b8"},
        },
    },
}

# Rebound by use_theme() before anything draws. Module level because Streamlit
# reruns the whole script on every interaction: there is no state to carry
# between runs, so the globals are set once per run and every drawing function
# reads whichever palette is in force.
PAGE = SURFACE = SUNKEN = LINE = TEXT = MUTED = FAINT = ""
BAND = BAND_LINE = BAND_TEXT = ROOM_FILL = AC_ON = AC_OFF = ""
RANK_BAR = GOOD_BG = GOOD_LINE = GOOD_FG = NO_DATA = ""
SLOT_INK = {}
INK = {}

# The campus and theme every internal link carries. Filled in by the page
# once it has read the address; empty while only the helpers are loaded.
LINK_BASE = {}


def use_theme(mode):
    global PAGE, SURFACE, SUNKEN, LINE, TEXT, MUTED, FAINT
    global BAND, BAND_LINE, BAND_TEXT, ROOM_FILL, AC_ON, AC_OFF
    global RANK_BAR, GOOD_BG, GOOD_LINE, GOOD_FG, SLOT_INK, NO_DATA, INK
    t = THEMES.get(mode, THEMES["dark"])
    PAGE, SURFACE, SUNKEN = t["page"], t["surface"], t["sunken"]
    LINE, TEXT, MUTED, FAINT = t["line"], t["text"], t["muted"], t["faint"]
    BAND, BAND_LINE, BAND_TEXT = t["band"], t["band_line"], t["band_text"]
    ROOM_FILL, AC_ON, AC_OFF = t["room_fill"], t["ac_on"], t["ac_off"]
    RANK_BAR, GOOD_BG = t["rank_bar"], t["good_bg"]
    GOOD_LINE, GOOD_FG = t["good_line"], t["good_fg"]
    SLOT_INK = {"occupied": t["slot_occupied"], "empty": t["slot_empty"],
                "unknown": t["slot_unknown"]}
    NO_DATA = t["slot_none"]
    INK = t["ink"]


use_theme("dark")

RANK = {"Red": 0, "Amber": 1, "Cool": 2, "Fault": 3, "Green": 4}

# How long somebody sits in a room with the unit off before it is worth
# mentioning. Short enough to matter, long enough that walking in and not
# having switched it on yet is not a fault.
COLD_AFTER_MINUTES = 30
# Inside first, outside last, and the channels that show nothing at the very
# end. A zone not listed here still appears, sorted after these, so adding a
# campus does not mean remembering to come back and edit this.
ZONE_ORDER = ["Offices", "H offices", "Entrance", "H entrance", "Basement",
              "Cafe & common", "H common", "Server rooms",
              "Outside & plant", "H perimeter", "Unused"]

# 1 Dec (Shamroze: "sab kuch bahut hang hota ... 3d hang"): every tab reran
# the whole page every 30 s -- the 3D rebuilt its scene, the Presence page
# its board -- and a run takes 5-20 s, so a tap waited behind a refresh.
# Only the live views refresh now, once a minute (the loop writes every
# five); the rest stay as drawn until something on them is touched.
LIVE_VIEWS = (None, "Today", "Overview", "Rooms", "One room", "Monitor")
# (7 Dec: a link straight to a tab has it in the address before the session;
# the 3D opened by ?view=3D was rebuilt by this a minute later)
if (st.session_state.get("view") or st.query_params.get("view")) \
        in LIVE_VIEWS:
    st_autorefresh(interval=60000, key="rooms_refresh")


def _setting(name):
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.getenv(name)


# 3 Dec: the energy-only edition (DISRUPT_EDITION=energy in .env or the
# hosted secrets) -- for a demo or a competition: the rooms, the ACs, the
# meters, the savings and the 3D, and nothing about people as people: no
# attendance machines, no departments' hours, no Progress or Management
# pages, no camera stills. The presence work stays private until Shamroze
# says otherwise (memory: presence is confidential).
EDITION = str(_setting("DISRUPT_EDITION") or "full").strip().lower()
ENERGY_ONLY = EDITION == "energy"
PEOPLE_VIEWS = ("Management Preview", "Progress", "Look at the rooms")


from dotenv import load_dotenv  # noqa: E402
load_dotenv()

# The dashboard reads with its own credential, not the camera machine's.
# energycam_app holds SELECT on the timestamp column alone -- enough to confirm
# its writes land, not enough to reconstruct who was in which room. That is the
# point of the split, so the answer to the permission error it raises here is a
# second credential, never a wider grant on the first.
DATABASE_URL = _setting("DASHBOARD_DATABASE_URL") or _setting("DATABASE_URL")
USING_APP_CREDENTIAL = not _setting("DASHBOARD_DATABASE_URL")
DB_SSLMODE = _setting("DB_SSLMODE") or "require"


def why_unreachable(e):
    """Name the cause from the driver's text, without repeating the text.

    Withholding the message entirely was the cautious choice and the wrong
    one. It carries the host, the user and the database name, so it cannot
    be printed -- but what it *says* is the only thing that separates a
    wrong password from a role that was never created from a host that does
    not resolve, and those have completely different answers. Three deploys
    were spent guessing between them.

    So the text is read and thrown away, and only the verdict is shown.
    """
    text = str(e).lower()
    if "password authentication failed" in text:
        return ("The password was refused. Either it is not the one this"
                " role has, or the role does not exist -- PostgreSQL"
                " answers both the same way, on purpose. Check with:"
                "\n\n    SELECT rolname FROM pg_roles"
                " WHERE rolname LIKE 'energycam%';")
    if "does not exist" in text:
        return ("The role or the database named in the connection string"
                " does not exist. If the roles were never created, that is"
                " sql/02_roles.sql, then sql/04_rooms.sql for the grants.")
    if "tenant or user not found" in text:
        return ("The pooler does not know this user. Through the pooler the"
                " user name is role.projectref -- the role, a dot, then the"
                " project's reference -- not the bare role name.")
    if "circuit breaker" in text:
        return ("The pooler has stopped accepting this login for a few"
                " minutes after too many failed attempts. Wait five minutes;"
                " if it comes back, the password is wrong.")
    if "could not translate host name" in text or "nodename nor" in text:
        return ("The host name does not resolve: either this machine is not"
                " on the internet right now, or the address is mistyped."
                " Check the internet first -- the camera cable carries no"
                " internet, only the Wi-Fi does.")
    if ("network is unreachable" in text or "no route to host" in text
            or "unreachable network" in text or "10051" in text
            or "10065" in text):
        return ("This machine cannot reach the internet right now. The camera"
                " cable carries no internet; check that the Wi-Fi is on and"
                " connected. The page tries again by itself every thirty"
                " seconds.")
    if ("max client" in text or "emaxconn" in text or "too many clients" in text
            or "remaining connection slots" in text):
        return ("The database has too many connections open at once. Close"
                " any extra copies of this page -- each open tab asks for its"
                " own -- and it clears within a minute.")
    if ("server closed the connection" in text or "connection reset" in text
            or "connection abort" in text or "could not receive data" in text
            or "eof detected" in text or "10053" in text or "10054" in text):
        return ("The connection dropped part way: the internet blinked, or the"
                " database restarted. It usually comes back by itself; this"
                " page tries again every thirty seconds.")
    if "timeout" in text or "timed out" in text:
        return ("Nothing answered in time. From a host, this is usually"
                " Supabase's direct address, which answers only on IPv6 --"
                " use the Session pooler string instead.")
    if "connection refused" in text:
        return ("The host answered and refused the port. Check the port in"
                " the string: the pooler is not always 5432.")
    if "pg_hba" in text or "ssl" in text:
        return ("The server refused the connection's settings. DB_SSLMODE"
                " should be \"require\".")
    return ("The driver gave no cause this page recognises. Running the"
            " same connection string from the office machine will show the"
            " message in full, where it is safe to read.")


def masked_text(e, url):
    """The driver's own words, with everything that identifies the database
    taken out.

    The verdict above is a guess from the text; this is the text. With the
    host, the user, the password and any address replaced by stars, what
    is left -- "Network is unreachable", "max clients reached" -- says what
    went wrong and nothing about where the database lives, so it can be
    shown, photographed and pasted into a chat.
    """
    import re
    from urllib.parse import unquote, urlparse

    text = " ".join(str(e).split())
    secrets = []
    try:
        parts = urlparse(url or "")
        for part in (parts.hostname, parts.username, parts.password,
                     (parts.path or "").lstrip("/")):
            if part:
                secrets += [part, unquote(part)]
        if parts.username:
            secrets += unquote(parts.username).split(".")
    except ValueError:
        pass
    keep = {"postgres"}          # the default database: it names nothing
    for secret in sorted({x for x in secrets if x and len(x) >= 3
                          and x not in keep}, key=len, reverse=True):
        text = text.replace(secret, "***")
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "*.*.*.*", text)
    text = re.sub(r"\b(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{0,4}\b", "*:*",
                  text)
    text = re.sub(r"[\w.-]+\.supabase\.(?:co|com)", "***", text)
    return text[:400]


def connection_hint(url):
    """Why this probably failed, without printing the credential.

    The message on its own is correct and useless: it withholds the
    driver's text because that text carries the host, the user and the
    database name, and this page gets photographed. But "unreachable" sends
    somebody hunting through firewall rules when the actual cause is
    usually one of two things, and both are visible from here without
    revealing anything.

    The first is a connection string that was never filled in -- the
    example from the documentation pasted whole, dots and all. The second
    only happens when hosted: Supabase's direct host answers on IPv6, and a
    host that is IPv4-only cannot reach it however correct the password is.
    The pooler address is the same database over IPv4.
    """
    if not url:
        return ("\n\nNo connection string is set at all. On this machine that"
                " is DASHBOARD_DATABASE_URL in .env; when hosted it goes in"
                " the host's secrets, never in the repository.")
    if "..." in url:
        return ("\n\nThe connection string still has `...` in it, so it is"
                " the example from the documentation rather than the real"
                " one. Copy the DASHBOARD_DATABASE_URL line out of .env on"
                " the office machine and paste that value instead.")
    if ".supabase.co" in url and "pooler" not in url:
        return ("\n\nIf this page is hosted rather than on the office"
                " machine: Supabase's direct host answers on IPv6 and most"
                " hosts only speak IPv4, which fails exactly like a wrong"
                " password. Use the Session pooler string from Supabase ->"
                " Project Settings -> Database instead, keeping the"
                " energycam_dashboard role.")
    return ""


_LOCK_SVG = (
    "<svg width='24' height='24' viewBox='0 0 24 24' fill='none' "
    "stroke='#fff' stroke-width='2' stroke-linecap='round' "
    "stroke-linejoin='round' aria-hidden='true'><rect x='4.5' y='10.5' "
    "width='15' height='10' rx='2.5'/><path d='M8 10.5V7.5a4 4 0 0 1 8 0v3'/>"
    "<circle cx='12' cy='15.5' r='1.2' fill='#fff' stroke='none'/></svg>")


def door_css(mode, whole_page=False):
    """The look of a password door: one card, the box, a real button.

    whole_page is the front door, drawn before the page's own chrome: it
    also sets the page's background and holds everything to the card's
    width in the middle. The Progress door sits inside a drawn page and
    styles only its own card (the form that holds a password box).
    """
    t = THEMES.get(mode) or THEMES["light"]
    # found by the box's label, which stays when the eye shows the word (the
    # box's type turns to text then, and the door lost its look)
    card = "div[data-testid='stForm']:has(input[aria-label='Password'])"
    page = ""
    if whole_page:
        page = (
            ".stApp{background:%(page)s;}"
            "header[data-testid='stHeader']{display:none!important;}"
            "div[data-testid='stMainBlockContainer'],.block-container"
            "{max-width:452px!important;padding:11vh 16px 3rem!important;}"
            "div[data-testid='stElementContainer']:has(> div[data-testid="
            "'stEmpty']),div[data-testid='stElementContainer']:has(div["
            "data-testid='stMarkdownContainer'] > style:only-child)"
            "{display:none!important;}" % t)
    # 20 Dec evening (Shamroze: "presentable lage"): the first page anybody
    # sees, in disrupt.com's touch -- Geist and Source Serif, the horizon as
    # the card's top line, the sand for the name, an ink lock and button.
    import brand
    sand = brand.BRAND_DARK if mode == "dark" else brand.BRAND_LIGHT
    return (
        "<style>" + brand.FONT_IMPORT + page + (
        "%(card)s{max-width:420px;margin:3vh auto 0;padding:32px 28px 22px"
        "!important;background:" + brand.BAR + " top/100%% 3px no-repeat,"
        "%(surface)s;border:1px solid %(line)s"
        "!important;border-radius:22px!important;box-shadow:0 1px 2px "
        "rgba(0,0,0,.05),0 18px 40px -18px rgba(0,0,0,.28);}"
        ".door-head{text-align:center;margin:0 0 18px;font-family:"
        + brand.FONT.replace("%", "%%") + ";}"
        ".door-lock{width:52px;height:52px;border-radius:16px;margin:0 auto "
        "14px;display:flex;align-items:center;justify-content:center;"
        "background:%(text)s;box-shadow:0 10px 22px -12px rgba(15,23,42,.6);}"
        ".door-lock svg{color:%(surface)s;stroke:%(surface)s;}"
        ".door-lock svg circle{fill:%(surface)s;}"
        ".door-brand{font-size:10.5px;letter-spacing:.32em;font-weight:700;"
        "color:" + sand + "!important;}"
        ".door-title{font-family:" + brand.SERIF.replace("%", "%%") + ";"
        "font-size:25px;font-weight:600;color:%(text)s!important;"
        "margin:8px 0 6px;letter-spacing:-.01em;}"
        ".door-note{font-size:13.5px;line-height:1.5;color:%(muted)s"
        "!important;}"
        "%(card)s [data-testid='stTextInputRootElement'],"
        "%(card)s div[data-baseweb='input']{background:%(sunken)s!important;"
        "border:1.5px solid %(line)s!important;border-radius:13px!important;"
        "min-height:50px;transition:border-color .15s,box-shadow .15s;}"
        "%(card)s [data-testid='stTextInputRootElement']:focus-within,"
        "%(card)s div[data-baseweb='input']:focus-within{border-color:#3987e5"
        "!important;box-shadow:0 0 0 4px rgba(57,135,229,.18)!important;}"
        "%(card)s input{font-size:16px!important;color:%(text)s!important;"
        "-webkit-text-fill-color:%(text)s!important;background:transparent"
        "!important;caret-color:#3987e5;letter-spacing:.04em;}"
        "%(card)s input::placeholder{color:%(muted)s!important;"
        "-webkit-text-fill-color:%(muted)s!important;letter-spacing:0;}"
        "%(card)s button[aria-label*='assword'] svg,"
        "%(card)s [data-testid='stTextInputRootElement'] button svg"
        "{fill:%(muted)s!important;color:%(muted)s!important;}"
        "%(card)s [data-testid='InputInstructions']{display:none!important;}"
        "%(card)s div[data-testid='stFormSubmitButton'] button{width:100%%;"
        "min-height:50px;margin-top:6px;border:none!important;"
        "border-radius:13px!important;background:%(text)s!important;"
        "box-shadow:0 10px 22px -14px rgba(15,23,42,.8);transition:transform "
        ".12s,filter .12s,box-shadow .12s;}"
        "%(card)s div[data-testid='stFormSubmitButton'] button:hover"
        "{transform:translateY(-1px);filter:brightness(1.15);box-shadow:0 14px"
        " 26px -14px rgba(43,69,255,.55);}"
        "%(card)s div[data-testid='stFormSubmitButton'] button:active"
        "{transform:translateY(0);filter:brightness(.97);}"
        "%(card)s div[data-testid='stFormSubmitButton'] button p"
        "{color:%(surface)s!important;font-weight:650!important;font-size:"
        "15.5px!important;letter-spacing:.01em;font-family:"
        + brand.FONT.replace("%", "%%") + ";}"
        ".door-hint{text-align:center;font-size:12px;color:%(muted)s"
        "!important;margin-top:2px;font-family:"
        + brand.FONT.replace("%", "%%") + ";}"
        ".door-hint kbd{font:600 11px system-ui,sans-serif;padding:1px 6px;"
        "border:1px solid %(line)s;border-bottom-width:2px;border-radius:6px;"
        "background:%(sunken)s;color:%(text)s;}"
        "%(card)s [data-testid='stAlert']{margin-top:4px;}"
        "%(card)s [data-testid='stAlert'] > div{background:%(wrong_bg)s"
        "!important;border:1px solid %(wrong_edge)s!important;"
        "border-radius:12px!important;}"
        "%(card)s [data-testid='stAlert'] p{color:%(wrong_fg)s!important;"
        "font-size:13.5px;}"
        "</style>") % dict(t, card=card, wrong_bg=t["ink"]["Red"]["bg"],
                           wrong_fg=t["ink"]["Red"]["fg"],
                           wrong_edge=t["ink"]["Red"]["edge"])
    ).replace("</style>", door_eye_css(card) + "</style>")


# 1 Dec (Shamroze: "pw wali jagah ... jo eye dalte wo dalo"): Streamlit's
# eye in the box is a small grey icon font glyph -- on a phone easy to miss,
# and where the icon font does not load it is the word "visibility" or
# nothing. Drawn here instead: an eye of its own and "Show" / "Hide" beside
# it, on a light blue button, whatever the font.
_EYE = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' "
        "viewBox='0 0 24 24' fill='none' stroke='%233987e5' "
        "stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E"
        "%3Cpath d='M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z'/%3E"
        "%3Ccircle cx='12' cy='12' r='3'/%3E{slash}%3C/svg%3E")


def door_eye_css(card):
    """The password box's own Show / Hide button (above)."""
    show = "%s button[aria-label='Show password']" % card
    hide = "%s button[aria-label='Hide password']" % card
    return (
        "%s,%s{display:inline-flex!important;align-items:center;gap:5px;"
        "width:auto!important;min-width:78px;height:36px;padding:0 12px"
        "!important;margin-right:6px;border:none!important;border-radius:10px"
        "!important;background:rgba(57,135,229,.13)!important;cursor:pointer;}"
        "%s [data-testid='stIconMaterial'],%s [data-testid='stIconMaterial']"
        "{font-size:0!important;width:18px;height:18px;display:inline-block;"
        "background:url(\"%s\") center/18px no-repeat;}"
        "%s [data-testid='stIconMaterial']{background-image:url(\"%s\");}"
        "%s::after{content:'Show';font:700 12.5px system-ui,sans-serif;"
        "color:#3987e5;}"
        "%s::after{content:'Hide';font:700 12.5px system-ui,sans-serif;"
        "color:#3987e5;}"
        % (show, hide, show, hide, _EYE.format(slash=""), hide,
           _EYE.format(slash="%3Cpath d='M3 3l18 18'/%3E"), show, hide))


def door_head(title, note, brand="DISRUPT WORKPLACE"):
    """The card's top: a lock, the name, what is behind the door."""
    return ("<div class='door-head'><div class='door-lock'>%s</div>"
            "<div class='door-brand'>%s</div><div class='door-title'>%s</div>"
            "<div class='door-note'>%s</div></div>"
            % (_LOCK_SVG, html.escape(brand), html.escape(title),
               html.escape(note)))


def password_door(mode, key, title, note, wanted, whole_page=False,
                  button="Unlock"):
    """A password door; True once the word typed is the one wanted.

    25 Nov, Shamroze: "password jab daalte hain to Enter wala koi button
    nahi aata" -- on a phone there is no Enter to see, and Streamlit's own
    "Press Enter to apply" hides inside the box. So the box sits in a form
    with a real button under it, and Enter still opens it (a form submits
    on Enter). The word is compared with compare_digest, as before: the
    time it takes says nothing about how much of it was right.
    """
    st.markdown(door_css(mode, whole_page), unsafe_allow_html=True)
    with st.form(key, border=False, enter_to_submit=True):
        st.markdown(door_head(title, note), unsafe_allow_html=True)
        typed = st.text_input("Password", type="password",
                              key=key + "_typed",
                              label_visibility="collapsed",
                              placeholder="Password")
        try:
            pressed = st.form_submit_button(button + "  →",
                                            type="primary", width="stretch")
        except TypeError:
            pressed = st.form_submit_button(button + "  →",
                                            type="primary",
                                            use_container_width=True)
        st.markdown("<div class='door-hint'><kbd>Enter ↵</kbd> on the "
                    "keyboard works too</div>", unsafe_allow_html=True)
        slot = st.empty()
    if not typed:
        if pressed:
            slot.error("Type the password first.")
        return False
    # 17 Dec audit: guessing is limited over every visitor (door_tries)
    import door_tries
    rest = door_tries.resting()
    if rest:
        slot.error("Too many wrong passwords. The door opens again in "
                   "%d min." % max(1, -(-rest // 60)))
        return False
    if same_word(typed, wanted):
        return True
    if pressed:                  # a rerun with the old word is not a new try
        door_tries.wrong()
    slot.error("That is not the password. Try again.")
    return False


def same_word(a, b):
    """hmac.compare_digest on the words' UTF-8 bytes: on str it raises for
    anything outside ASCII (3 Dec: a phone's curly quote or an Urdu letter
    showed a traceback instead of "That is not the password")."""
    return hmac.compare_digest(str(a).encode("utf-8"),
                               str(b).encode("utf-8"))


def guard():
    """Ask for the shared word before any of this is drawn.

    On the office network the page needs no door: whoever is on the WiFi is
    already in the building. Put it somewhere reachable from home and that
    stops being true, and what is behind it is not a chart of kilowatts --
    it is which rooms people sat in, what time each of them arrived and what
    time they left, grouped by department. That is a record about identified
    people at work, and the whole of it is one URL away from anyone the URL
    reaches. It can also now be written to: the meter and solar readings go
    in from this page.

    So the door is here, in the application, rather than left to whatever
    the host offers. A host's own sharing settings may be the better lock
    where they exist, but they are not everywhere and they are not ours;
    this works wherever the page is put.

    Set DASHBOARD_PASSWORD -- in Streamlit's secrets when hosted, in .env on
    the laptop. Unset means no door, which is right for a machine on the
    office desk and wrong for anything with a public address, so the page
    says which one it is rather than being quietly open.

    What this is not: a login. There are no accounts and no record of who
    looked, so it keeps out passers-by and search engines, not a colleague
    who has been told the word. For anything stronger the host's own viewer
    list is the answer.
    """
    wanted = _setting("DASHBOARD_PASSWORD")
    if not wanted:
        return
    if st.session_state.get("let_in"):
        return
    # Every link on these pages loads a fresh page, and a fresh page is a
    # fresh session that has never seen the password: "Enter campus" asked
    # for it again, every time (12 Nov). So the door, once opened, writes a
    # ticket into the address -- derived from the word, so changing the word
    # voids every ticket -- and every link on the page carries it on.
    ticket = st.query_params.get("k")
    # 17 Dec audit: a ticket lasts this week and the last, not for ever --
    # a link that once leaked (a forwarded message, a shared screenshot)
    # stops opening the page within two weeks
    now_ = time.time()
    if ticket and any(same_word(ticket, entry_ticket(wanted, now_ - k * WEEK))
                      for k in (0, 1)):
        st.session_state["let_in"] = True
        return

    _BOOT.empty()                     # the curtain must not hide the door
    # Both campuses' door (19 Nov: "whatever I open says 140-H" -- this
    # was the first thing every phone saw, whichever campus it opened).
    mode = st.query_params.get("theme", DEFAULT_THEME)
    if password_door(mode if mode in THEMES else DEFAULT_THEME, "front_door",
                     # non-breaking hyphens: "141-" and "C/D" on two
                     # lines on a phone (25 Nov)
                     "Disrupt · 140‑H and 141‑C/D",
                     "Who is in, which air conditioners run, and what it "
                     "costs — live from the cameras.", wanted,
                     whole_page=True, button="Enter"):
        st.session_state["let_in"] = True
        st.query_params["k"] = entry_ticket(wanted)
        # The page takes seconds to build, and meanwhile the door's form
        # stayed on screen without its look: the curtain again, over it.
        st.session_state["_booted"] = False
        st.session_state["_from_door"] = True
        st.rerun()
    st.stop()


WEEK = 7 * 86400


def entry_ticket(word, when=None):
    """What the address carries once the password has been given: keyed by
    the word and the ISO week (17 Dec), so a new word voids every link and
    an old link runs out by itself."""
    import hashlib
    week = time.strftime("%G-%V", time.gmtime(time.time() if when is None
                                              else when))
    return hmac.new(str(word).encode("utf-8"),
                    ("energycam entry " + week).encode("ascii"),
                    hashlib.sha256).hexdigest()[:20]


def current_ticket():
    """The ticket to put on every link, or None where there is no door."""
    wanted = _setting("DASHBOARD_PASSWORD")
    return entry_ticket(wanted) if wanted else None


guard()


# ----------------------------------------------------------------- loading

# The rooms and their money, shared with the weekly mail (18 Nov): what a
# room's units draw, how many it has, and the rest of rooms.yaml's reading.
import ledger_data  # noqa: E402
from ledger_data import (floor_level, sizes_text, tons_of,  # noqa: E402,F401
                         unit_count, unit_rating, units_column)


def work_hours():
    """The office day from rooms.yaml's hours, as (10.0, 20.0)."""
    op = (load_hours() or {}).get("operations", {}) or {}

    def h(t, default):
        try:
            a, b = str(t).split(":")[:2]
            return int(a) + int(b) / 60.0
        except (ValueError, AttributeError):
            return default
    return h(op.get("start", "10:00"), 10.0), h(op.get("end", "20:00"), 20.0)


def private_now(spec, now):
    """Whether "15:00,20:00" (a room's private hours) covers now, Karachi;
    several windows are "15:00,20:00,06:00,07:00" (ledger_data.rooms_frame,
    3 Dec: only the first pair was read, so a second window -- which
    room_loop.parse_private allows -- was ignored on the page).

    The loop's own rule, room_loop.is_private, without importing the loop
    (and OpenCV with it) into the page.
    """
    if not isinstance(spec, str) or "," not in spec:
        return False
    times = [t.strip() for t in spec.split(",")]
    m = now.hour * 60 + now.minute
    for a_, b_ in zip(times[0::2], times[1::2]):
        try:
            a, b = (int(t.split(":")[0]) * 60 + int(t.split(":")[1])
                    for t in (a_, b_))
        except ValueError:
            continue
        if (a <= m < b) if a <= b else (m >= a or m < b):
            return True
    return False


@st.cache_data(ttl=900, show_spinner=False)
def load_usual(rooms_key, today_iso, workdays=5):
    """Each room's usual day over the last few working days, for the floors.

    Cached a quarter of an hour: it walks every room through five days of
    history, and the answer moves by the day, not by the minute.
    """
    import floors_view as fv
    op_days = [d.strip().lower()[:3] for d in
               (load_hours() or {}).get("operations", {}).get(
                   "days", ["mon", "tue", "wed", "thu", "fri"])]
    today = pd.Timestamp(today_iso).tz_localize(PKT)
    days = []
    for back in range(1, 15):
        d = today - pd.Timedelta(days=back)
        if DAY_NAMES[d.weekday()] in op_days:
            days.append(d)
        if len(days) == workdays:
            break
    days.sort()
    if not days:
        return {}, 0
    try:
        history = load_history()
        beats = load_beats(days[0] - pd.Timedelta(minutes=15),
                           days[-1] + pd.Timedelta(days=1, minutes=15))
    except psycopg2.Error:
        return {}, 0
    first = history["timestamp"].min() if len(history) else None
    days = [d for d in days if first is None or d >= first.normalize()
            .tz_convert(PKT) - pd.Timedelta(days=1)]
    return fv.usual_days(history, list(rooms_key), days, beats), len(days)


@st.cache_data(ttl=60, show_spinner=False)
def load_unwatched(path="rooms.yaml"):
    """Units no camera watches, per campus: (units, tons).

    The directors' rooms, the data centre, a guest room: on the bill, never
    on a camera. The live panel counts them into the campus's total so its
    "the cameras can read 2 of 57" is the real 57.
    """
    out = {}
    for item in yaml.safe_load(open(path)).get("unwatched_units") or []:
        tons = item.get("ac_tons") or []
        tons = tons if isinstance(tons, list) else [tons]
        units, total = out.get(item.get("campus"), (0, 0.0))
        out[item.get("campus")] = (units + len(tons),
                                   total + sum(float(t) for t in tons))
    return out


@st.cache_data(ttl=20, show_spinner=False)
def load_rooms_config(path="rooms.yaml"):
    """Every room in rooms.yaml, one row each (ledger_data.rooms_frame)."""
    return ledger_data.rooms_frame(path)


@st.cache_data(ttl=20, show_spinner=False)
def load_assumptions(path="rooms.yaml"):
    return yaml.safe_load(open(path)).get("assumptions", {})


@st.cache_data(ttl=20, show_spinner=False)
def load_hours(path="rooms.yaml"):
    return yaml.safe_load(open(path)).get("hours")


@st.cache_data(ttl=20, show_spinner=False)
def load_state():
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE, connect_timeout=10)
    try:
        latest = pd.read_sql_query(
            "SELECT DISTINCT ON (room) room, status, people, empty_since,"
            " ac_state, %s, timestamp"
            " FROM room_events ORDER BY room, timestamp DESC"
            % units_column(conn), conn)
        # Only changes are written, so "no event" means "no change", not
        # "nobody looked". A room empty since Friday has no row inside a
        # twenty-five hour window at all, and the day strip drew its whole
        # night as unwatched -- which is the opposite of the truth, and
        # precisely the hours this system exists to watch. So each room also
        # brings the last event before the window: the state it was in when
        # the window opened. One extra row per room, and the night reads as
        # the empty building it was.
        recent = pd.read_sql_query(
            "(SELECT timestamp, room, status, people, ac_state"
            "   FROM room_events"
            "  WHERE timestamp >= now() - interval '%d hours')"
            " UNION ALL "
            "(SELECT DISTINCT ON (room) timestamp, room, status, people,"
            "        ac_state"
            "   FROM room_events"
            "  WHERE timestamp < now() - interval '%d hours'"
            "  ORDER BY room, timestamp DESC)"
            " ORDER BY room, timestamp"
            % (DETAIL_HOURS + 1, DETAIL_HOURS + 1), conn)
        beat = pd.read_sql_query(
            "SELECT max(timestamp) AS last_beat FROM heartbeat", conn)
        # Every beat in the window, not only the last one. The last beat
        # says whether the loop is alive now; these say which quarter hours
        # it was alive for, which is what separates "the building was empty"
        # from "nobody was looking". Timestamps only -- the table holds
        # nothing else.
        beats = pd.read_sql_query(
            "SELECT timestamp FROM heartbeat"
            " WHERE timestamp >= now() - interval '%d hours'"
            " ORDER BY timestamp" % (DETAIL_HOURS + 1), conn)
    finally:
        conn.close()
    for column in ("empty_since", "timestamp"):
        latest[column] = pd.to_datetime(latest[column], utc=True)
    recent["timestamp"] = pd.to_datetime(recent["timestamp"], utc=True)
    beats["timestamp"] = pd.to_datetime(beats["timestamp"], utc=True)
    # a renamed room's old rows under its name now (rooms.yaml `was:`)
    latest = ledger_data.carry_over(latest, latest=True)
    recent = ledger_data.carry_over(recent)
    return (latest, recent, pd.to_datetime(beat["last_beat"].iloc[0], utc=True),
            beats["timestamp"].tolist())


@st.cache_data(ttl=60, show_spinner=False)
def load_coverage(days=7):
    """How much of the last week anything was actually watching.

    Every pattern on this page is drawn from recorded changes, and a change is
    only recorded while the loop is running. A laptop that goes home at seven
    produces a heatmap whose nights are blank -- and a blank night looks
    exactly like an empty one. The figure is read from the heartbeat, which is
    the only thing that says "something was awake", and is shown next to the
    patterns so nobody reads a gap as a finding.
    """
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE, connect_timeout=10)
    try:
        beats = pd.read_sql_query(
            "SELECT timestamp FROM heartbeat"
            " WHERE timestamp >= now() - interval '%d days'"
            " ORDER BY timestamp" % days, conn)
    finally:
        conn.close()
    if beats.empty:
        return 0.0, days * 24.0
    stamps = pd.to_datetime(beats["timestamp"], utc=True)
    # The loop beats every five minutes, so each beat vouches for the ten
    # minutes around it and no more. Counting distinct ten-minute windows
    # rather than beats means a loop restarting in circles cannot inflate it.
    #
    # Counted in elapsed seconds, not in epoch integers. That shortcut has now
    # produced a wrong answer three times in this file: pandas 3 converts a
    # timestamp series to int64 in MICROseconds while Timestamp.value is
    # nanoseconds, so dividing by a nanosecond constant silently collapses
    # everything into one bucket. Seventy hours of coverage came out as
    # eighteen minutes, and nothing raised.
    elapsed = (stamps - stamps.min()).dt.total_seconds()
    windows = (elapsed // 600).nunique()
    return windows * 10.0 / 60.0, days * 24.0


@st.cache_data(ttl=60, show_spinner=False)
def load_daily_coverage(days=28):
    """Hours watched on each day, from the heartbeat.

    A day with no coverage and a day with nothing wrong look identical on a
    calendar, and only one of them is good news. Counted in distinct
    ten-minute windows so a loop restarting in circles cannot inflate it, and
    in elapsed seconds rather than epoch integers -- pandas 3 hands back
    microseconds where this file has twice assumed nanoseconds.
    """
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE, connect_timeout=10)
    try:
        beats = pd.read_sql_query(
            "SELECT timestamp FROM heartbeat"
            " WHERE timestamp >= now() - interval '%d days'"
            " ORDER BY timestamp" % days, conn)
    finally:
        conn.close()
    if beats.empty:
        return {}
    local = to_local(pd.to_datetime(beats["timestamp"], utc=True))
    frame = pd.DataFrame({"day": local.dt.date,
                          "slot": (local.dt.hour * 6 + local.dt.minute // 10)})
    return (frame.drop_duplicates().groupby("day").size() / 6.0).to_dict()


def _history_between(start, end):
    """Every row in [start, end), as load_history gives them."""
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE, connect_timeout=10)
    try:
        df = pd.read_sql_query(
            "SELECT timestamp, room, status, people, ac_state, %s"
            " FROM room_events WHERE timestamp >= %%s AND timestamp < %%s"
            " ORDER BY room, timestamp" % units_column(conn), conn,
            params=(start.to_pydatetime(), end.to_pydatetime()))
    finally:
        conn.close()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    return ledger_data.carry_over(df)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _history_past(start_iso, end_iso):
    """The finished days' rows: they do not change, so six hours."""
    return _history_between(pd.Timestamp(start_iso), pd.Timestamp(end_iso))


@st.cache_data(ttl=60, show_spinner=False)
def _history_recent(start_iso):
    """Today's rows, a minute old at most."""
    return _history_between(pd.Timestamp(start_iso),
                            pd.Timestamp.now(tz="UTC") + pd.Timedelta(hours=1))


# Where the kept days end and the minute-fresh part begins: ten minutes
# before midnight, so a pass that ends just after midnight with a row
# stamped just before it is still read.
HISTORY_SPLIT = pd.Timedelta(minutes=10)


def load_history(days=28):
    """Every row of the last `days` days, ordered by room and time.

    18 Nov: this read a month of rows -- 79,000, three seconds -- and read it
    all again every minute, on every tab that asked. Now the finished days
    are read once and kept, and only today's rows each minute.
    """
    now = pd.Timestamp.now(tz=PKT)
    split = (now.normalize() - HISTORY_SPLIT).tz_convert("UTC")
    first = (now - pd.Timedelta(days=days)).normalize().tz_convert("UTC")
    parts = []
    if first < split:
        parts.append(_history_past(first.isoformat(), split.isoformat()))
    parts.append(_history_recent(split.isoformat()))
    df = pd.concat([p for p in parts if len(p)] or parts, ignore_index=True)
    df = df[df["timestamp"] >= (now - pd.Timedelta(days=days)).tz_convert(
        "UTC")]
    # Rooms in the database's own order (its collation, not Python's), as
    # the one query gave them; within a room, by time.
    rank = {}
    for name in df["room"]:
        rank.setdefault(name, len(rank))
    order = df["room"].map(rank)
    return (df.assign(_r=order).sort_values(["_r", "timestamp"],
                                             kind="stable")
            .drop(columns="_r").reset_index(drop=True))


# ------------------------------------------------------------------ wording

def to_local(series):
    """Series.tz_convert converts the index; the values need .dt."""
    return series.dt.tz_convert("Asia/Karachi")


def minutes_since(when, now):
    if pd.isna(when):
        return None
    return (now - when).total_seconds() / 60.0


def spell(minutes):
    """Forty-five minutes reads as a number; three hours should not."""
    if minutes is None:
        return "—"
    minutes = int(minutes)
    # "reported -1 min ago". The heartbeat is written by the machine at
    # 140-H and this page may be running somewhere else entirely, so the
    # two clocks are not the same clock and a minute of disagreement is
    # ordinary. A negative age is that disagreement, not a reading from
    # the future, and printing it as one makes the whole badge look broken.
    if minutes <= 0:
        return "under a min"
    if minutes < 60:
        return "%d min" % minutes
    hours, rest = divmod(minutes, 60)
    return "%dh" % hours if rest == 0 else "%dh %02dm" % (hours, rest)


def run_started(recent, room, now):
    """When the room's present state began.

    Every change is a row, including a change in how many people are in the
    room, so a room occupied all afternoon has many consecutive occupied rows.
    The start of the state is the first of that run, not the last.
    """
    mine = recent[recent["room"] == room].sort_values("timestamp")
    if mine.empty:
        return pd.NaT
    statuses = mine["status"].tolist()
    stamps = mine["timestamp"].tolist()
    started, current = stamps[-1], statuses[-1]
    for index in range(len(statuses) - 2, -1, -1):
        if statuses[index] != current:
            break
        started = stamps[index]
    return started


def unit_off_started(recent, room):
    """When the room's unit was first read off in its present run of offs.

    11 Dec (Shamroze: "141C cafe 11 ghante se off ... ye possible nahi"):
    the "unit off for" line took the time people had been in the room --
    the cafe, full since 09:13 -- while its towers had run until 17:30. A
    row with no reading (None) ends the run: an off nobody saw is not
    counted as off. NaT when the last reading is not an off.
    """
    if "ac_state" not in recent.columns:
        return pd.NaT
    mine = recent[recent["room"] == room].sort_values("timestamp")
    states = mine["ac_state"].tolist()
    stamps = mine["timestamp"].tolist()
    if not states or states[-1] != "off":
        return pd.NaT
    started = stamps[-1]
    for index in range(len(states) - 2, -1, -1):
        if states[index] != "off":
            break
        started = stamps[index]
    return started


def grade(row, now, hours=None):
    """Colour, headline and the line under it, from occupancy and the unit.

    Four outcomes rather than three once a unit has been calibrated:

      unit on, people           in use, nothing to do
      unit on, empty a while    waste, and that is the whole point
      unit off, empty           ideal -- and emphatically not a room to send
                                anybody to, which the old rule did
      unit off, people a while  the opposite problem: somebody sitting in a
                                room whose cooling is off, which nobody hears
                                about until they complain

    Where the unit has not been calibrated its state is None and the first
    pair collapse into the old behaviour, which is what every room does today.
    """
    if row["status"] == "unknown" or pd.isna(row["status"]):
        if pd.isna(row["timestamp"]):
            return "Fault", "Not sampled", "the loop has not reached it"
        return "Fault", "No answer", "camera did not reply"

    unit = row["ac_state"] if pd.notna(row.get("ac_state")) else None

    if row["status"] == "occupied":
        people = int(row["people"]) if pd.notna(row["people"]) else 0
        headline = "%d in here" % people
        if unit == "off" and row.get("has_unit"):
            sitting = minutes_since(row.get("occupied_since"), now)
            # How long the unit itself has been read off (11 Dec: it was
            # the people's time). A row built without it keeps the old rule.
            off_for = (minutes_since(row.get("unit_off_since"), now)
                       if "unit_off_since" in row else sitting)
            both = (min(sitting, off_for)
                    if sitting is not None and off_for is not None else None)
            if both is not None and both >= COLD_AFTER_MINUTES:
                return "Cool", headline, ("unit off for %s \u2014 faulty, or"
                                          " nobody switched it on"
                                          % spell(off_for))
        return "Green", headline, row["caption"]

    empty = minutes_since(row["empty_since"], now)
    if unit == "off":
        # Empty and already off. Sending somebody to check this room is the
        # one thing this system must not do: it is the room that got it right.
        return "Green", "Empty %s" % spell(empty), "unit already off"
    headline = "Empty %s" % spell(empty)
    # The same wait the loop uses, from the same file, so this page and the
    # alerts can never disagree about which rooms want attention.
    threshold = come_back.sooner(
        wait_before_reporting(row["empty_after"], now, hours), row.get("room"),
        row["empty_since"], unit == "on")
    if not threshold or empty is None:
        return "Green", headline, row["caption"]
    if empty >= threshold * 2:
        return "Red", headline, "long past %d min — check the AC" % threshold
    if empty >= threshold:
        return "Amber", headline, "past %d min — check the AC" % threshold
    return "Green", headline, row["caption"]


# ------------------------------------------------------------------ drawing

PERSON = ('<g transform="translate({x},{y})" fill="{c}">'
          '<circle cx="5" cy="5" r="4.6"/>'
          '<path d="M5 11C1.7 11 0 13.6 0 17.2V26h10v-8.8C10 13.6 8.3 11 5 11z"/>'
          '</g>')

def slot_states(recent, room, now, hours=STRIP_HOURS, slots=STRIP_SLOTS,
                since=None):
    """What each five-minute slot of the window held, oldest first.

    One source of truth: the strip under a room and the hours counted up at
    the top are the same arithmetic, so they cannot drift apart and start
    telling different stories about the same afternoon.
    """
    mine = recent[recent["room"] == room]
    if mine.empty:
        return [None] * slots
    start = since if since is not None else now - pd.Timedelta(hours=hours)
    states = mine["status"].tolist()
    # Seconds from the window start on both sides. Doing this in epoch
    # integers looks tidier and is a trap: in pandas 3 a Series of timestamps
    # converts to int64 in microseconds while Timestamp.value is nanoseconds,
    # so the two scales differ by a thousand. Nothing raises -- every mark
    # lands past every event, every slot takes the last known state, and the
    # strip comes out one convincing block of a single colour. A wrong picture
    # that looks right is worse than one that fails.
    stamps = (mine["timestamp"] - start).dt.total_seconds().to_numpy()
    span = (now - start).total_seconds()
    marks = np.linspace(0, span, slots, endpoint=False)
    where = np.searchsorted(stamps, marks, side="right") - 1
    return [None if i < 0 else states[i] for i in where]


def slot_people(recent, room, now, slots, since, until=None):
    """People in each five-minute slot: the count written, 0 when empty,
    None when nobody was watching, "later" for a slot still to come.

    until: where the strip ends; the whole day (Shamroze, 12 Nov: "the full
    24 hours, not a line that stops at now"). Without it, now.
    """
    end = until if until is not None else now
    span = (end - since).total_seconds()
    marks = np.linspace(0, span, slots, endpoint=False)
    later = marks >= (now - since).total_seconds()
    mine = recent[recent["room"] == room]
    if mine.empty:
        return ["later" if f else None for f in later]
    stamps = (mine["timestamp"] - since).dt.total_seconds().to_numpy()
    where = np.searchsorted(stamps, marks, side="right") - 1
    status, people = mine["status"].tolist(), mine["people"].tolist()
    out = []
    for k, i in enumerate(where):
        if later[k]:
            out.append("later")
        elif i < 0:
            out.append(None)
        elif status[i] == "occupied":
            p = people[i]
            out.append(int(p) if p is not None and p == p and p > 0 else 1)
        elif status[i] == "empty":
            out.append(0)
        else:
            out.append(None)
    return out


# Shamroze, 12 Nov, on One room's strip: few people red -- little movement --
# more people another colour, and the count on it.
HEADCOUNT = {"light": [(1, "#e5484d"), (2, "#f59e0b"), (4, "#5cc27a"),
                       (7, "#1f8a4c")],
             "dark": [(1, "#f0666b"), (2, "#f5a524"), (4, "#4fb873"),
                      (7, "#2fa862")]}


def headcount_colour(n, mode):
    """1 red, 2-3 amber, 4-6 light green, 7+ dark green."""
    colour = None
    for least, c in HEADCOUNT.get(mode, HEADCOUNT["dark"]):
        if n >= least:
            colour = c
    return colour


def _h12(h):
    h = int(h) % 24
    return "12am" if h == 0 else "12pm" if h == 12 else str(h % 12)


def people_strip(people, since, mode, height=26):
    """One room's day: the strip in headcount colours, each hour's most
    people written above it, an hour-by-hour 12-hour clock below, and a key.
    """
    n = len(people)
    if not n:
        return ""
    t = THEMES[mode]
    start = since.tz_convert("Asia/Karachi")
    rects = []
    for i, p in enumerate(people):
        at = start + pd.Timedelta(minutes=5 * i)
        if p == "later":
            fill, what = t["page"], "not yet"
        elif p is None:
            fill, what = NO_DATA, "not watched"
        elif p == 0:
            fill, what = SLOT_INK.get("empty", NO_DATA), "empty"
        else:
            fill = headcount_colour(p, mode)
            what = "%d %s" % (p, "person" if p == 1 else "people")
        rects.append('<rect x="%d" y="0" width="1.02" height="6" fill="%s">'
                     '<title>%s · %s</title></rect>'
                     % (i, fill, at.strftime("%I:%M %p").lstrip("0"), what))
    # Where now is, on a strip that runs the whole day.
    first_later = next((i for i, p in enumerate(people) if p == "later"),
                       None)
    now_mark = ('<rect x="%.2f" y="0" width="0.6" height="6" fill="%s">'
                '<title>now</title></rect>' % (first_later, t["text"])
                if first_later else "")
    strip = ('<svg viewBox="0 0 %d 6" preserveAspectRatio="none" style="width:'
             '100%%;height:%dpx;border-radius:5px;display:block;border:1px '
             'solid %s;box-sizing:border-box">%s%s</svg>'
             % (n, height, t["line"], "".join(rects), now_mark))
    hours = -(-n // 12)
    cells, axis = [], []
    for h in range(hours):
        chunk = [p for p in people[h * 12:(h + 1) * 12]
                 if p is not None and p != "later"]
        most = max(chunk) if chunk else None
        width = min(12, n - h * 12) / n * 100
        if most is None:
            text, colour = "", t["faint"]
        elif most == 0:
            text, colour = "&middot;", t["faint"]
        else:
            text, colour = str(most), headcount_colour(most, mode)
        cells.append('<span style="width:%.4f%%;text-align:center;font-size:'
                     '.72rem;font-weight:750;color:%s" title="most people, '
                     '%s to %s">%s</span>'
                     % (width, colour, _h12(start.hour + h),
                        _h12(start.hour + h + 1), text))
        axis.append('<span class="%s" style="position:absolute;left:%.4f%%;'
                    'transform:translateX(%s)">%s</span>'
                    % ("" if (start.hour + h) % 3 == 0 else "ax-minor",
                       h * 12 / n * 100, "0" if h == 0 else "-50%",
                       _h12(start.hour + h)))
    axis.append('<span style="position:absolute;right:0">%s</span>'
                % _h12(start.hour + hours))
    key = "".join(
        '<span style="display:inline-flex;align-items:center;gap:5px">'
        '<i style="width:12px;height:10px;border-radius:2px;background:%s;'
        'display:inline-block;box-shadow:inset 0 0 0 1px %s"></i>%s</span>'
        % (c, t["line"], label)
        for c, label in [(headcount_colour(1, mode), "1 person"),
                         (headcount_colour(2, mode), "2–3"),
                         (headcount_colour(4, mode), "4–6"),
                         (headcount_colour(7, mode), "7+"),
                         (SLOT_INK.get("empty", NO_DATA), "empty"),
                         (NO_DATA, "not watched"),
                         (t["page"], "not yet")])
    return (
        '<style>.ps{container-type:inline-size}@container (max-width:720px)'
        '{.ps .ax-minor{display:none}}</style><div class="ps">'
        '<div style="display:flex;margin:4px 0 2px">%s</div>%s'
        '<div style="position:relative;height:16px;font-size:.66rem;'
        'color:%s;margin-top:3px">%s</div>'
        '<div style="display:flex;flex-wrap:wrap;gap:14px;font-size:.7rem;'
        'color:%s;margin-top:6px">%s<span>· numbers above: the most people '
        'in that hour</span></div></div>'
        % ("".join(cells), strip, t["muted"], "".join(axis), t["muted"],
           key))


# The AC line under the people line (Shamroze, 13 Nov: "I can't tell whether
# the AC was running or off while the room sat empty -- how do I judge how
# long the power was wasted?"). Blue running with people in; running with
# nobody in is red in stripes -- the "go and switch it off" red, striped so it
# never reads as the one-person red of the line above; grey off. Where no
# camera reads the unit the same colours come paler: the energy figures'
# assumption (on from settling in to the last one leaving), shown as one.
def ac_inks(mode):
    t = THEMES.get(mode, THEMES["dark"])
    cool, crit = t["ink"]["Cool"]["bar"], t["rank_bar"]
    return {"on": (cool, 1.0), "waste": ("url(#acw)", 1.0),
            "off": (t["slot_empty"], 1.0), "unread": (t["slot_unknown"], 1.0),
            "assumed": (cool, 0.42), "assumed_waste": ("url(#acw)", 0.45),
            "assumed_off": (t["slot_empty"], 1.0)}, crit


AC_WHAT = {"on": "AC running, people in", "waste": "AC running, nobody in",
           # "not read" read as "the camera was off" (Shamroze, 13 Nov:
           # "cameras don't switch off"). They don't: the camera answered
           # and its picture of the unit could not be trusted -- the lights
           # changed under the calibration, or the room before 13 Nov
           # 10:39, when one unit astray refused the whole room.
           "off": "AC off",
           "unread": "camera on, but the unit could not be read",
           "assumed": "AC taken as running, people in",
           "assumed_waste": "AC taken as running, nobody in",
           "assumed_off": "AC taken as off"}


def ac_strip(slots, since, mode, basis, read, count, height=16):
    """The room's AC over the same day as people_strip, slot for slot."""
    import energy_rooms as er
    if not slots:
        return ""
    t = THEMES.get(mode, THEMES["dark"])
    inks, crit = ac_inks(mode)
    start = since.tz_convert("Asia/Karachi")
    rects = []
    for i, s in enumerate(slots):
        at = (start + pd.Timedelta(minutes=5 * i)).strftime("%I:%M %p")
        if s == "later":
            fill, op, what = t["page"], 1.0, "not yet"
        elif s is None:
            fill, op, what = NO_DATA, 1.0, "not watched"
        else:
            (fill, op), what = inks[s], AC_WHAT[s]
        rects.append('<rect x="%d" y="0" width="1.02" height="6" fill="%s" '
                     'fill-opacity="%.2f"><title>%s · %s</title></rect>'
                     % (i, fill, op, at.lstrip("0"), what))
    first_later = next((i for i, s in enumerate(slots) if s == "later"), None)
    now_mark = ('<rect x="%.2f" y="0" width="0.6" height="6" fill="%s"/>'
                % (first_later, t["text"]) if first_later else "")
    svg = ('<svg viewBox="0 0 %d 6" preserveAspectRatio="none" style="width:'
           '100%%;height:%dpx;border-radius:5px;display:block;border:1px solid '
           '%s;box-sizing:border-box"><defs><pattern id="acw" width="3" '
           'height="6" patternUnits="userSpaceOnUse" patternTransform='
           '"rotate(35)"><rect width="3" height="6" fill="%s"/><rect width="1.1"'
           ' height="6" fill="%s" fill-opacity=".55"/></pattern></defs>%s%s'
           '</svg>' % (len(slots), height, t["line"], crit, t["page"],
                       "".join(rects), now_mark))
    if basis == er.ALWAYS:
        how = "cooled round the clock on purpose"
    elif basis == er.ASSUMED:
        how = ("no camera reads its unit &mdash; taken as running from when "
               "people settle in to when the last one leaves")
    elif read < count:
        how = ("a camera reads %d of its %d units; the line is theirs"
               % (read, count))
    else:
        how = "read off the unit by the camera"
    swatch = ('<span style="display:inline-flex;align-items:center;gap:5px">'
              '<svg width="14" height="10" style="border-radius:2px;box-shadow:'
              'inset 0 0 0 1px %s"><rect width="14" height="10" fill="%s" '
              'fill-opacity="%.2f"/></svg>%s</span>')
    pale = basis == er.ASSUMED
    key = "".join(swatch % (t["line"], f, o, label) for f, o, label in [
        (inks["assumed" if pale else "on"][0],
         inks["assumed" if pale else "on"][1], "running, people in"),
        (crit, 0.45 if pale else 1.0, "running, nobody in"),
        (t["slot_empty"], 1.0, "off"),
    ] + ([] if pale or basis == er.ALWAYS else
         [(t["slot_unknown"], 1.0, "unit unreadable (camera on)")]))
    return (
        '<div style="display:flex;align-items:baseline;gap:8px;margin:12px 0 '
        '4px;font-size:.78rem"><b style="color:%s">AC</b><span style="color:'
        '%s">%s</span></div>%s<div style="display:flex;flex-wrap:wrap;'
        'gap:14px;font-size:.7rem;color:%s;margin-top:6px">%s</div>'
        % (t["text"], t["muted"], how, svg, t["muted"], key))


def _clock12(ts):
    return ts.tz_convert("Asia/Karachi").strftime("%I:%M %p").lstrip("0")


def units_strip(slots, spans, since, mode, read, count, per=None,
                height=16):
    """How many units ran, under the people line (Shamroze, 18 Nov: "a line
    of how many units are running, and when I click, from this time to this
    time so many were on"). The strip, each hour's most units above it, and
    every stretch of the day in a list that scrolls -- a phone shows no
    hover, so the list is where the times are read."""
    import energy_rooms as er
    if not slots or not read or not spans:
        return ""
    t = THEMES.get(mode, THEMES["dark"])
    cool, crit = t["ink"]["Cool"]["bar"], t["rank_bar"]
    start = since.tz_convert("Asia/Karachi")
    step = 5

    def people_words(s):
        if s["most"] is None:
            return "people not known"
        if s["most"] == 0:
            return "nobody in"
        if s["least"] == s["most"]:
            return "%d %s" % (s["most"], "person" if s["most"] == 1
                              else "people")
        return "%d–%d people" % (max(1, s["least"]), s["most"])

    def extra(s):
        if not per or not s["units"] or s["most"] is None:
            return 0
        return max(0, s["units"] - er.units_needed(s["most"], per, count))

    def said(s):
        return "%s to %s · %d running · %s" % (
            _clock12(s["from"]), _clock12(s["to"]), s["units"],
            people_words(s))

    which = {}
    for s in spans:
        a = int(round((s["from"] - since).total_seconds() / 60 / step))
        b = int(round((s["to"] - since).total_seconds() / 60 / step))
        for k in range(a, b):
            which[k] = s
    rects = []
    for i, s in enumerate(slots):
        if s == "later":
            fill, op, what = t["page"], 1.0, "not yet"
        elif s is None or s[0] is None:
            fill, op, what = NO_DATA, 1.0, "not watched"
        elif s[0] == 0:
            fill, op, what = t["slot_empty"], 1.0, said(which[i]) \
                if i in which else "none running"
        else:
            fill = crit if s[1] == 0 else cool
            op = 0.35 + 0.65 * min(1.0, s[0] / float(read))
            what = said(which[i]) if i in which else "%d running" % s[0]
        rects.append('<rect x="%d" y="0" width="1.02" height="6" fill="%s" '
                     'fill-opacity="%.2f"><title>%s</title></rect>'
                     % (i, fill, op, html.escape(what)))
    first_later = next((i for i, s in enumerate(slots) if s == "later"), None)
    now_mark = ('<rect x="%.2f" y="0" width="0.6" height="6" fill="%s"/>'
                % (first_later, t["text"]) if first_later else "")
    svg = ('<svg viewBox="0 0 %d 6" preserveAspectRatio="none" style="width:'
           '100%%;height:%dpx;border-radius:5px;display:block;border:1px solid '
           '%s;box-sizing:border-box">%s%s</svg>'
           % (len(slots), height, t["line"], "".join(rects), now_mark))
    n = len(slots)
    cells = []
    for h in range(-(-n // 12)):
        got = [s[0] for s in slots[h * 12:(h + 1) * 12]
               if s not in (None, "later") and s[0] is not None]
        most = max(got) if got else None
        cells.append('<span style="width:%.4f%%;text-align:center;font-size:'
                     '.72rem;font-weight:750;color:%s" title="most units '
                     'running, %s to %s">%s</span>'
                     % (min(12, n - h * 12) / n * 100,
                        cool if most else t["faint"],
                        _h12(start.hour + h), _h12(start.hour + h + 1),
                        "" if most is None else most or "&middot;"))
    # Every stretch, newest first, in a box that scrolls.
    rows = []
    for s in reversed(spans):
        mins = int(round((s["to"] - s["from"]).total_seconds() / 60))
        dots = "".join(
            '<i style="display:inline-block;width:8px;height:8px;border-radius'
            ':50%%;margin-right:3px;background:%s"></i>'
            % (cool if k < s["units"] else t["line"]) for k in range(read))
        over = extra(s)
        rows.append(
            '<div style="display:grid;grid-template-columns:minmax(0,1.5fr) '
            'minmax(0,1fr) minmax(0,1.2fr);gap:8px;padding:7px 2px;border-top:'
            '1px solid %s;font-size:.78rem;align-items:center"><span><b>%s'
            '</b> to %s<br><span style="color:%s;font-size:.7rem">%s</span>'
            '</span><span>%s<br><b>%d</b> running</span><span style="color:%s">'
            '%s%s</span></div>'
            % (t["line"], _clock12(s["from"]), _clock12(s["to"]), t["muted"],
               spell(mins), dots, s["units"],
               crit if s["units"] and s["most"] == 0 else t["text"],
               people_words(s),
               ('<br><span style="color:%s;font-size:.7rem">%d would do'
                '</span>' % (crit, s["units"] - over)) if over else ""))
    head = ("a camera reads %d of its %d units; these are theirs"
            % (read, count) if read < count else "read off the units")
    key = ('<span><i style="display:inline-block;width:12px;height:10px;'
           'border-radius:2px;background:%s;opacity:.55"></i> fewer · '
           '<i style="display:inline-block;width:12px;height:10px;border-radius:'
           '2px;background:%s"></i> more running</span><span><i style="display:'
           'inline-block;width:12px;height:10px;border-radius:2px;background:'
           '%s"></i> running, nobody in</span><span>· numbers above: the most '
           'running in that hour</span>' % (cool, cool, crit))
    return (
        '<div style="display:flex;align-items:baseline;gap:8px;margin:14px 0 '
        '4px;font-size:.78rem"><b style="color:%s">ACs running</b><span '
        'style="color:%s">%s</span></div><div style="display:flex">%s</div>%s'
        '<div style="display:flex;flex-wrap:wrap;gap:14px;font-size:.7rem;'
        'color:%s;margin-top:6px">%s</div>'
        '<div style="font-size:.74rem;color:%s;margin:12px 0 2px">Stretch by '
        'stretch today, latest first</div><div style="max-height:260px;'
        'overflow-y:auto;color:%s">%s</div>'
        % (t["text"], t["muted"], head, "".join(cells), svg, t["muted"], key,
           t["muted"], t["text"], "".join(rows)))


def ac_day_figures(r):
    """Today's AC in three cards: how long it ran, how long nobody was in,
    and what that cost -- the answer to "how long was power wasted"."""
    if not r:
        return ""
    busy = max(0.0, r["on_h"] - r["empty_on_h"])
    unseen = r["units"] - r["read"]
    if r["read"] and unseen:
        # Part read: the cards say whose minutes they are, and the units
        # nobody reads get their own line, so the rupees add up in words.
        ran_note = ("the %d read unit%s · the other %d taken as on %s"
                    % (r["read"], "" if r["read"] == 1 else "s", unseen,
                       spell(r.get("assumed_on_h", 0) * 60)))
        empty_note = ("the read units · and %s for the %d no camera reads"
                      % (spell(r.get("assumed_empty_on_h", 0) * 60), unseen))
    else:
        ran_note = "today so far · %s with people in" % spell(busy * 60)
        empty_note = "could have been off"
    empty_h = r["empty_on_h"]
    return (
        '<div style="display:flex;gap:11px;flex-wrap:wrap;margin:10px 0 4px;">'
        '%s%s%s</div>' % (
            figure_row("AC ran", spell(r["on_h"] * 60), ran_note),
            figure_row("With nobody in", spell(r["empty_on_h"] * 60),
                       empty_note,
                       tone=RANK_BAR if empty_h >= 0.25 else None),
            figure_row("Wasted", "Rs %s" % format(int(round(r["waste_rs"])),
                                                  ","),
                       "of Rs %s for the AC today"
                       % format(int(round(r["rs"])), ","),
                       tone=RANK_BAR if r["waste_rs"] >= 1 else None)))


def strip_svg(slots, height=7, radius=3):
    rects = "".join(
        '<rect x="%d" y="0" width="1" height="6" fill="%s"/>'
        % (slot, SLOT_INK.get(state, NO_DATA))
        for slot, state in enumerate(slots))
    return ('<svg viewBox="0 0 %d 6" preserveAspectRatio="none" '
            'style="width:100%%;height:%dpx;border-radius:%dpx;display:block;">'
            '%s</svg>' % (len(slots), height, radius, rects))


def status_minutes(recent, room, start, now):
    """Minutes spent in each state inside a window, by the clock.

    The strips count five-minute slots, which is right for drawing and wrong
    for arithmetic: a room occupied for seven minutes rounds to five or ten
    depending on where the boundaries fall, and that error accumulates across
    thirty rooms and a day. Figures that get multiplied into kilowatt-hours and
    rupees are measured from the events themselves.
    """
    mine = recent[recent["room"] == room].sort_values("timestamp")
    if mine.empty:
        return {}
    edges = list(mine["timestamp"]) + [now]
    totals = {}
    for index, state in enumerate(mine["status"]):
        began, ended = max(edges[index], start), edges[index + 1]
        if ended <= began:
            continue
        totals[state] = totals.get(state, 0.0) + \
            (ended - began).total_seconds() / 60.0
    return totals


def crowd(count, colour, floor, left=44, step=19, room_width=248):
    """People standing on the floor of a drawn room.

    Past a point figures stop being countable and become a texture, so the
    rest become a number. The cut-off is how many fit rather than a round
    number: a crowded room should still look crowded.
    """
    if count <= 0:
        return ""
    fits = max(1, int((room_width - left - 28) // step))
    shown = min(count, fits)
    parts = [PERSON.format(x=left + i * step, y=floor - 26, c=colour)
             for i in range(shown)]
    if count > shown:
        parts.append('<text x="%d" y="%d" font-size="12" font-weight="700"'
                     ' fill="%s" opacity=".8">+%d</text>'
                     % (left + shown * step + 2, floor - 6, colour,
                        count - shown))
    return "".join(parts)


def wall_unit(state, colour, x=176, y=22):
    """The air conditioner, on the wall where it actually hangs.

    Three states, and the third is the honest one today: nothing has been
    calibrated, so every unit is unknown. Drawing unknown the same as off would
    hang a confident claim on the wall with no measurement behind it.
    """
    if state == "on":
        return ('<g transform="translate(%d,%d)">'
                '<ellipse cx="29" cy="31" rx="36" ry="21" fill="%s"'
                ' opacity=".12"/>'
                '<rect x="0" y="0" width="58" height="17" rx="4" fill="%s"'
                ' stroke="%s" stroke-width="2"/>'
                '<line x1="5" y1="12" x2="53" y2="12" stroke="%s"'
                ' stroke-width="1.6"/>'
                '<circle cx="51" cy="5.5" r="2.1" fill="%s"/>'
                '<path d="M12 25q5 5 10 0t10 0t10 0" fill="none"'
                ' stroke="%s" stroke-width="2" stroke-linecap="round"'
                ' opacity=".8"/>'
                '<path d="M16 33q5 4 10 0t10 0" fill="none" stroke="%s"'
                ' stroke-width="1.8" stroke-linecap="round" opacity=".45"/>'
                '</g>' % (x, y, AC_ON, ROOM_FILL, AC_ON, AC_ON, AC_ON,
                          AC_ON, AC_ON))
    if state == "off":
        return ('<g transform="translate(%d,%d)" opacity=".7">'
                '<rect x="0" y="0" width="58" height="17" rx="4" fill="%s"'
                ' stroke="%s" stroke-width="2"/>'
                '<line x1="5" y1="12" x2="53" y2="12" stroke="%s"'
                ' stroke-width="1.6"/>'
                '<circle cx="51" cy="5.5" r="2.1" fill="none" stroke="%s"'
                ' stroke-width="1.4"/></g>'
                % (x, y, ROOM_FILL, AC_OFF, AC_OFF, AC_OFF))
    return ('<g transform="translate(%d,%d)" opacity=".42">'
            '<rect x="0" y="0" width="58" height="17" rx="4" fill="none"'
            ' stroke="%s" stroke-width="1.8" stroke-dasharray="4 3"/>'
            '<text x="24" y="13" font-size="12" font-weight="700" fill="%s">?'
            '</text></g>' % (x, y, colour, colour))


def drawn_room(row, ink):
    people = int(row["people"]) if pd.notna(row["people"]) else 0
    if row["status"] != "occupied":
        people = 0
    state = row["ac_state"] if pd.notna(row["ac_state"]) else None
    floor = 96
    empty_label = "" if people else (
        '<text x="46" y="%d" font-size="11.5" fill="%s" opacity=".38"'
        ' letter-spacing="1.8">EMPTY</text>' % (floor - 8, ink["fg"]))
    return """
<svg viewBox="0 0 260 112" style="width:100%%;height:auto;display:block;">
  <rect x="4" y="6" width="252" height="100" rx="11" fill="%s"
        fill-opacity=".6" stroke="%s" stroke-width="1.6"/>
  <line x1="14" y1="%d" x2="246" y2="%d" stroke="%s" stroke-width="2.4"
        stroke-linecap="round"/>
  <path d="M20 %d V34 a13 13 0 0 1 13-13" fill="none" stroke="%s"
        stroke-width="1.8" stroke-linecap="round" opacity=".75"/>
  %s %s %s
</svg>""" % (ROOM_FILL, ink["edge"], floor, floor, ink["edge"], floor,
             ink["edge"],
             wall_unit(state, ink["fg"]), crowd(people, ink["fg"], floor),
             empty_label)


def linked(html, room):
    """Make a card open that room below.

    Streamlit cannot attach a click handler to raw HTML, but it does read the
    query string, so the card becomes a link to this same page carrying the
    room's name. Clicking reloads and the detail panel opens on it, which is
    what clicking a room is supposed to do.
    """
    # The anchor matters as much as the query string. Without it the page
    # reloads with the room selected and the reader sees nothing happen,
    # because the panel that changed is further down than they are looking.
    # And the campus and theme: since the front page came in, a link that
    # carried only the room landed on the welcome page, in the dark theme.
    return ('<a href="%s#roomdetail" target="_self" '
            'style="text-decoration:none;'
            'display:contents;">%s</a>'
            % (overview.link(LINK_BASE, room=room), html))


def room_card(row, recent, now):
    """A room with a unit in it. These are the ones that can cost money."""
    ink = INK[row["level"]]
    badge = ""
    if row["level"] in ("Red", "Amber"):
        badge = ('<span style="background:%s;color:#fff;font-size:.58rem;'
                 'font-weight:800;letter-spacing:.09em;padding:3px 8px;'
                 'border-radius:10px;">ACTION</span>' % ink["fg"])
    return """
<div style="flex:1 1 280px;max-width:340px;background:%s;border:1px solid %s;
            border-top:4px solid %s;border-radius:13px;padding:13px 15px 14px;">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <span style="font-size:1.02rem;font-weight:680;color:%s;">%s</span>%s
  </div>
  <div style="font-size:.6rem;letter-spacing:.11em;color:%s;opacity:.55;
              margin-bottom:2px;">%s &middot; %s</div>
  %s
  <div style="display:flex;justify-content:space-between;align-items:baseline;
              margin-top:5px;">
    <span style="font-size:1.3rem;font-weight:760;color:%s;">%s</span>
    <span style="font-size:.7rem;color:%s;opacity:.6;">%s</span>
  </div>
  <div style="font-size:.78rem;color:%s;opacity:.85;">%s</div>
  <div style="margin-top:9px;">%s</div>
</div>""" % (ink["bg"], ink["edge"], ink["fg"], ink["fg"], row["room"], badge,
             ink["fg"], row["zone"].upper(), row["unit_note"],
             drawn_room(row, ink), ink["fg"], row["headline"], ink["fg"],
             row["age"], ink["fg"], row["sub"],
             strip_svg(row["slots"]))


def lane(row):
    """A room with no unit. The question is when it is used, not what it is now.

    So the eight-hour band is the content here rather than a footnote, and no
    room is drawn: a picture of an empty corridor answers nothing anybody
    would ask about a corridor.
    """
    ink = INK[row["level"]]
    people = int(row["people"]) if pd.notna(row["people"]) else 0
    if row["status"] == "occupied" and people:
        shown = min(people, 6)
        now_cell = ('<svg width="%d" height="14" viewBox="0 0 %d 26">%s</svg>'
                    % (shown * 8, shown * 14, "".join(
                        PERSON.format(x=i * 14, y=0,
                                      c=INK["Green"]["fg"])
                        for i in range(shown))))
        if people > shown:
            now_cell += ('<span style="font-size:.68rem;color:%s;">+%d'
                         '</span>' % (INK["Green"]["fg"], people - shown))
    elif row["status"] == "unknown":
        now_cell = ('<span style="font-size:.68rem;color:#8A8A8A;">no answer'
                    '</span>')
    else:
        now_cell = ('<span style="font-size:.68rem;color:#7E888E;">%s</span>'
                    % row["headline"].replace("Empty ", ""))
    return """
<div style="display:flex;align-items:center;gap:12px;padding:5px 2px;
            border-bottom:1px solid #263139;">
  <span style="flex:0 0 160px;font-size:.81rem;color:%s;white-space:nowrap;
               overflow:hidden;text-overflow:ellipsis;">%s</span>
  <span style="flex:1 1 auto;">%s</span>
  <span style="flex:0 0 86px;text-align:right;display:flex;
               justify-content:flex-end;align-items:center;gap:3px;">%s</span>
</div>""" % (ink["fg"], row["room"], strip_svg(row["slots"], height=11,
                                              radius=2), now_cell)


def hour_axis(now):
    """Hour marks under the lanes, so a band can be read as a time of day."""
    start = (now - pd.Timedelta(hours=STRIP_HOURS)).tz_convert("Asia/Karachi")
    ticks = []
    for step in range(0, STRIP_HOURS + 1, 2):
        when = start + pd.Timedelta(hours=step)
        ticks.append('<span style="flex:1 1 0;text-align:%s;">%s</span>'
                     % ("left" if step == 0 else
                        ("right" if step == STRIP_HOURS else "center"),
                        when.strftime("%H:%M")))
    return ('<div style="display:flex;align-items:center;gap:12px;'
            'padding:2px 2px 0;">'
            '<span style="flex:0 0 160px;"></span>'
            '<span style="flex:1 1 auto;display:flex;font-size:.62rem;'
            'color:#7E888E;">%s</span>'
            '<span style="flex:0 0 86px;text-align:right;font-size:.62rem;'
            'color:#7E888E;">now</span></div>'
            % "".join(ticks))


def day_axis(now, since, step=4):
    start = since.tz_convert("Asia/Karachi")
    hours = max(1, int(round((now - since).total_seconds() / 3600)))
    step = max(1, step if hours > step * 2 else max(1, hours // 4))
    marks = list(range(0, hours, step)) + [hours]
    ticks = "".join(
        '<span style="flex:1 1 0;text-align:%s;">%s</span>'
        % ("left" if at == 0 else ("right" if at == hours else "center"),
           (start + pd.Timedelta(hours=at)).strftime("%H:%M"))
        for at in marks)
    return ('<div style="display:flex;font-size:.64rem;color:#7E888E;'
            'margin-top:3px;">%s</div>' % ticks)


def ac_pill(row):
    """The unit's state in the width of a word.

    A room with no unit gets a blank rather than "OFF": there is nothing in it
    to be off, and a column of OFF against the stairwells would read as
    thirteen units somebody had remembered to switch off.
    """
    if not row["has_unit"]:
        return '<span style="color:#4A555C;font-size:.66rem;">\u2014</span>'
    state = row["ac_state"] if pd.notna(row["ac_state"]) else None
    look = {
        "on": ("AC ON", SURFACE, AC_ON, AC_ON, "solid"),
        "off": ("AC OFF", SURFACE, AC_OFF, AC_OFF, "solid"),
    }.get(state, ("AC ?", SURFACE, FAINT, MUTED, "dashed"))
    label, ink, border, text, style = look
    fill = AC_ON if state == "on" else SURFACE
    return ('<span style="font-size:.6rem;font-weight:800;letter-spacing:.04em;'
            'padding:2px 6px;border-radius:9px;border:1.3px %s %s;'
            'background:%s;color:%s;white-space:nowrap;">%s</span>'
            % (style, border, fill,
               THEMES["dark"]["band_text"] if state == "on" else text, label))


def shown_ink(row):
    """The colours a room is drawn in. 20 Dec (Shamroze: "ac ka audit or
    strict ho"; at 3 am nearly every empty room was red for an AC no camera
    reads): red and amber fill only where a camera reads the unit running;
    an empty room whose unit nobody reads is drawn quiet, its dot amber --
    worth a look by hand, never a claim that it is cooling."""
    ink = INK[row["level"]]
    if row["level"] in ("Red", "Amber") and row.get("ac_state") != "on":
        # 20 Dec evening (Shamroze: "presentable lage"): its dot grey too --
        # thirty amber dots read as thirty warnings; the Rooms tab's key says
        # grey is "AC not read".
        return dict(INK["Fault"], fg=TEXT)
    return ink


def room_kind(row):
    """What the Rooms tab's key calls a room: people / waste (a unit a
    camera reads running, nobody in) / off / unread / none / silent."""
    if row.get("status") == "unknown":
        p = row.get("private_now")
        return "private" if p is not None and pd.notna(p) and bool(p) \
            else "silent"
    people = row.get("people")
    if row.get("status") == "occupied" and pd.notna(people) and people:
        return "people"
    if not row.get("has_unit"):
        return "none"
    state = row.get("ac_state")
    if state == "on":
        return "waste"
    if state == "off":
        return "off"
    return "unread"


ROOM_KINDS = (("people", "people in"), ("waste", "AC running, nobody in"),
              ("off", "empty, AC off"), ("unread", "empty, AC not read"),
              ("none", "empty, no AC"), ("private", "private hours"),
              ("silent", "camera silent"))


def rooms_key(df):
    """One line over Every room: each kind's count beside the dot it is
    drawn with, so the colours explain themselves (20 Dec evening)."""
    if df is None or df.empty:
        return ""
    kinds = [room_kind(r) for _, r in df.iterrows()]
    dots = {}
    for k, (_, r) in zip(kinds, df.iterrows()):
        dots.setdefault(k, shown_ink(r)["bar"])
    chips = []
    for k, words in ROOM_KINDS:
        n = kinds.count(k)
        if not n:
            continue
        chips.append(
            '<span style="display:inline-flex;align-items:center;gap:6px;'
            'padding:3px 10px;border-radius:999px;border:1px solid %s;'
            'font-size:.74rem;color:%s;white-space:nowrap;">'
            '<span style="width:8px;height:8px;border-radius:50%%;'
            'background:%s;display:inline-block;"></span><b style="font-weight:'
            '700;color:%s;">%d</b> %s</span>'
            % (FAINT, MUTED, dots[k], TEXT, n, words))
    return ('<div style="display:flex;flex-wrap:wrap;gap:6px;margin:2px 0 '
            '10px;">%s</div>' % "".join(chips))


def status_row(row):
    """One room, one line: who is in it, what its unit is doing, its day."""
    ink = shown_ink(row)
    people = int(row["people"]) if pd.notna(row["people"]) else 0
    if row["status"] == "occupied" and people:
        shown = min(people, 5)
        who = ('<svg width="%d" height="13" viewBox="0 0 %d 26">%s</svg>'
               '<span style="font-size:.72rem;font-weight:700;color:%s;">'
               '&nbsp;%d</span>'
               % (shown * 7, shown * 13, "".join(
                   PERSON.format(x=i * 13, y=0, c=ink["fg"])
                   for i in range(shown)), ink["fg"], people))
    elif row["status"] == "unknown" and bool(row.get("private_now")) \
            and pd.notna(row.get("private_now")):
        # 20 Dec: the 141 gym's ladies-only hours -- never opened, by rule
        who = ('<span style="font-size:.7rem;color:#8A8A8A;">private hours'
               '</span>')
    elif row["status"] == "unknown":
        who = '<span style="font-size:.7rem;color:#8A8A8A;">no answer</span>'
    else:
        who = ('<span style="font-size:.72rem;color:%s;">%s</span>'
               % (ink["fg"], row["headline"].replace("Empty ", "")))
    return """
<div style="display:flex;align-items:center;gap:9px;padding:5px 8px;
            border-radius:7px;background:%s;margin-bottom:4px;">
  <span style="flex:0 0 7px;height:7px;border-radius:50%%;background:%s;
               display:inline-block;"></span>
  <span style="flex:0 1 150px;min-width:0;font-size:.78rem;color:%s;
               white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">%s</span>
  <span style="flex:0 0 78px;display:flex;align-items:center;">%s</span>
  <span style="flex:0 0 58px;">%s</span>
  <span style="flex:1 1 40px;min-width:30px;">%s</span>
</div>""" % (ink["bg"],
             ink["bar"], ink["fg"], row["room"], who, ac_pill(row),
             strip_svg(row["slots"], height=9, radius=2))


def building_bar(df):
    """Every room as one square: the campus settled before anyone scrolls."""
    return "".join(
        '<span title="%s &mdash; %s" style="width:17px;height:17px;'
        'border-radius:4px;background:%s;opacity:%s;display:inline-block;">'
        '</span>'
        % (row["room"], row["headline"], shown_ink(row)["bar"],
           "1" if row["level"] != "Green" else ".34")
        for _, row in df.iterrows())


def head_count_parts(df, beat_age):
    """How many people the cameras can see in the campus, right now.

    This was already on the campus page and nowhere else, under a label that
    said "the cameras can see inside" -- true, but it never says the word
    people, so sitting between two rupee figures it read as a third money
    number and the one figure everybody actually wants was invisible. It now
    says what it is, in words, and it says it on every view.

    Three honesty rules, because a headcount is the easiest number on this
    page to believe without thinking:

      * A room nobody looked at contributes nobody. So the count is a floor,
        not a total, and when any indoor room failed to answer it says so and
        calls itself "at least".
      * Outside is not inside. The gate and the car park are counted, but
        separately -- a guard at the gate is not somebody leaving an air
        conditioner running in a room.
      * If the loop has gone quiet the figure is the last thing it saw, not
        the present, and saying "right now" over a stale number would be a
        lie the page tells on its own.
    """
    import campus_view

    # Two headcounts: the office, which is everything indoors, and the
    # perimeter. The street, the car parks and the smoking area used to be
    # added into the one figure, which read 35 at night with a dozen people
    # actually inside.
    where = [campus_view.place(r, z) for r, z in zip(df["room"], df["zone"])]
    df = df.assign(_place=where)
    busy = df[df["status"] == "occupied"]
    office = int(busy[busy["_place"] == "office"]["people"].fillna(0).sum())
    outside = int(busy[busy["_place"] == "outside"]["people"].fillna(0).sum())
    rooms_busy = int((busy["_place"] == "office").sum())
    indoors = df[df["_place"] == "office"]
    quiet = int((indoors["status"].isna()
                 | (indoors["status"] == "unknown")).sum())

    live = (beat_age is not None and beat_age <= STALE_AFTER_MINUTES)
    label = "IN OFFICE RIGHT NOW" if live else "IN OFFICE WHEN LAST SEEN"
    value = ("at least %d" % office) if quiet else str(office)

    bits = ["%d room%s busy" % (rooms_busy, "" if rooms_busy == 1 else "s"),
            "%d outside, not counted" % outside]
    if quiet:
        bits.append("%d room%s did not answer"
                    % (quiet, "" if quiet == 1 else "s"))
    return label, value, " \u00b7 ".join(bits)


def head_count(df, beat_age):
    """The same figure as a tile for the band at the top of the other views."""
    label, value, note = head_count_parts(df, beat_age)
    note = note.replace("\u00b7", "&#183;")

    return """
<div style="text-align:right;">
  <div style="color:#6E7B82;font-size:.56rem;letter-spacing:.14em;">
    %s</div>
  <div style="color:#8FC7F0;font-size:1.34rem;font-weight:760;
              line-height:1.15;">%s <span style="font-size:.78rem;
              font-weight:600;color:#6E7B82;">people</span></div>
  <div style="color:#5E6A70;font-size:.58rem;">%s</div>
</div>
<div style="width:1px;background:#2A3034;"></div>""" % (label, value, note)


def money_strip(at_stake, saved, span, enough, people_html="",
                stake_note="upper bound, not a bill"):
    """Two figures, in the corner, with what each one actually is.

    The left is an upper bound and says so on the tile: the empty time is
    measured, whether the units ran is not. The right is a real difference or
    it is nothing, and when it is nothing it says how many days short it is
    rather than printing a zero that could be read as "we saved nothing".
    """
    if enough:
        right = ("Rs %s" % format(abs(round(saved)), ","),
                 "less than the first fortnight" if saved >= 0
                 else "MORE than the first fortnight")
    else:
        right = ("%d more days" % max(1, round(BASELINE_DAYS * 2 - span)),
                 "before a fortnight can be compared")
    return """
<div style="display:flex;gap:18px;align-items:flex-start;">
  %s
  <div style="text-align:right;">
    <div style="color:#6E7B82;font-size:.56rem;letter-spacing:.14em;">
      AT STAKE TODAY</div>
    <div style="color:#F0C98B;font-size:1.34rem;font-weight:760;
                line-height:1.15;">Rs %s</div>
    <div style="color:#5E6A70;font-size:.58rem;">%s</div>
  </div>
  <div style="width:1px;background:#2A3034;"></div>
  <div style="text-align:right;">
    <div style="color:#6E7B82;font-size:.56rem;letter-spacing:.14em;">
      SAVED SO FAR</div>
    <div style="color:%s;font-size:1.34rem;font-weight:760;line-height:1.15;">
      %s</div>
    <div style="color:#5E6A70;font-size:.58rem;">%s</div>
  </div>
</div>""" % (people_html, format(round(at_stake), ","), stake_note,
             "#8FD48A" if enough and saved >= 0 else "#6E7B82",
             right[0], right[1])


def header_band(campus, df, beat_age, mode="", money_html=""):
    live = (beat_age is not None and beat_age <= STALE_AFTER_MINUTES)
    pill = ('<span style="background:%s;color:%s;font-size:.73rem;'
            'padding:5px 12px;border-radius:20px;white-space:nowrap;">'
            '%s</span>'
            % ("#1F3B22" if live else "#4A2020",
               "#8FD48A" if live else "#F0A5A5",
               ("&#9679; live &middot; reported %s ago" % spell(beat_age))
               if live else ("&#9679; silent for %s" % spell(beat_age))))
    return """
<div style="background:%s;border:1px solid %s;border-radius:14px;
            padding:16px 20px 14px;margin-bottom:14px;">
  <div style="display:flex;justify-content:space-between;align-items:center;
              flex-wrap:wrap;gap:10px;">
    <div>
      <span style="color:#6E7B82;font-size:.64rem;letter-spacing:.22em;">
        DISRUPT WORKPLACE</span>
      <div style="color:#F2F4F5;font-size:1.72rem;font-weight:760;
                  line-height:1.1;">%s</div>
    </div>
    <div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap;">
      %s%s</div>
  </div>
  <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:13px;">%s</div>
  <div style="color:#5E6A70;font-size:.63rem;margin-top:9px;">
    one square per room &middot; %d rooms &middot; %d cameras%s</div>
</div>""" % (BAND, BAND_LINE, campus, money_html, pill,
             building_bar(df), len(df),
             int(df["cameras"].sum()),
             (" &middot; %s" % mode) if mode else "")


def figure_row(label, value, note, tone=None):
    """A number with its label under it, not over it.

    Reworked after looking at a dashboard that reads well: the number is the
    thing, so it gets the size and the top line, the label gets out of the way
    underneath, and the card gets room to breathe instead of a hard border.
    Borders everywhere make a page look like a spreadsheet; a faint surface
    and space between does the same job quietly.
    """
    return """
<div style="flex:1 1 184px;background:%s;border:1px solid %s;
            border-radius:14px;padding:16px 18px 14px;">
  <div style="font-size:1.92rem;font-weight:720;color:%s;line-height:1.1;
              letter-spacing:-.02em;">%s</div>
  <div style="font-size:.72rem;color:%s;letter-spacing:.04em;margin-top:5px;">
    %s</div>
  <div style="font-size:.67rem;color:%s;margin-top:2px;">%s</div>
</div>""" % (SURFACE, LINE, tone or TEXT, value, MUTED, label, FAINT, note)


def hour_pattern(week, room, now, days=7):
    """For each hour of the day, on what share of days was this room in use?

    Sampled at the middle of every hour of every day rather than counted from
    events, because only changes are recorded: a room occupied from nine to six
    leaves two rows, and counting rows would call it busy twice and idle for
    the other seven hours. Sampling asks the state, which is the question.
    """
    mine = week[week["room"] == room]
    if mine.empty:
        return [None] * 24, 0
    start = (now - pd.Timedelta(days=days)).normalize()
    stamps = (mine["timestamp"] - start).dt.total_seconds().to_numpy()
    states = mine["status"].tolist()
    local_offset = 5 * 3600          # Pakistan, fixed, no daylight saving
    counted = [0] * 24
    busy = [0] * 24
    for day in range(days):
        for hour in range(24):
            # middle of that hour, in local time, expressed as seconds since
            # the window began
            at = day * 86400 + hour * 3600 + 1800 - local_offset
            if at < 0 or at > (now - start).total_seconds():
                continue
            index = int(np.searchsorted(stamps, at, side="right")) - 1
            if index < 0:
                continue
            counted[hour] += 1
            if states[index] == "occupied":
                busy[hour] += 1
    share = [None if counted[h] == 0 else busy[h] / counted[h]
             for h in range(24)]
    return share, max(counted)


def pattern_row(name, share, fg):
    cells = "".join(
        '<span title="%02d:00" style="flex:1 1 0;height:15px;border-radius:2px;'
        'background:%s;"></span>'
        % (hour, NO_DATA if value is None else
           "rgba(107,163,61,%.2f)" % (0.10 + 0.90 * value))
        for hour, value in enumerate(share))
    return ('<div style="display:flex;align-items:center;gap:8px;'
            'margin-bottom:3px;">'
            '<span style="flex:0 0 140px;font-size:.74rem;color:%s;'
            'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">%s'
            '</span><span style="flex:1 1 auto;display:flex;gap:1px;">%s</span>'
            '</div>' % (fg, name, cells))


def settles_at(share, from_hour=12):
    """The hour after which a room is reliably empty, or None if it never is.

    "Reliably" is under one day in five. A room used on two afternoons out of
    seven has no switch-off time worth setting, and saying otherwise would get
    somebody's air conditioning turned off while they were sitting under it.
    """
    last = None
    for hour in range(23, from_hour - 1, -1):
        if share[hour] is None:
            continue
        if share[hour] >= 0.2:
            return hour + 1 if hour < 23 else None
        last = hour
    return last if last is not None else None


BASELINE_DAYS = 14          # a fortnight before, a fortnight after


def wasted_minutes(events, rooms, since, until):
    """Empty minutes across a set of rooms, between two moments."""
    return sum(status_minutes(events, room, since, until).get("empty", 0.0)
               for room in rooms)


def money(minutes, assumptions):
    kwh = minutes / 60.0 * assumptions.get("unit_kw", 1.2)
    return kwh, kwh * assumptions.get("tariff_rs_per_kwh", 55)


def against_baseline(history, rooms, now, assumptions):
    """Compare the last fortnight with the fortnight before it.

    This is the only honest route to a saving. A saving is a difference, and a
    difference needs a before: without one, any figure put under the word
    "saved" is a guess wearing a number's clothes. So the first fortnight
    becomes the baseline and every fortnight after is measured against it.

    Returns (rupees, days_of_history, enough). Until there are two fortnights
    it returns how far off that is, and the page says so rather than showing a
    zero that looks like failure or a figure that looks like success.
    """
    if history.empty:
        return 0.0, 0, False
    span = (now - history["timestamp"].min()).total_seconds() / 86400.0
    if span < BASELINE_DAYS * 2:
        return 0.0, span, False
    cut = now - pd.Timedelta(days=BASELINE_DAYS)
    before = wasted_minutes(history, rooms, cut - pd.Timedelta(days=BASELINE_DAYS), cut)
    after = wasted_minutes(history, rooms, cut, now)
    return money(before - after, assumptions)[1], span, True


def room_ac_today(row, chosen, midnight, now, mode):
    """The AC line under a room's people, and today's AC figures under it:
    how long it ran, how long with nobody in, and what that cost. The same
    reckoning as Energy's room ledger, for this one room."""
    if not row.get("has_unit"):
        return ""
    import analysis_view as av
    import campus_view
    import empty_view as evw
    import energy_rooms as er
    end = _to_5min(now)
    try:
        events = load_events_between(midnight, end)
        day_beats = load_beats(midnight - evw.VOUCH, end + evw.VOUCH)
    except psycopg2.Error:
        return ""
    read = campus_view.calibrated_counts().get(chosen, 0)
    alive = evw.watched(day_beats, midnight, now)
    slots = er.ac_slots(events, row, read, midnight, now,
                        midnight + pd.Timedelta(days=1), 288, alive,
                        day_beats)
    a = load_assumptions()
    rates = (float(a.get("tariff_rs_per_kwh", 67) or 67),
             float(a.get("peak_rs_per_kwh", 81) or 81))
    today = er.room_day(events[events["room"] == chosen], row, midnight, now,
                        alive, read, rates, av.peak_window(a), day_beats,
                        float(a.get("ac_duty", 1.0) or 1.0))
    count = int(row.get("ac_count") or 1)
    basis = today["basis"] if today else er.ASSUMED
    units = ""
    if read and basis != er.ALWAYS:
        until = midnight + pd.Timedelta(days=1)
        each = er.unit_slots(events, row, midnight, now, until, 288, alive)
        units = units_strip(each, er.unit_spans(each, midnight, until),
                            midnight, mode, read, count,
                            row.get("people_per_unit"))
    return (ac_strip(slots, midnight, mode, basis, read, count) + units
            + ac_day_figures(today))


def show_room_day(df, recent, chosen, now):
    """One room: today in detail, then its habits over the week."""
    row = df[df["room"] == chosen].iloc[0]

    # Midnight, not twenty-four hours back. "When does the first person
    # arrive" is a question about a day, and a rolling window answered it with
    # yesterday evening. Early in the morning the band is short, which is
    # honest: the day is short.
    midnight = now.tz_convert("Asia/Karachi").normalize().tz_convert("UTC")
    hours_today = max(1.0, (now - midnight).total_seconds() / 3600.0)
    day = status_minutes(recent, chosen, midnight, now)
    mine = recent[(recent["room"] == chosen) & (recent["timestamp"] >= midnight)]
    busy = mine[mine["status"] == "occupied"]

    if busy.empty:
        peak, peak_at, first_at, last_at = "—", "nobody seen", "—", "—"
    else:
        top = busy["people"].idxmax()
        peak = int(busy.loc[top, "people"])
        peak_at = "at %s" % to_local(
            busy.loc[[top], "timestamp"]).iloc[0].strftime("%H:%M")
        first_at = to_local(busy["timestamp"]).min().strftime("%H:%M")

        # Only changes are recorded, so the last "occupied" row is when the
        # count last moved, not when the room emptied. Somebody who arrived at
        # 09:25 and left at 17:40 leaves one occupied row, at 09:25, and
        # reporting that as "last seen" takes eight hours off their day. What
        # is wanted is the row after it. If nothing follows, they are still in.
        ordered = mine.sort_values("timestamp").reset_index(drop=True)
        last_busy = ordered.index[ordered["status"] == "occupied"].max()
        last_at = (to_local(ordered.loc[[last_busy + 1], "timestamp"])
                   .iloc[0].strftime("%H:%M")
                   if last_busy + 1 < len(ordered) else "still in use")

    st.markdown(
        '<div style="display:flex;align-items:baseline;gap:10px;'
        'margin-bottom:8px;"><span style="font-size:1.1rem;font-weight:720;">'
        '%s</span><span style="font-size:.72rem;color:#8A949A;">%s &middot; %s'
        ' &middot; %d camera%s</span></div>'
        % (chosen, row["zone"], row["unit_note"], row["cameras"],
           "" if row["cameras"] == 1 else "s"), unsafe_allow_html=True)

    st.markdown(
        '<div style="display:flex;gap:11px;flex-wrap:wrap;margin:2px 0 12px;">'
        '%s%s%s%s%s</div>' % (
            figure_row("First seen", first_at, "earliest person since midnight"),
            figure_row("Emptied at", last_at, "after the last person left"),
            figure_row("Most at once", peak, peak_at),
            figure_row("Used today", spell(day.get("occupied", 0.0)),
                       "empty %s" % spell(day.get("empty", 0.0))),
            figure_row("Unaccounted", spell(day.get("unknown", 0.0)),
                       "camera did not answer")), unsafe_allow_html=True)

    # Night, arriving, working hours, going home, after hours, and the peak
    # tariff, over the same stretch as the strip (Shamroze, 12 Nov): when
    # the room sat empty reads at a glance.
    import analysis_view as av
    import day_timeline as dtl
    # Coloured by how many were in (one person red, more people greener),
    # each hour's most people above it, an hourly 12-hour clock below.
    theme_now = LINK_BASE.get("theme") or "dark"
    # The whole day, midnight to midnight, whatever the hour (Shamroze, 12
    # Nov): what is still to come is drawn as not yet, after a "now" line.
    people_now = slot_people(recent, chosen, now, 288, midnight,
                             midnight + pd.Timedelta(days=1))
    # Only while the loop was watching, as the AC line under it: on 18 Nov
    # the laptop slept 19:56-10:30 and the line showed "1 person" all
    # night -- the last count before the sleep, carried on.
    import empty_view as evw
    try:
        alive = evw.watched(load_beats(midnight - evw.VOUCH,
                                       now + evw.VOUCH), midnight, now)
        people_now = [p if p == "later" or any(
            a <= midnight + pd.Timedelta(minutes=5 * k) < b
            for a, b in alive) else None for k, p in enumerate(people_now)]
    except psycopg2.Error:
        pass
    st.markdown(
        dtl.phase_lane(theme_now, 24.0, work_hours(),
                       av.peak_window(load_assumptions()))
        + people_strip(people_now, midnight, theme_now)
        + room_ac_today(row, chosen, midnight, now, theme_now),
        unsafe_allow_html=True)

    if not busy.empty:
        by_hour = busy.copy()
        by_hour["h"] = to_local(by_hour["timestamp"]).dt.hour
        peaks = by_hour.groupby("h")["people"].max().reset_index()
        # The same 12-hour clock and headcount colours as the strip above.
        peaks["hour"] = ["%d%s" % (h % 12 or 12, "am" if h < 12 else "pm")
                         for h in peaks["h"]]
        peaks["c"] = [headcount_colour(int(p), theme_now) or AC_ON
                      for p in peaks["people"]]
        chart = px.bar(peaks, x="hour", y="people",
                       labels={"hour": "", "people": "people"})
        chart.update_traces(marker_color=list(peaks["c"]))
        chart.update_layout(height=230, margin=dict(l=34, r=4, t=16, b=34),
                            plot_bgcolor="rgba(0,0,0,0)",
                            paper_bgcolor="rgba(0,0,0,0)",
                            font=dict(color=MUTED), showlegend=False,
                            xaxis=dict(tickfont=dict(color=MUTED),
                                       tickangle=0, nticks=8,
                                       automargin=True),
                            yaxis=dict(gridcolor=LINE, automargin=True,
                                       tickfont=dict(color=MUTED)))
        # theme=None: Streamlit's own chart theme painted the hours near
        # white on the light page; and no toolbar over the bars on a phone.
        st.plotly_chart(chart, use_container_width=True, theme=None,
                        config={"displayModeBar": False})
        st.caption("The most people seen at once in each hour. Readings are a"
                   " couple of minutes apart, so a visit shorter than that can"
                   " fall between two and leave no mark.")

    # ---- and the same room's habits ---------------------------------------
    # One day is an anecdote. A switch-off time or a cleaning round gets
    # planned against when a room usually empties, not against yesterday.
    try:
        week = load_history()
    except psycopg2.Error:
        week = pd.DataFrame()
    if week.empty:
        return
    theirs = week[(week["room"] == chosen) &
                  (week["status"] == "occupied")].copy()
    if theirs.empty:
        return
    theirs["when"] = to_local(theirs["timestamp"])
    theirs["day"] = theirs["when"].dt.date
    theirs["minute"] = theirs["when"].dt.hour * 60 + theirs["when"].dt.minute
    by_day = theirs.groupby("day").agg(
        arrives=("minute", "min"), leaves=("minute", "max"),
        busiest=("people", "max")).reset_index()
    if len(by_day) < 2:
        st.caption("Only one day recorded so far — a usual pattern needs"
                   " a few more before it means anything.")
        return
    clock = lambda m: "%02d:%02d" % divmod(int(round(m)), 60)
    st.markdown(
        '<div style="font-size:.84rem;font-weight:650;margin:16px 0 6px;">'
        'On a usual day <span style="font-weight:400;color:#8A949A;">'
        '(%d days recorded)</span></div>'
        '<div style="display:flex;gap:11px;flex-wrap:wrap;">%s%s%s</div>'
        % (len(by_day),
           figure_row("First arrival", clock(by_day["arrives"].mean()),
                      "earliest %s" % clock(by_day["arrives"].min())),
           figure_row("Last to leave", clock(by_day["leaves"].mean()),
                      "latest %s" % clock(by_day["leaves"].max())),
           figure_row("Busiest it gets", int(by_day["busiest"].max()),
                      "typically %d" % round(by_day["busiest"].mean()))),
        unsafe_allow_html=True)


def daily_spans(month, wanted, now):
    """Per room and day: when the first person arrived and when it emptied.

    The departure cannot come from the occupied rows. Only changes are
    recorded, so a room used from ten to six leaves one occupied row at ten,
    and taking the last of those as the departure collapses the whole day to a
    single minute. It has to be the row AFTER the last occupied one -- the
    moment the room went empty.

    Spotted because the bars on this page came out a pixel wide. The same
    mistake was already fixed on one room's own page and not here, which is
    what happens when the same idea is written twice.
    """
    spans = []
    wanted = set(wanted)
    for room, events in month[month["room"].isin(wanted)].groupby("room"):
        events = events.sort_values("timestamp").reset_index(drop=True)
        local = to_local(events["timestamp"])
        days = local.dt.date
        for day, rows in events.groupby(days.values).groups.items():
            rows = sorted(rows)
            busy = [i for i in rows if events.loc[i, "status"] == "occupied"]
            if not busy:
                continue
            arrives = local.iloc[busy[0]]
            after = busy[-1] + 1
            if after < len(events):
                left = local.iloc[after]
            else:
                # Nothing recorded after it: still in use as far as we know.
                left = min(to_local(pd.Series([now])).iloc[0],
                           arrives.normalize() + pd.Timedelta(hours=23,
                                                              minutes=59))
            # Somebody staying past midnight belongs to the day they arrived,
            # but the bar is drawn on a 24-hour scale, so it stops at the end
            # of it rather than wrapping round to the start.
            end_of_day = arrives.normalize() + pd.Timedelta(hours=23, minutes=59)
            left = min(left, end_of_day)
            spans.append({
                "room": room, "day": day,
                "arrives": arrives.hour * 60 + arrives.minute,
                "leaves": max(left.hour * 60 + left.minute,
                              arrives.hour * 60 + arrives.minute),
                "busiest": int(events.loc[busy, "people"].max())})
    return pd.DataFrame(spans)


def wordmark(mode):
    """The company mark, taken from the letterhead.

    Drawn inline rather than through st.image: it is vector, and inlining
    keeps it crisp at any size and lets the dark and light cuts be swapped
    with the theme. Two files because the mark is solid black on the
    letterhead, which disappears on a dark page -- same paths, different fill.

    If the files are missing the name is set in type instead. That is a
    deliberate fallback rather than a guess at artwork: it is obviously
    standing in.
    """
    if ANON:
        return _anon.logo_html(TEXT or "#E6EAED")
    path = os.path.join("assets", "logo-%s.svg"
                        % ("dark" if mode == "dark" else "light"))
    if os.path.exists(path):
        svg = open(path).read()
        return svg.replace("<svg", "<svg style=\"height:26px;width:auto;"
                                   "display:block;\"", 1)
    return ('<span style="font-size:1.06rem;font-weight:650;color:%s;'
            'letter-spacing:-.02em;">Disrupt<span style="opacity:.55;">.com'
            '</span></span>' % (TEXT or "#E6EAED"))


@st.cache_data(ttl=120, show_spinner=False)
def load_meters(days=120):
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                            connect_timeout=10)
    try:
        import meters_view
        return meters_view.load(conn, days)
    finally:
        conn.close()


def write_reading(meter, taken, reading, units, temp, note):
    """One reading, from the page rather than from a command line."""
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                            connect_timeout=10)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO meter_readings (meter, taken, reading, units,"
            " max_temp, note) VALUES (%s,%s,%s,%s,%s,%s)"
            " ON CONFLICT (meter, taken) DO UPDATE SET reading ="
            " EXCLUDED.reading, units = EXCLUDED.units,"
            " max_temp = EXCLUDED.max_temp, note = EXCLUDED.note",
            (meter, taken, reading, units, temp, note))
        conn.commit()
        cur.close()
    finally:
        conn.close()


def write_bill(meter, start, end, units, amount, note):
    """One bill (9 Dec, bill_entry): a bill for the same meter and dates is
    replaced, as log_meter's command line does."""
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                            connect_timeout=10)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO meter_bills (meter, period_start, period_end, units,"
            " amount_rs, note) VALUES (%s,%s,%s,%s,%s,%s)"
            " ON CONFLICT (meter, period_start, period_end) DO UPDATE SET"
            " units = EXCLUDED.units, amount_rs = EXCLUDED.amount_rs,"
            " note = EXCLUDED.note",
            (meter, start, end, units, amount, note or None))
        conn.commit()
        cur.close()
    finally:
        conn.close()


def write_solar(taken, kwh, note):
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                            connect_timeout=10)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO solar_daily (taken, kwh, note) VALUES (%s,%s,%s)"
            " ON CONFLICT (taken) DO UPDATE SET kwh = EXCLUDED.kwh,"
            " note = EXCLUDED.note", (taken, kwh, note))
        conn.commit()
        cur.close()
    finally:
        conn.close()


def _bill_error(e):
    """What to say when a bill could not be saved."""
    if getattr(e, "pgcode", None) == "42501":
        st.error("This page may not write bills yet. An administrator runs "
                 "`sql/13_bills_from_the_page.sql` once in Supabase's SQL "
                 "editor — it lets the page add and correct bills, and "
                 "nothing else.")
    else:
        st.error("Could not save (%s)." % type(e).__name__)


def bill_form(now, meters, bills, days=None):
    """A paper electricity bill typed on the Energy tab (9 Dec, bill_entry):
    the meter, from / to, units, rupees, and the tariff, peak / off-peak
    units and MDI (kept in the row's note), with Rs a unit worked out; then
    the back of the bill's past months, a row each; then the bills as
    entered. Saved only on a button -- a typo far from the usual rate is
    held until Save is pressed again."""
    from datetime import date
    import bill_entry as be
    if st.session_state.pop("bill_reset", False):
        for k in ("bill_units", "bill_rs", "bill_tariff", "bill_peak",
                  "bill_offpeak", "bill_mdi", "bill_note", "bill_back"):
            st.session_state.pop(k, None)
    local = pd.Timestamp.now(tz=PKT)
    codes = list(meters["code"])
    label = {c: METER_NAMES.get(c, (c,))[0] for c in codes}
    done = st.session_state.pop("bill_saved", None)
    if done:
        st.success(done)
    st.caption("Type what the bill says. Rupees: the bill's total for the "
               "month (“payable within due date”). The tariff, peak "
               "/ off-peak units and MDI are optional.")
    first, last = be.last_month(local.date())
    with st.form("bill_form", border=False, enter_to_submit=False):
        top = st.columns(3)
        code = top[0].selectbox("Meter", codes, format_func=label.get,
                                key="bill_meter")
        start = top[1].date_input("Bill from", value=first,
                                  format="DD/MM/YYYY", key="bill_from")
        end = top[2].date_input("Bill to", value=last, format="DD/MM/YYYY",
                                key="bill_to")
        # 14 Dec (Shamroze: "bill daalun to wo khud hi adjust kar le ke ...
        # is tareekh se is tareekh tak aaya hoga"): dates not known -- the
        # month the bill is for, and its dates found in the meter's readings
        auto = st.columns([2, 1])
        guess = auto[0].checkbox(
            "I don't know the bill's dates: work them out from the meter "
            "readings", key="bill_guess")
        months = [(first.year, first.month)]
        for _ in range(5):
            y, m = months[-1]
            months.append((y, m - 1) if m > 1 else (y - 1, 12))
        bill_month = auto[1].selectbox(
            "The bill is for", months, key="bill_month",
            format_func=lambda ym: date(ym[0], ym[1], 1).strftime("%B %Y"))
        mid = st.columns(3)
        units = mid[0].number_input("Units (kWh)", min_value=0.0, value=None,
                                    step=1.0, format="%.0f", key="bill_units")
        amount = mid[1].number_input("Rupees (the bill's total)",
                                     min_value=0.0, value=None, step=1.0,
                                     format="%.0f", key="bill_rs")
        tariff = mid[2].text_input("Tariff (optional)", key="bill_tariff",
                                   placeholder="e.g. A-2(c) TOU")
        low = st.columns(3)
        peak = low[0].number_input("Peak units (optional)", min_value=0.0,
                                   value=None, step=1.0, format="%.0f",
                                   key="bill_peak")
        offpeak = low[1].number_input("Off-peak units (optional)",
                                      min_value=0.0, value=None, step=1.0,
                                      format="%.0f", key="bill_offpeak")
        mdi = low[2].number_input("MDI, kW (optional)", min_value=0.0,
                                  value=None, step=0.1, format="%.1f",
                                  key="bill_mdi")
        note = st.text_input("Note (optional)", key="bill_note")
        sent = st.form_submit_button("Save the bill", type="primary")
    if sent and guess and units:
        g = None
        if days is not None and len(days) and code in days:
            g = be.guess_period(dict(zip(days["day"], days[code])), units,
                                *bill_month)
        if not g:
            st.error("The meter readings cannot place %s units in a 28-33 "
                     "day stretch round %s (too few readings that month, or "
                     "no stretch within 8%%). Type the dates from the bill, "
                     "or leave them as the calendar month."
                     % (format(int(units or 0), ","),
                        date(bill_month[0], bill_month[1], 1).strftime("%B %Y")))
            return
        start, end = g["start"], g["end"]
        note = ("dates worked out from the readings (%s units read, %.1f%% "
                "off)" % (format(int(round(g["units"])), ","), 100 * g["off"])
                + ("; " + note if note else ""))
    if sent:
        mine = bills[bills["meter"] == code] if len(bills) else bills
        have = [(pd.Timestamp(a).date(), pd.Timestamp(b).date())
                for a, b in zip(mine.get("period_start", []),
                                mine.get("period_end", []))]
        errors, warns = be.check_bill(start, end, units, amount, peak,
                                      offpeak, have)
        sig = (code, start, end, units, amount)
        if errors:
            st.error(" ".join(errors))
        elif warns and st.session_state.get("bill_confirm") != sig:
            st.session_state["bill_confirm"] = sig
            st.warning(" ".join(warns) + " If it is right, press Save again.")
        else:
            st.session_state.pop("bill_confirm", None)
            try:
                write_bill(code, start, end, units, amount, be.compose_note(
                    tariff, peak, offpeak, mdi, note))
            except psycopg2.Error as e:
                _bill_error(e)
                return
            load_meters.clear()
            st.session_state["bill_reset"] = True
            st.session_state["bill_saved"] = (
                "Saved: %s, %s to %s — %s units, Rs %s (Rs %.1f a unit)."
                % (label[code], start.strftime("%d %b %Y"),
                   end.strftime("%d %b %Y"), format(int(units), ","),
                   format(int(amount), ","), amount / units))
            st.rerun()

    st.markdown("**From the back of the bill: past months**")
    st.caption("The back of a KE bill lists the last twelve months. One row a "
               "month: the month as 2026-10, its units and rupees. A month "
               "already entered is replaced.")
    back = st.data_editor(
        pd.DataFrame({"month": pd.Series([], dtype="str"),
                      "units": pd.Series([], dtype="float"),
                      "amount": pd.Series([], dtype="float")}),
        num_rows="dynamic", hide_index=True, key="bill_back",
        column_config={
            "month": st.column_config.TextColumn("Month (YYYY-MM)"),
            "units": st.column_config.NumberColumn("Units", format="%.0f"),
            "amount": st.column_config.NumberColumn("Rupees", format="%.0f")})
    back_meter = st.selectbox("These months are for", codes,
                              format_func=label.get, key="bill_back_meter")
    if st.button("Save these months", key="bill_back_save"):
        rows, problems = be.back_rows(back.to_dict("records"))
        if problems:
            st.error(" ".join(problems))
        elif not rows:
            st.warning("Add a month first.")
        else:
            try:
                for a, b, u, rs in rows:
                    write_bill(back_meter, a, b, u, rs, None)
            except psycopg2.Error as e:
                _bill_error(e)
                return
            load_meters.clear()
            st.session_state["bill_reset"] = True
            st.session_state["bill_saved"] = "Saved %d month%s for %s." % (
                len(rows), "" if len(rows) == 1 else "s", label[back_meter])
            st.rerun()

    if len(bills):
        shown = bills[bills["meter"].isin(codes)].copy()
        if len(shown):
            parsed = [be.parse_note(n) for n in shown.get(
                "note", pd.Series([None] * len(shown)))]
            st.markdown("**Bills as entered**")
            st.dataframe(pd.DataFrame({
                "Meter": [label.get(c, c) for c in shown["meter"]],
                "From": pd.to_datetime(shown["period_start"]).dt.strftime(
                    "%d %b %Y"),
                "To": pd.to_datetime(shown["period_end"]).dt.strftime(
                    "%d %b %Y"),
                "Units": shown["units"].astype(float).round(0),
                "Rupees": shown["amount_rs"].astype(float).round(0),
                "Rs a unit": (shown["amount_rs"].astype(float)
                              / shown["units"].astype(float)).round(1),
                "Tariff": [p["tariff"] or "" for p in parsed],
                "Peak units": [p["peak"] for p in parsed],
                "Off-peak units": [p["offpeak"] for p in parsed],
                "MDI kW": [p["mdi"] for p in parsed],
                "Note": [p["note"] for p in parsed]}),
                hide_index=True)


# 17 Dec audit: no meter serial in the public code or on the page (the
# reading form's tip showed it); the label is how a reader finds the meter
METER_NAMES = {"gf_basement": ("Ground floor + basement", ""),
               "first_cafe": ("First floor + cafe", "")}
# The colour of what reading_check says: fine, worth a second look, wrong.
READING_TONES = {"ok": "#2a9d63", "odd": "#c98500", "low": "#e5484d"}
READING_KEYS = ("r_day", "r_time", "r_auto", "solar_units", "max_temp",
                "r_note")


def _reading_form(now, meters, readings, solar):
    """Today's meter readings, the daily job (Shamroze, 18 Nov: "the reading
    entry on the dashboard -- better, nicer, an easy way").

    Both meters side by side, each with its last reading under it, and as
    soon as a number is typed the units since then and the day's pace -- in
    red, and not saved, when it is lower than the last (a meter only goes
    up); in amber when the pace is far from the meter's usual day. When it
    was read can be set (a reading taken at 6:08 and typed at 7); solar and
    the day's high are optional and folded away. One Save.
    """
    import energy_view as ev

    if st.session_state.pop("r_reset", False):
        for key in READING_KEYS + tuple("reading_" + c
                                        for c in meters["code"]):
            st.session_state.pop(key, None)
    local = pd.Timestamp.now(tz=PKT)
    # "When was it read" says now, and keeps saying now while the page stays
    # open -- until somebody sets it themselves (a 6:08 reading typed at 7).
    auto = st.session_state.get("r_auto")
    if "r_day" not in st.session_state or auto == (
            st.session_state.get("r_day"), st.session_state.get("r_time")):
        st.session_state["r_day"] = local.date()
        st.session_state["r_time"] = local.floor("5min").time()
        st.session_state["r_auto"] = (st.session_state["r_day"],
                                      st.session_state["r_time"])
    try:
        est = ev.month_estimate(readings, meters, (67.0, 81.0))
    except Exception:                                       # noqa: BLE001
        est = None
    usual = est["meters"] if est else {}
    lasts = {code: ev.last_reading(readings, code) for code in meters["code"]}

    def today(last):
        return last is not None and \
            last[1].tz_convert(PKT).date() == local.date()

    done = sum(1 for v in lasts.values() if today(v))
    if done == len(lasts):
        chip = ("&#10003; Read today", "rgba(42,157,99,.14)", "#2a9d63")
    elif done:
        chip = ("%d of %d read today" % (done, len(lasts)),
                "rgba(201,133,0,.14)", "#c98500")
    else:
        chip = ("Not read yet today", "rgba(201,133,0,.14)", "#c98500")
    saved = st.session_state.pop("r_saved", None)
    with st.container(border=True):
        st.markdown(
            '<div style="display:flex;align-items:center;gap:10px;flex-wrap:'
            'wrap;margin:2px 0 2px"><span style="font-size:1.15rem;'
            'font-weight:750">Today\u2019s meter readings</span><span style='
            '"font-size:12px;font-weight:650;padding:3px 10px;border-radius:'
            '99px;background:%s;color:%s">%s</span></div><div style="font-'
            'size:.82rem;color:%s;margin-bottom:4px">Once a day, at about the '
            'same hour. Type the whole number on each meter: the units since '
            'the last reading show as soon as you press Enter.</div>'
            % (chip[1], chip[2], chip[0], MUTED), unsafe_allow_html=True)
        if saved:
            st.success(saved)
        # 1 Dec (Shamroze: "aasan sa do, enter karun foran chale jaye"): the
        # numbers in a form -- Enter saves; a wrong one is said after it
        with st.form("reading_form", border=False, enter_to_submit=True):
            when = st.columns(2)
            day = when[0].date_input("Read on", key="r_day",
                                     max_value=local.date(), format="DD/MM/YYYY")
            clock = when[1].time_input("At", key="r_time", step=300)
            at = pd.Timestamp(datetime.combine(day, clock)).tz_localize(PKT)
            cols = st.columns(len(meters))
            typed, checks = {}, {}
            for col, (_, m) in zip(cols, meters.iterrows()):
                code = m["code"]
                name, serial = METER_NAMES.get(code, (m.get("label") or code, ""))
                last = lasts[code]
                with col:
                    value = st.number_input(
                        "%s meter" % name, min_value=0.0, value=None, step=1.0,
                        format="%.0f", key="reading_" + code,
                        placeholder=("e.g. %s" % format(int(last[0]) + 200, ","))
                        if last else "the number on the meter",
                        help="The whole number on the meter's face%s." % (
                            ", serial %s" % serial if serial else ""))
                    # checked against the reading before the time it was
                    # read: typing a typo's own time again corrects it
                    before = ev.reading_before(readings, code, at)
                    check = ev.reading_check(value, before, at,
                                             usual.get(code))
                    check["jump"] = ev.reading_jump(check, usual.get(code))
                    # and no higher than a reading taken after that time
                    fit, why = ev.reading_fits(value, at, readings, code)
                    if fit == "high":
                        check.update(level="low", text=why, jump=False)
                    head = ("Last: <b>%s</b> \u00b7 %s" % (
                        format(int(last[0]), ","),
                        last[1].tz_convert(PKT).strftime("%a %d %b, %I:%M %p")
                        .replace(" 0", " ").replace("AM", "am").replace("PM", "pm"))
                        if last else "No reading yet")
                    said = ('<div style="font-size:13px;font-weight:650;color:%s;'
                            'margin-top:2px">%s</div>'
                            % (READING_TONES[check["level"]], html.escape(
                                check["text"]))) if check["text"] else ""
                    st.markdown('<div style="font-size:12.5px;color:%s;margin-top:'
                                '-6px">%s</div>%s' % (MUTED, head, said),
                                unsafe_allow_html=True)
                typed[code], checks[code] = value, check
            last_sun = ""
            days_sun = solar[~solar["note"].map(ev.month_row)] \
                if len(solar) and "note" in solar.columns else solar
            if len(days_sun):
                row = days_sun.sort_values("taken").iloc[-1]
                last_sun = "Last: %s kWh, %s" % (
                    format(int(float(row["kwh"])), ","),
                    pd.Timestamp(row["taken"]).tz_convert(PKT).strftime("%a %d %b"))
            with st.expander("Solar and today\u2019s high (optional)"):
                extra = st.columns(2)
                solar_kwh = extra[0].number_input(
                    "Solar made today, kWh", min_value=0.0, value=None,
                    step=1.0, format="%.0f", key="solar_units",
                    help="The inverter's figure for the day, read in the evening"
                         " with the meters (the sun is down: the day is whole)."
                         " Typed in the morning, it counts as yesterday's. Not"
                         " its lifetime total.")
                if last_sun:
                    extra[0].caption(last_sun)
                temp = extra[1].number_input(
                    "Today\u2019s high, \u00b0C", min_value=0.0, max_value=60.0,
                    value=None, step=1.0, format="%.0f", key="max_temp")
                note = st.text_input("Anything worth noting", key="r_note")
            wrong = [c for c, k in checks.items() if k["level"] == "low"]
            anything = any(v is not None for v in typed.values()) or solar_kwh
            try:
                sent = st.form_submit_button("Save readings  ↵", type="primary",
                                             width="stretch")
            except TypeError:
                sent = st.form_submit_button("Save readings  ↵", type="primary",
                                             use_container_width=True)
        # 3 Dec: a number far above what the meter could use in the time
        # (an extra digit) is saved only on a second Enter with the same
        # number -- once saved it made every later right reading "lower";
        # a usual reading still goes on one Enter
        jumps = {c: typed[c] for c, k in checks.items()
                 if k.get("jump") and typed.get(c) is not None}
        held = sent and jumps and st.session_state.get("r_confirm") != jumps
        if sent and wrong:
            st.error("A reading that does not fit the meter's other readings "
                     "is not saved (a meter only goes up): check it on the "
                     "meter.")
        elif held:
            st.session_state["r_confirm"] = jumps
            st.warning("%s: far more than the meter uses in that time. Check "
                       "the digits -- if it is right, press Enter again." %
                       "; ".join("%s %s (%s)" % (
                           METER_NAMES.get(c, (c,))[0], format(int(v), ","),
                           checks[c]["text"]) for c, v in jumps.items()))
        elif sent and not anything:
            st.warning("Type a meter's number first.")
    if not sent or wrong or held or not anything:
        return
    st.session_state.pop("r_confirm", None)
    wrote = []
    try:
        for code, value in typed.items():
            if value is None:
                continue
            write_reading(code, at.to_pydatetime(), value, None, temp,
                          note or None)
            k = checks[code]
            wrote.append("%s %s%s" % (
                METER_NAMES.get(code, (code,))[0], format(int(value), ","),
                (" (+%s units)" % format(int(round(k["units"])), ","))
                if k["units"] is not None and k["units"] >= 0 else ""))
        if solar_kwh:
            write_solar(at.to_pydatetime(), solar_kwh, note or None)
            wrote.append("solar %s kWh" % format(int(solar_kwh), ","))
    except psycopg2.Error as e:
        if getattr(e, "pgcode", None) == "42501":
            st.error("This page is connected read-only. An administrator runs"
                     " `sql/08_readings_from_the_page.sql` once to let it"
                     " write meter readings \u2014 and nothing else.")
        else:
            st.error("Could not save (%s)." % type(e).__name__)
        return
    load_meters.clear()
    load_solar.clear()
    st.session_state["r_saved"] = "Saved: %s, read %s." % (
        "; ".join(wrote), at.strftime("%a %d %b %H:%M"))
    st.session_state["r_reset"] = True
    st.rerun()        # the whole page, so the charts below take the reading


# A fragment where Streamlit has them: typing a number reruns the form, not
# the Energy tab under it.
reading_form = (st.fragment(_reading_form) if hasattr(st, "fragment")
                else _reading_form)


@st.cache_data(ttl=900, show_spinner=False, max_entries=8)
def _reading_ledger(readings, meters, solar, at):
    import energy_view as ev
    return ev.reading_ledger(readings, meters, solar, pd.Timestamp(at),
                             days=14)


def _readings_by_date(now, meters, readings, solar):
    """Readings by date, at the end of the meters page (Shamroze, 30 Nov:
    "reading enter krne ka hisaab ... dates k hisaab se roz ka aje ham time
    selection kr k dalden ya lena bhool jae to skip ka option ho or ham
    latest dalden baqi wo assume krle"): the last fortnight a day a line --
    read (when, the number), skipped (its share of the next reading,
    marked assumed) or not read yet -- and under it any day filled in or
    fixed, its time picked, each number checked against the readings
    either side of it (energy_view.reading_fits). A skip stores nothing."""
    import energy_view as ev
    local = pd.Timestamp.now(tz=PKT)
    # 20 Dec: kept while the readings are the same (1 s on every open,
    # drawn inside a folded expander)
    ledger = _reading_ledger(readings, meters, solar,
                             local.floor("10min").isoformat())
    codes = list(meters["code"])
    names = {c: METER_NAMES.get(c, (c,))[0] for c in codes}
    tone = {"assumed": MUTED, "open": MUTED, "due": READING_TONES["odd"]}

    def clock(t):
        return pd.Timestamp(t).tz_convert(PKT).strftime("%I:%M %p") \
            .lstrip("0").replace("AM", "am").replace("PM", "pm")

    def cell(m):
        if m["state"] in ("read", "part"):
            nums = "<br>".join("<b>%s</b> &middot; %s" % (
                format(int(v), ","), clock(t)) for t, v in m["read"])
            more = ("+%s units%s" % (format(int(round(m["units"])), ","),
                                     " (daytime)" if m["state"] == "part"
                                     else "")) if m["units"] is not None \
                else ""
            return nums + ('<div style="font-size:12px;color:%s">%s</div>'
                           % (MUTED, more) if more else "")
        if m["state"] == "assumed":
            return ('<span style="color:%s">skipped &middot; &asymp; %s units '
                    '<i>assumed</i></span>' % (tone["assumed"], format(
                        int(round(m["units"])), ",")))
        if m["state"] == "due":
            return '<span style="color:%s">not read yet</span>' % tone["due"]
        return ('<span style="color:%s">skipped &middot; shared out when the '
                'next reading comes</span>' % tone["open"])

    rows = []
    for it in ledger:
        rows.append('<tr><td style="white-space:nowrap;padding:6px 8px 6px 0;'
                    'vertical-align:top"><b>%s</b></td>%s<td style="padding:'
                    '6px 0;vertical-align:top;text-align:right;color:%s">%s'
                    '</td></tr>' % (
                        it["day"].strftime("%a %d %b"),
                        "".join('<td style="padding:6px 8px;vertical-align:'
                                'top">%s</td>' % cell(it["meters"][c])
                                for c in codes),
                        MUTED, "%s units" % format(int(round(it["solar"])), ",")
                        if it["solar"] is not None else "&ndash;"))
    with st.container(border=True):
        st.markdown(
            '<div style="font-size:1.05rem;font-weight:750;margin:2px 0 2px">'
            'Readings by date</div><div style="font-size:.82rem;color:%s;'
            'margin-bottom:6px">Forgot a day? Skip it: the next reading is '
            'shared over the days between and marked <i>assumed</i>. Or fill '
            'it in below, with the time it was read.</div>'
            '<div style="overflow-x:auto"><table style="width:100%%;font-size:'
            '13px;border-collapse:collapse"><tr style="color:%s;font-size:'
            '12px;text-align:left"><th style="padding:0 8px 4px 0">Day</th>%s'
            '<th style="padding:0 0 4px;text-align:right">Solar</th></tr>%s'
            '</table></div>' % (MUTED, MUTED, "".join(
                '<th style="padding:0 8px 4px">%s</th>' % html.escape(names[c])
                for c in codes), "".join(rows)), unsafe_allow_html=True)
        saved = st.session_state.pop("rb_saved", None)
        if saved:
            st.success(saved)
        st.markdown('<div style="font-size:.95rem;font-weight:700;margin-top:'
                    '8px">Add or fix a day</div>', unsafe_allow_html=True)
        when = st.columns(2)
        days = [it["day"] for it in ledger]
        state = {it["day"]: it for it in ledger}

        def label(d):
            st_ = {m["state"] for m in state[d]["meters"].values()}
            mark = ("read" if st_ <= {"read", "part"} else "not read yet"
                    if "due" in st_ else "skipped")
            return "%s  ·  %s" % (d.strftime("%a %d %b"), mark)
        day = when[0].selectbox("Day", days, format_func=label, key="rb_day")
        at_time = when[1].time_input("Read at", value=datetime(2000, 1, 1,
                                                               18).time(),
                                     key="rb_time", step=300)
        at = pd.Timestamp(datetime.combine(pd.Timestamp(day).date(),
                                           at_time)).tz_localize(PKT)
        cols = st.columns(len(codes))
        typed, levels = {}, {}
        for col, code in zip(cols, codes):
            with col:
                v = st.number_input("%s meter" % names[code], min_value=0.0,
                                    value=None, step=1.0, format="%.0f",
                                    key="rb_" + code)
                level, text = ev.reading_fits(v, at, readings, code)
                if text:
                    st.markdown('<div style="font-size:12.5px;font-weight:650;'
                                'color:%s">%s</div>' % (
                                    READING_TONES["ok" if level == "ok"
                                                  else "low"],
                                    html.escape(text)),
                                unsafe_allow_html=True)
            typed[code], levels[code] = v, level
        bad = [c for c, k in levels.items() if k in ("low", "high")]
        any_typed = any(v is not None for v in typed.values())
        sent = stretch(st.button, "Save this day", key="rb_save",
                       disabled=not any_typed or bool(bad))
    if not sent or at > local:
        if sent:
            st.error("That time has not come yet.")
        return
    wrote = []
    try:
        for code, v in typed.items():
            if v is None:
                continue
            write_reading(code, at.to_pydatetime(), v, None, None,
                          "filled in by date")
            wrote.append("%s %s" % (names[code], format(int(v), ",")))
    except psycopg2.Error as e:
        if getattr(e, "pgcode", None) == "42501":
            st.error("This page is connected read-only. An administrator runs"
                     " `sql/08_readings_from_the_page.sql` once to let it"
                     " write meter readings — and nothing else.")
        else:
            st.error("Could not save (%s)." % type(e).__name__)
        return
    load_meters.clear()
    for k in ["rb_" + c for c in codes]:
        st.session_state.pop(k, None)
    st.session_state["rb_saved"] = "Saved: %s, read %s." % (
        "; ".join(wrote), at.strftime("%a %d %b %H:%M"))
    st.rerun()


readings_by_date = (st.fragment(_readings_by_date) if hasattr(st, "fragment")
                    else _readings_by_date)


def solar_month_form(now, solar, since=None):
    """A month's solar in one number (Shamroze, 26 Nov: "mahine ka pora
    system bana do ... mahina select kar ke total MWh daal dun"): pick the
    month, type its MWh off the inverter's monthly figure, Save. Kept as
    a solar_daily row on the month's first day, noted as a month's total
    (energy_view.solar_months) -- no new table, no new grant. The months
    typed so far below it, each with its kWh a day."""
    import energy_view as ev
    local = pd.Timestamp.now(tz=PKT)
    first = pd.Timestamp(str(since or "2026-10-01")[:7] + "-01")
    have = ev.solar_months(solar)
    # a month typed before the array's start (30 Nov: September's test
    # month) can be corrected too
    if have:
        first = min(first, pd.Timestamp(min(have) + "-01"))
    months = []
    m = pd.Timestamp(local.strftime("%Y-%m-01"))
    while m >= first and len(months) < 36:
        months.append(m.strftime("%Y-%m"))
        m = (m - pd.Timedelta(days=1)).replace(day=1)
    if not months:
        return
    with st.container(border=True):
        st.markdown('<div style="font-size:1.05rem;font-weight:750;margin:2px '
                    '0 2px">Solar, month by month</div><div style="font-size:'
                    '.82rem;color:%s;margin-bottom:4px">The inverter’s '
                    'total for a whole month, in MWh. Typing a month again '
                    'replaces it.</div>' % MUTED, unsafe_allow_html=True)
        cols = st.columns([1.2, 1, 0.8])
        month = cols[0].selectbox(
            "Month", months, key="solar_month",
            format_func=lambda k: pd.Timestamp(k + "-01").strftime("%B %Y")
            + ("  ·  %s saved" % ev.units_label(have[k])
               if k in have else ""))
        mwh = cols[1].number_input("Solar made, MWh", min_value=0.0,
                                   max_value=500.0, value=None, step=0.1,
                                   format="%.2f", key="solar_mwh",
                                   help="1 MWh = 1,000 units (kWh)")
        if mwh is not None:
            cols[1].caption("= %s units" % format(int(round(mwh * 1000)), ","))
        cols[2].markdown('<div style="height:28px"></div>',
                         unsafe_allow_html=True)
        sent = cols[2].button("Save month", key="solar_month_save",
                              disabled=mwh is None, type="primary")
        if have:
            rows = []
            for k in sorted(have, reverse=True):
                start = pd.Timestamp(k + "-01")
                end = (start + pd.Timedelta(days=32)).replace(day=1)
                days = (min(end, pd.Timestamp(local.date()) +
                            pd.Timedelta(days=1)) - start).days \
                    if k == local.strftime("%Y-%m") else (end - start).days
                rows.append('<tr><td>%s</td><td style="text-align:right"><b>'
                            '%.2f MWh</b> <span style="color:%s">(%s units)'
                            '</span></td><td style="text-align:right;color:'
                            '%s">%s units a day</td></tr>'
                            % (start.strftime("%B %Y"), have[k] / 1000.0,
                               MUTED, format(int(round(have[k])), ","), MUTED,
                               format(int(round(have[k] / max(1, days))),
                                      ",")))
            st.markdown('<table style="width:100%%;font-size:13px;border-'
                        'collapse:collapse;margin-top:4px">%s</table>'
                        % "".join(rows), unsafe_allow_html=True)
    if not sent or mwh is None:
        return
    taken = pd.Timestamp(month + "-01").tz_localize(PKT)
    try:
        write_solar(taken.to_pydatetime(), float(mwh) * 1000.0,
                    "%s, %s (%.2f MWh typed)" % (ev.MONTH_NOTE, month,
                                                 float(mwh)))
    except psycopg2.Error as e:
        st.error("Could not save (%s)." % type(e).__name__)
        return
    load_solar.clear()
    st.session_state.pop("solar_mwh", None)
    st.rerun()


def show_analysis(df, recent, now):
    """Where the empty, cooled hours are, and what they would cost.

    The three sources are not equal and the page says so. The bills are
    settled; the meter readings are ours and measured; what the cameras give
    becomes money only through an assumption that has not been replaced
    yet. This page is the third, kept honest, and ends with the rooms to
    fix first -- which is what it is for.
    """
    import analysis_view as av
    import energy_view as ev

    assumptions = load_assumptions()
    window = av.peak_window(assumptions)
    try:
        meters, readings, bills = load_meters()
    except psycopg2.Error:
        meters = bills = pd.DataFrame()
    try:
        # Eight days: the seven it counts and the row each room opened with
        # -- not four weeks (18 Nov: three seconds of the twelve).
        history = load_history(days=8)
    except psycopg2.Error:
        history = recent
    # Seven days of events, not the last day's: this said "last 7 days"
    # over twenty-five hours of history.
    since = now - pd.Timedelta(days=7)
    rows = ev.top_rooms(history, df, since, now, window, assumptions,
                        hours=load_hours())
    peak_h = sum(r["peak_hours"] for r in rows)
    off_h = sum(r["hours"] for r in rows) - peak_h
    rupees = sum(r["rupees"] for r in rows)
    after = (sum(r["after_hours"] for r in rows),
             sum(r["after_rupees"] for r in rows))
    cooled = df[df["has_unit"] & df["alerts"]]
    known = int(cooled["ac_state"].notna().sum()) if len(cooled) else 0
    bill_rate, months = (av.tariff_from_bills(bills, True, meters)
                         if len(bills) and len(meters) else (None, 0))
    rates = (float(assumptions.get("tariff_rs_per_kwh", 67)),
             float(assumptions.get("peak_rs_per_kwh", 81)),
             "%s\u2013%s" % (assumptions.get("peak_start", "?"),
                             assumptions.get("peak_end", "?")))
    st.markdown(ev.analysis_page(
        LINK_BASE.get("theme") or "dark", rows, off_h, peak_h, rupees,
        float(assumptions.get("unit_kw", 1.2)), known, len(cooled), rates,
        bill_rate, months, after=after), unsafe_allow_html=True)

    if "gf_basement" in set(df.get("meter", pd.Series(dtype=object))
                            .dropna()):
        st.warning(
            "October's ground-floor bill charged fixed charges on a **maximum"
            " demand of 38 kW** against a **sanctioned 19**: Rs 47,500 where"
            " 19 kW would cost Rs 23,750. **Rs 285,000 a year.**\n\nA"
            " different lever from everything above: not fewer units, but"
            " fewer things drawing at the same instant. Starting the units"
            " floor by floor instead of all at ten would cut it with nothing"
            " used less.", icon="\u26a1")


def _to_10min(t):
    t = pd.Timestamp(t)
    return t.floor("10min")


@st.cache_data(ttl=900, show_spinner=False, max_entries=8)
def _meter_extras(on_meters, on_rooms, days, until):
    """The rooms on the meters left empty with a unit, and the people in
    them, a day at a time (the Energy tab's "More" charts). Keyed by the
    rooms, the days and a ten-minute clock."""
    import analysis_view as av
    import empty_view as evw
    import energy_view as ev
    end = pd.Timestamp(until)
    try:
        # Only the days the table shows, not four weeks of every room
        # (18 Nov: 79,000 rows, three seconds, fetched again each minute).
        history = load_history(days=min(28, len(days) + 2))
    except psycopg2.Error:
        return None, None
    windows = [(pd.Timestamp(d), min(pd.Timestamp(d) + pd.Timedelta(days=1),
                                     end)) for d in days]
    cooled = ev.cooled_in_windows(history, list(on_meters), windows,
                                  av.peak_window(load_assumptions()))
    # Everybody in the rooms on these meters, a day at a time, only while
    # the loop was watching.
    try:
        beats = load_beats(windows[0][0] - pd.Timedelta(minutes=10),
                           windows[-1][1] + pd.Timedelta(minutes=10))
        alive = [evw.watched(beats, a, b) for a, b in windows]
    except psycopg2.Error:
        alive = None
    usage = ev.person_hours_in_windows(history, list(on_rooms), windows,
                                       alive)
    if alive is not None:
        # A day the cameras saw only part of has too few person-hours for
        # its units: no ratio for it rather than a wrong one.
        usage = [u if sum((y - x).total_seconds() for x, y in al) / 3600
                 >= 20 else None for u, al in zip(usage, alive)]
    return cooled, usage


def show_meters(df, recent, now):
    """The readings, day by day, and the bills, month by month.

    The form is at the top because it is the daily job. Under it, what the
    building used each day and where it came from -- the grid on each meter
    and the panels -- then the hours rooms on those meters sat empty with a
    unit, over the same days, then the bills. Only this campus's meters.
    """
    import analysis_view as av
    import energy_view as ev

    try:
        meters, readings, bills = load_meters()
    except psycopg2.Error:
        st.info("The meter tables are not there yet. An administrator runs"
                " `sql/06_meters.sql` and `sql/07_bills_and_solar.sql` once"
                " in the Supabase SQL editor.")
        return
    solar = load_solar()
    codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
    mine = meters[meters["code"].isin(codes)] if len(meters) else meters
    mode = LINK_BASE.get("theme") or "dark"
    if not len(mine):
        st.markdown(ev.meters_page(mode, None, "daily", mine, bills, None, 0,
                                   [], False, LINK_BASE.get("campus") or ""),
                    unsafe_allow_html=True)
        return

    # 20 Dec (Shamroze: "messy ... kaam ki chezen"): the bill under way on
    # top (drawn into this box further down, once worked out), the form
    # under it -- open until today's readings are in, then folded to a line
    top = st.container()
    local_day = now.tz_convert(PKT).date()
    lasts = [ev.last_reading(readings, c) for c in mine["code"]]
    done = sum(1 for r in lasts
               if r is not None and r[1].tz_convert(PKT).date() == local_day)
    due = done < len(mine)
    with st.expander(("\u26a1 Today\u2019s meter readings \u2014 %s"
                      % ("not read yet" if not done else
                         "%d of %d read" % (done, len(mine))))
                     if due else
                     "\u2713 Today\u2019s meter readings are in \u2014 "
                     "open to fix one", expanded=due):
        reading_form(now, mine, readings, solar)
    if "behind_solar" in mine.columns and \
            mine["behind_solar"].fillna(False).astype(bool).any():
        with st.expander("\u2600\ufe0f Solar: type a whole month's total"):
            solar_month_form(now, solar,
                             load_assumptions().get("solar_since"))
    readings = readings[readings["meter"].isin(codes)]
    table, kind = ev.daily_table(readings, mine, solar)
    cooled_hours = None
    if len(table):
        # 20 Dec: worked out once in ten minutes, not on every open (2-3 s:
        # four weeks of history for two charts folded under "More")
        on_meters = tuple(df[df["has_unit"] & df["alerts"]
                             & df["meter"].isin(codes)]["room"])
        on_rooms = tuple(df[df["meter"].isin(codes)]["room"])
        cooled_hours, usage = _meter_extras(
            on_meters, on_rooms,
            tuple(pd.Timestamp(d).isoformat() for d in table["day"]),
            _to_10min(now).isoformat())
    else:
        usage = None
    a = load_assumptions()
    rate = float(a.get("tariff_rs_per_kwh", 67) or 67)
    rates = (rate, float(a.get("peak_rs_per_kwh", 81) or 81))
    # Right under the form (Shamroze, 17 Nov): units a day, the month's
    # bill at that pace, and units an hour reading to reading.
    my_bills = bills[bills["meter"].isin(codes)] if len(bills) else None
    est = ev.month_estimate(readings, mine, rates, av.peak_window(a))
    # The bill under way, the 7th to the 7th (Shamroze, 24 Nov), when the
    # readings give a day; else the older card, a month at the week's pace.
    days_read = ev.day_series(readings, mine, solar)
    cyc = ev.cycle_estimate(days_read, mine, my_bills, now, bill_day(my_bills, a))
    month = ev.cycle_page(mode, cyc, mine, my_bills) or \
        ev.month_page(mode, est, mine, rates, my_bills)
    # Reading to reading (17 Nov) is the workings behind the days: folded
    # under "More" since every day has its own chart (25 Nov).
    paced = ev.pace_page(mode, readings, mine, rate)
    if month:
        top.markdown(ev.css(mode) + '<div class="ec">' + month
                     + "</div>", unsafe_allow_html=True)
    st.markdown(ev.meters_page(
        mode, table, kind, mine, my_bills if my_bills is not None else bills,
        cooled_hours, rate,
        ev.suspicious(readings, mine), True, LINK_BASE.get("campus") or "",
        usage, {"since": a.get("solar_since"),
                "full_from": a.get("solar_full_from"),
                "kw": a.get("solar_kw"),
                # 20 Dec: the inverter's total is typed once a month now
                "months": ev.solar_months(load_solar(400))},
        None, bills_inline=False, days=days_read, more_first=paced),
        unsafe_allow_html=True)
    # The bills' year as a Streamlit control: the page's 30-second refresh
    # put an HTML switch back to this year every time (20 Nov).
    years = ev.bill_years(my_bills, mine)
    view = None
    if years:
        st.markdown(ev.css(mode) + '<div class="ec">'
                    + ev.bills_heading(mode, mine) + "</div>",
                    unsafe_allow_html=True)
    if len(years) > 1:
        names = [label for _, label in years]
        if hasattr(st, "segmented_control"):
            pick = st.segmented_control("Bills for", names, default=names[0],
                                        key="bills_year")
        else:
            pick = st.radio("Bills for", names, horizontal=True,
                            key="bills_year")
        view = dict((label, key) for key, label in years).get(pick, "a")
    st.markdown(ev.css(mode) + '<div class="ec">' + ev.bills_section(
        mode, my_bills, mine, view or "a",
        ev.month_expected(est, mine, my_bills), heading=False) + "</div>",
        unsafe_allow_html=True)
    # 9 Dec (Shamroze: "Claude na ho to bhi bill daal sakun"): the paper
    # bill typed here -- its dates, units, rupees, tariff, peak / off-peak
    # and MDI -- and the back of the bill's past months
    with st.expander("Add a bill (from the paper bill)"):
        guarded("Add a bill", lambda: bill_form(now, mine, bills, days_read))
    # 30 Nov (Shamroze): the readings by date -- a day filled in or fixed, a
    # forgotten one skipped and assumed. 1 Dec ("ajeeb si"): folded away,
    # opened only when a past day needs fixing
    with st.expander("Fix or fill a past day's reading"):
        readings_by_date(now, mine, readings, solar)
    with st.expander("Every reading, as entered"):
        if len(readings):
            shown = readings.copy()
            shown["taken"] = shown["taken"].dt.tz_convert(PKT).dt.strftime(
                "%d %b %H:%M")
            st.dataframe(shown, hide_index=True)
        if len(solar):
            sun = solar.copy()
            sun["taken"] = pd.to_datetime(sun["taken"], utc=True) \
                .dt.tz_convert(PKT).dt.strftime("%d %b %H:%M")
            st.dataframe(sun, hide_index=True)


@st.cache_data(ttl=120, show_spinner=False)
def load_solar(days=120):
    """What the panels made, as typed into the form; empty if no table."""
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
    except psycopg2.Error:
        return pd.DataFrame(columns=["taken", "kwh", "note"])
    try:
        return pd.read_sql_query(
            "SELECT taken, kwh, note FROM solar_daily"
            " WHERE taken >= now() - interval '%d days' ORDER BY taken"
            % days, conn)
    except Exception:                                       # noqa: BLE001
        return pd.DataFrame(columns=["taken", "kwh", "note"])
    finally:
        conn.close()


@st.cache_data(ttl=30, show_spinner=False)
def load_beats_since(hours):
    """Every heartbeat in the last so many hours.

    The front pages need yesterday evening as well as today -- when the last
    person left -- and the beats load_state brings cover twenty-five hours,
    which at eleven at night no longer reaches back to yesterday's ten.
    """
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE, connect_timeout=10)
    try:
        beats = pd.read_sql_query(
            "SELECT timestamp FROM heartbeat"
            " WHERE timestamp >= now() - interval '%d hours'"
            " ORDER BY timestamp" % int(hours), conn)
    finally:
        conn.close()
    return pd.to_datetime(beats["timestamp"], utc=True).tolist()


def stretch(widget, *args, **kwargs):
    """A widget as wide as its column, on old Streamlit and new alike.

    use_container_width is on its way out and width="stretch" is how newer
    versions say it; the laptop and the cloud do not run the same version,
    and a TypeError on either takes the whole page down.
    """
    try:
        return widget(*args, width="stretch", **kwargs)
    except TypeError:
        return widget(*args, use_container_width=True, **kwargs)


def anchor(name):
    """An empty mark a jump chip scrolls to (jump_chips)."""
    return '<div id="%s" style="scroll-margin-top:12px"></div>' % name


def jump_chips(mode, parts):
    """A row of chips, each going straight to a part of a long page
    (anchor); styled by app_chrome's .ec-jump. One row that scrolls
    sideways on a phone."""
    return '<div class="ec-jump">%s</div>' % "".join(
        '<a href="#%s" target="_self">%s</a>' % (a, html.escape(label))
        for a, label in parts)


def app_chrome(mode):
    """Streamlit's own surfaces, set to the page's palette.

    config.toml sets them once at start-up and cannot follow a theme switch,
    so they are set here on every run. The sidebar is gone -- the views are
    a row along the top now -- and the page is held to a readable width.
    """
    t = THEMES[mode]
    return (
        "<style>%(imp)s"
        ".stApp { background: %(page)s; color: %(text)s;"
        " font-family: %(font)s; -webkit-font-smoothing: antialiased; }"
        # disrupt.com's serif for every page's headings (17 Dec night)
        " .stApp h1, .stApp h2, .stApp h3 { font-family: %(serif)s"
        " !important; font-weight: 450 !important;"
        " letter-spacing: -.02em; }"
        "header[data-testid='stHeader'], div[data-testid='stToolbar'],"
        " div[data-testid='stDecoration'] { background: transparent !important; }"
        # The sidebar is back (17 Nov, Envoy's look): every section down the
        # left, in the page's own colours. On a phone it folds away and the
        # row of tabs along the top is the way round.
        "section[data-testid='stSidebar'] { background: %(surface)s;"
        " border-right: 1px solid %(line)s; }"
        "section[data-testid='stSidebar'] button { justify-content: flex-start;"
        " border: none !important; font-size: 15px; box-shadow: none; }"
        "section[data-testid='stSidebar'] button[kind='secondary'],"
        " section[data-testid='stSidebar'] button[data-testid*='secondary']"
        " { background: transparent !important; color: %(text)s !important; }"
        "section[data-testid='stSidebar'] button[kind='secondary']:hover,"
        " section[data-testid='stSidebar'] button[data-testid*='secondary']:hover"
        " { background: %(sunken)s !important; }"
        "section[data-testid='stSidebar'] button[kind='primary'],"
        " section[data-testid='stSidebar'] button[data-testid*='primary']"
        # 20 Dec: the open view in the page's blue (red is for faults only)
        " { background: %(cool_bg)s !important; color: %(cool_fg)s"
        " !important; font-weight: 700; }"
        # 20 Dec: a popover (the meter button, menus) in the page's colours;
        # config.toml's dark kept it black on the light page
        " div[data-testid='stPopoverBody']:not(:has(.chat-head))"
        " { background: %(surface)s !important; color: %(text)s !important;"
        " border: 1px solid %(line)s !important; border-radius: 16px"
        " !important; }"
        "section[data-testid='stSidebar'] button p { color: inherit !important;"
        " text-align: left; }"
        # Streamlit 1.65 centres a button's label in a div of its own: the
        # sections sat in the middle of the sidebar (25 Nov).
        "section[data-testid='stSidebar'] button > div"
        " { justify-content: flex-start !important; }"
        "div[data-testid='stMainBlockContainer'], .block-container"
        " { max-width: 1260px; padding-top: 1.1rem; padding-bottom: 3rem; }"
        # Nothing to see takes no room (19 Nov: on a phone the campus page
        # began 90 px down). An empty placeholder, the half-minute refresh's
        # iframe and a markdown carrying only a <style> -- whose rules apply
        # out of the layout just the same -- each cost a 16 px gap.
        "div[data-testid='stElementContainer']:has(> div[data-testid='stEmpty']),"
        " div[data-testid='stElementContainer']:has(div[data-testid="
        "'stMarkdownContainer'] > style:only-child) { display: none !important; }"
        # 21 Dec: the same for several <style>s in one block and for an
        # empty mark to scroll to (Presence began 32 px low by those two);
        # out of the row, not hidden, or there is nothing to scroll to.
        " div[data-testid='stElementContainer']:has(div[data-testid="
        "'stMarkdownContainer'] > style:first-child):not(:has(div[data-testid="
        "'stMarkdownContainer'] > :not(style))),"
        " div[data-testid='stElementContainer']:has(div[data-testid="
        "'stMarkdownContainer'] > div[id]:only-child:empty)"
        " { position: absolute !important; }"
        ".st-key-rooms_refresh, .st-key-nav_scroll { position: absolute"
        " !important; width: 0 !important; height: 0 !important;"
        " overflow: hidden !important; }"
        # Every text colour Streamlit sets, set to the palette's -- except
        # inside the front pages (.ec), which carry their own greys and lose
        # them to a rule this broad.
        ":where(.stApp) :is(div, p, span, label, li, h1, h2, h3)"
        ":not(.ec, .ec *) { color: %(text)s; }"
        ".stApp [data-testid='stCaptionContainer'],"
        " .stApp [data-testid='stCaptionContainer'] * { color: %(muted)s; }"
        "div[data-testid='stMetricValue'] { color: %(text)s; }"
        "div[data-testid='stMetricLabel'], div[data-testid='stMetricLabel'] *"
        " { color: %(muted)s; }"
        "hr { border-color: %(line)s; }"
        # While a click is worked out, Streamlit dims the whole page to a
        # third: a flash of grey on every press. A light dim says the same.
        "[data-stale='true'], .stale-element { opacity: .82 !important;"
        " transition: opacity .2s ease !important; }"
        # Streamlit's own bar -- deploy button and menu -- is for whoever
        # runs the server, not for the people reading the page.
        "header[data-testid='stHeader'] { display: none !important; }"
        # The view switch: a row of pills in one tray, the chosen one lifted,
        # like the nav on the drawn option.
        " div[data-testid='stButtonGroup'] [role='radiogroup']"
        " { background: %(surface)s; border: 1px solid %(line)s;"
        " border-radius: 12px; padding: 4px; gap: 2px; flex-wrap: wrap; }"
        " div[data-testid='stButtonGroup'] button { border: none !important;"
        " background: transparent !important; box-shadow: none !important;"
        " border-radius: 9px !important; min-height: 34px; }"
        " div[data-testid='stButtonGroup'] button p { color: %(muted)s"
        " !important; font-weight: 550; font-size: 13.5px; }"
        " div[data-testid='stButtonGroup'] button:hover p"
        " { color: %(text)s !important; }"
        " div[data-testid='stButtonGroup'] button[aria-checked='true']"
        " { background: %(sunken)s !important; }"
        " div[data-testid='stButtonGroup'] button[aria-checked='true'] p"
        " { color: %(text)s !important; }"
        # The readings form's Save: dark on dark in the light theme (17
        # Nov) -- the page's own colours, and plainly a button.
        " div[data-testid='stFormSubmitButton'] button { background:"
        " %(text)s !important; border: none !important;"
        " border-radius: 10px !important; }"
        " div[data-testid='stFormSubmitButton'] button p { color: %(surface)s"
        " !important; font-weight: 650; }"
        # The readings form's Save (18 Nov): white on blue, and when there
        # is nothing to save still plainly a button, not loose grey text.
        " div[data-testid='stMainBlockContainer'] button[kind='primary']"
        " { border-radius: 10px !important; min-height: 44px; }"
        " div[data-testid='stMainBlockContainer'] button[kind='primary'] p"
        " { color: #ffffff !important; font-weight: 650; }"
        " div[data-testid='stMainBlockContainer'] button[kind='primary']"
        ":disabled { background: %(sunken)s !important;"
        " border: 1px solid %(line)s !important; }"
        " div[data-testid='stMainBlockContainer'] button[kind='primary']"
        ":disabled p { color: %(muted)s !important; }"
        # Every other button (Back, Skip, Yes, No, Lock Progress) kept
        # config.toml's dark fill under the page's dark ink: black on black
        # in the light theme (24 Nov, naming the desks). The page's colours.
        " div[data-testid='stMainBlockContainer'] div[data-testid='stButton']"
        " button[kind='secondary'] { background: %(surface)s !important;"
        " border: 1px solid %(line)s !important;"
        " border-radius: 10px !important; }"
        " div[data-testid='stMainBlockContainer'] div[data-testid='stButton']"
        " button[kind='secondary'] p { color: %(text)s !important;"
        " font-weight: 600; }"
        " div[data-testid='stMainBlockContainer'] div[data-testid='stButton']"
        " button[kind='secondary']:hover { background: %(sunken)s"
        " !important; }"
        # And a progress bar's empty track, which read as a full black bar.
        " .stApp [data-testid='stProgress'] [role='progressbar'] > div"
        " { background: %(line)s !important; }"
        " div[data-testid='stPopover'] button { background: %(surface)s"
        " !important; border: 1px solid %(line)s !important;"
        " border-radius: 12px !important; min-height: 44px; }"
        " div[data-baseweb='input'], div[data-baseweb='select'] > div,"
        " div[data-baseweb='base-input'] { background: %(surface)s; }"
        # config.toml is dark, so in the light theme every box kept a dark
        # inside and near-white text: the Days dates on "Who comes when"
        # could not be read. The boxes, their text, and the lists they open
        # follow the page instead.
        " div[data-baseweb='input'], div[data-baseweb='base-input'],"
        " div[data-baseweb='select'] > div, div[data-baseweb='textarea']"
        " { background: %(surface)s !important;"
        " border-color: %(line)s !important; }"
        " .stApp input, .stApp textarea { color: %(text)s !important;"
        " -webkit-text-fill-color: %(text)s !important;"
        " background: transparent !important; caret-color: %(text)s; }"
        " .stApp input::placeholder { color: %(muted)s !important;"
        " -webkit-text-fill-color: %(muted)s !important; }"
        " div[data-baseweb='select'] div, div[data-baseweb='select'] span"
        " { color: %(text)s !important; }"
        " div[data-baseweb='select'] svg, .stApp [data-testid='stSelectbox'] svg"
        " { fill: %(muted)s !important; color: %(muted)s !important; }"
        " div[data-baseweb='popover'] ul, div[data-baseweb='popover'] li,"
        " div[data-baseweb='menu'], div[data-baseweb='calendar']"
        " { background: %(surface)s !important; color: %(text)s !important; }"
        " div[data-baseweb='calendar'] div, div[data-baseweb='calendar'] button"
        " { color: %(text)s; }"
        # Newer Streamlit draws the same boxes with react-aria, not baseweb.
        " .stApp [data-testid$='InputField'],"
        " .stApp [data-testid='stTextInputRootElement'],"
        " .stApp [data-testid='stNumberInputContainer'],"
        " .stApp [data-rac][role='group']"
        " { background: %(surface)s !important;"
        " border-color: %(line)s !important; }"
        " [role='listbox'], [role='listbox'] [role='option'],"
        " [data-rac][role='dialog'] { background: %(surface)s;"
        " color: %(text)s; }"
        # An unticked box and an unchosen radio kept the dark theme's fill,
        # which on a light page reads as ticked and chosen -- "By room"
        # looked selected beside the one that was.
        " .stApp [data-testid='stCheckbox'] label:has(input:not(:checked))"
        " > span + div { background: %(surface)s !important;"
        " border: 1.5px solid %(muted)s !important; }"
        " .stApp [data-testid='stRadio'] label:has(input:not(:checked))"
        " > div:first-of-type > div { background: %(surface)s !important;"
        " box-shadow: inset 0 0 0 1.5px %(muted)s !important; }"
        " .stApp [data-testid='stRadio'] label:has(input:not(:checked))"
        " > div:first-of-type > div > div { background: transparent"
        " !important; }"
        # 3 Dec (UI pass): on a phone the twelve tabs wrapped into four
        # rows -- half the first screen before any figure. One row that
        # scrolls sideways, faded at its end so it reads as "more this way".
        # the jump chips of a long page (jump_chips)
        " .ec-jump { display: flex; gap: 6px; overflow-x: auto;"
        " scrollbar-width: none; margin: 2px 0 6px; padding-bottom: 2px; }"
        " .ec-jump::-webkit-scrollbar { display: none; }"
        " .ec-jump a { flex: 0 0 auto; padding: 6px 12px;"
        " border-radius: 999px; border: 1px solid %(line)s;"
        " background: %(surface)s; color: %(text)s !important;"
        " font-size: 12.5px; font-weight: 600;"
        " text-decoration: none !important; white-space: nowrap; }"
        " .ec-jump a:hover { background: %(sunken)s; }"
        " @media (max-width: 640px) {"
        " .st-key-nav_primary [role='radiogroup'] { flex-wrap: nowrap"
        " !important; overflow-x: auto; scrollbar-width: none;"
        " -webkit-overflow-scrolling: touch;"
        " -webkit-mask-image: linear-gradient(90deg, #000 88%%,"
        " transparent); mask-image: linear-gradient(90deg, #000 88%%,"
        " transparent); }"
        " .st-key-nav_primary [role='radiogroup']::-webkit-scrollbar"
        " { display: none; }"
        " .st-key-nav_primary [role='radiogroup'] button"
        " { flex: 0 0 auto; }"
        " div[data-testid='stMainBlockContainer'], .block-container"
        " { padding-top: .6rem; } }"
        "" % dict(t, font=overview.FONT, serif=overview.SERIF,
                  imp=overview.FONT_IMPORT, cool_bg=t["ink"]["Cool"]["bg"],
                  cool_fg=t["ink"]["Cool"]["fg"])) + nav_sections.css(t) + \
        "</style>"


def _beats_query(start, end):
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE, connect_timeout=10)
    try:
        return ledger_data.beats_between(conn, start, end)
    finally:
        conn.close()


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=32)
def _beats_past(start_iso, end_iso):
    """The beats of finished days: they do not change, so six hours."""
    return _beats_query(pd.Timestamp(start_iso), pd.Timestamp(end_iso))


@st.cache_data(ttl=60, show_spinner=False, max_entries=8)
def _beats_today(start_iso, end_iso):
    """Today's beats, a minute old at most."""
    return _beats_query(pd.Timestamp(start_iso), pd.Timestamp(end_iso))


def load_beats(start, end):
    """Every heartbeat in a window: when the loop was running.

    3 Dec: every page asked the database for its window again on every run
    (a month of beats for Energy, 1.5 s). The finished days are kept six
    hours from the window's own day (load_history's split), today's a
    minute, and the window is cut out of them -- the same beats."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    start = start.tz_localize("UTC") if start.tzinfo is None else start
    end = end.tz_localize("UTC") if end.tzinfo is None else end
    split = (pd.Timestamp.now(tz=PKT).normalize() - HISTORY_SPLIT
             ).tz_convert("UTC")
    out = []
    if start < split:
        lo = start.tz_convert("UTC").floor("D")
        out += _beats_past(lo.isoformat(), split.isoformat())
    if end > split:
        until = pd.Timestamp.now(tz="UTC").floor("min") + pd.Timedelta(
            minutes=1)
        out += _beats_today(split.isoformat(), until.isoformat())
    return [b for b in out if start <= b < end]


@st.cache_data(ttl=60, show_spinner=False)
def load_events_between(start, end):
    """Every change in a window, plus each room's state as it opened.

    Only changes are written, so a room empty since last night has no row
    in today at all; the one row before the window says what it was doing
    when the window opened, and the morning reads empty rather than blank.
    """
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                            connect_timeout=10)
    try:
        return ledger_data.events_between(conn, start, end)
    finally:
        conn.close()


def show_empty(df, now):
    """Which rooms sat empty, and for how long -- one day, room by room."""
    import empty_view as evw

    local_today = now.tz_convert(PKT).date()
    days = [local_today - timedelta(days=k) for k in range(8)]
    names = ["Today", "Yesterday", "Last 7 days"] + \
        [d.strftime("%a %d %b") for d in days[2:]]
    c1, c2, c3 = st.columns([2, 3, 2])
    with c1:
        picked = st.selectbox("Day", names, index=0, key="empty_day")
    with c2:
        windows = {"Working hours": evw.WORKING, "Whole day": evw.WHOLE,
                   "After hours": evw.AFTER}
        which_label = st.radio("Hours", list(windows), horizontal=True,
                               key="empty_which",
                               label_visibility="collapsed")
    with c3:
        scope = st.radio("Rooms", ["With a unit", "Every room"],
                         horizontal=True, key="empty_scope",
                         label_visibility="collapsed")
    which = windows[which_label]
    rooms_here = df if scope == "Every room" else df[df["has_unit"]]
    op = (hours or {}).get("operations", {})
    window_text = {
        evw.WORKING: "working hours, %s to %s" % (op.get("start", "10:00"),
                                                   op.get("end", "20:00")),
        evw.WHOLE: "the whole day, midnight to midnight",
        evw.AFTER: "before and after working hours"}[which]
    if picked == "Last 7 days":
        week_days = sorted(days[:7])
        first = pd.Timestamp(year=week_days[0].year, month=week_days[0].month,
                             day=week_days[0].day, tz=PKT).tz_convert("UTC")
        try:
            events = load_events_between(first, now)
            beats = load_beats(first - evw.VOUCH, now + evw.VOUCH)
        except psycopg2.Error as e:
            st.error("Could not read the week (%s)." % type(e).__name__)
            return
        rows = evw.week(events, rooms_here, week_days, hours, now, beats,
                        which)
        # What each room's AC wasted, a day on average, over the same days
        # and hours (Shamroze, 12 Nov): the ledger, span by span.
        waste, counted_days = {}, 0
        upto = _to_5min(now)
        try:
            for d in week_days:
                spans = evw.windows_for(d, hours, now, which)
                if not spans:
                    continue
                counted_days += 1
                for a, b in spans:
                    b = min(b, upto)
                    if b <= a:
                        continue
                    fn = cached_ledger_past if b < upto else cached_ledger
                    for r in fn(pd.Timestamp(a).tz_convert("UTC").isoformat(),
                                pd.Timestamp(b).tz_convert("UTC").isoformat(),
                                campus):
                        waste[r["room"]] = waste.get(r["room"], 0.0) \
                            + r["waste_rs"]
        except psycopg2.Error:
            waste = {}
        if counted_days:
            waste = {k: v / counted_days for k, v in waste.items()}
        st.markdown(evw.week_page(LINK_BASE.get("theme") or "dark", rows,
                                  week_days, evw.empty_now(df, now),
                                  window_text, LINK_BASE, waste),
                    unsafe_allow_html=True)
        return
    day = days[[n for n in names if n != "Last 7 days"].index(picked)]
    spans = evw.windows_for(day, hours, now, which)
    if day == local_today:
        window_text += ", so far"
    day_text = "%s, %s" % (picked if picked in ("Today", "Yesterday")
                           else day.strftime("%A"),
                           day.strftime("%d %B").lstrip("0"))
    if spans:
        start, end = spans[0][0], spans[-1][1]
        if which == evw.AFTER:
            midnight = pd.Timestamp(year=day.year, month=day.month,
                                    day=day.day, tz=PKT)
            start = midnight.tz_convert("UTC")
            end = min(midnight + pd.Timedelta(days=1), now)
            end = pd.Timestamp(end).tz_convert("UTC")
        try:
            events = load_events_between(start, end)
            beats = load_beats(start - evw.VOUCH, end + evw.VOUCH)
        except psycopg2.Error as e:
            st.error("Could not read the day (%s)." % type(e).__name__)
            return
        alive = evw.watched(beats, start, end)
        rows = evw.ledger(events, rooms_here, spans, alive)
        window_m = sum(evw.minutes(a, b) for a, b in spans)
        watched_m = sum(evw.minutes(max(a, x), min(b, y))
                        for a, b in spans for x, y in alive
                        if min(b, y) > max(a, x))
        coverage = (watched_m, window_m)
    else:
        start = end = None
        rows, coverage = [], None
    st.markdown(evw.page(LINK_BASE.get("theme") or "dark", rows,
                         evw.empty_now(df, now), start, end, day_text,
                         window_text, LINK_BASE, coverage),
                unsafe_allow_html=True)


@st.cache_data(ttl=300, show_spinner=False)
def cached_ledger(start_iso, end_iso, campus=None):
    """energy_rooms.ledger over [start, end) for one campus, or all (None).

    Cached five minutes and keyed by text: it walks every room with a unit
    through its day, about two seconds a day for both campuses, and Who
    comes when's week asks for seven of them.
    """
    return _ledger(start_iso, end_iso, campus)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cached_ledger_past(start_iso, end_iso, campus=None):
    """The same, for a stretch that has ended: six hours, it will not move."""
    return _ledger(start_iso, end_iso, campus)


def _ledger_version():
    """A short hash of everything a finished day's ledger is made from but
    its rows: the code, the rooms, the assumptions and how many units a
    camera reads. Part of the key of the days kept on disk, so a change to
    any of them works them out anew.

    22 Dec: the rooms as they are read, not rooms.yaml's bytes -- a note or
    an ignore zone written there changes no ledger, and threw away every
    day kept."""
    import hashlib
    h = hashlib.sha1()

    def files(*names):
        for name in names:
            try:
                with open(name, "rb") as f:
                    h.update(f.read())
            except OSError:
                pass
    files("energy_rooms.py", "ledger_data.py", "analysis_view.py",
          "day_story.py", "empty_view.py", "campus_view.py", "floors_view.py")
    try:
        import campus_view
        for part in (load_rooms_config().to_csv(index=False),
                     sorted(load_assumptions().items(), key=str),
                     sorted(campus_view.calibrated_counts().items())):
            h.update(str(part).encode("utf-8"))
    except Exception:                                       # noqa: BLE001
        files("rooms.yaml", "ac_units.yaml")
    return h.hexdigest()[:12]


LEDGER_VERSION = _ledger_version()


@st.cache_data(show_spinner=False, persist="disk", max_entries=200)
def cached_past_day(day_iso, version, _rows):
    """The ledger of one finished day, both campuses, from the local midnight
    day_iso. _rows(start) gives the events and beats from start on: asked
    only when the day is not kept."""
    d0 = pd.Timestamp(day_iso)
    d1 = (d0 + pd.Timedelta(days=1)).tz_convert("UTC")
    d0 = d0.tz_convert("UTC")
    events, beats = _rows(d0)
    return ledger_data.ledger_for(load_rooms_config(), events, beats,
                                  load_assumptions(), d0, d1, None)


def cached_past_days(first_iso, n, campus, version):
    """The ledgers of n finished days from the local midnight first_iso,
    as a tuple, oldest first.

    18 Nov: a page asking for a week or two of days asked the database twice
    a day and worked each day out on its own -- half a minute for the
    Savings tab. Now one read for the whole stretch, and kept on disk: a
    finished day does not change, so it is worked out once, and again only
    when `version` (_ledger_version) says the code or the rooms changed.

    22 Dec: each day kept by itself, whatever stretch or campus asks for it.
    They were kept by the stretch, and a stretch begins a day later every
    morning: its thirteen days were worked out again each day, for each
    campus and each length. The read begins at the first day not kept."""
    first = pd.Timestamp(first_iso)
    end = (first + pd.Timedelta(days=n)).tz_convert("UTC")
    held = []

    def rows(start):
        if not held:
            held.append((load_events_between(start, end),
                         load_beats(start - pd.Timedelta(minutes=10),
                                    end + pd.Timedelta(minutes=10))))
        return held[0]
    out = []
    for i in range(n):
        led = cached_past_day((first + pd.Timedelta(days=i)).isoformat(),
                              version, rows)
        out.append(led if campus is None else
                   [r for r in led if r.get("campus") == campus])
    return tuple(out)


# A day is finished, for keeping, once its last beats are in: the loop's
# heartbeat a few minutes past midnight still vouches for its last minutes.
SETTLED = pd.Timedelta(minutes=20)


def week_ledgers(local, campus, days=7):
    """[(date, ledger, so_far)] for the last `days` days, today last."""
    midnight = local.normalize()
    first = midnight - pd.Timedelta(days=days - 1)
    settled = local >= midnight + SETTLED
    n_past = days - 1 if settled else days - 2
    past = cached_past_days(first.isoformat(), n_past, campus,
                            LEDGER_VERSION) if n_past > 0 else ()
    out = [((first + pd.Timedelta(days=i)).date(), list(led), False)
           for i, led in enumerate(past)]
    if not settled and days >= 2:
        # Yesterday, just after midnight: not yet kept, worked out afresh.
        y0 = midnight - pd.Timedelta(days=1)
        out.append((y0.date(), cached_ledger(
            y0.tz_convert("UTC").isoformat(),
            midnight.tz_convert("UTC").isoformat(), campus), False))
    a = midnight.tz_convert("UTC").isoformat()
    b = pd.Timestamp(_to_5min(local)).tz_convert("UTC").isoformat()
    out.append((midnight.date(), cached_ledger(a, b, campus), True))
    return out


def _ledger(start_iso, end_iso, campus=None):
    start, end = pd.Timestamp(start_iso), pd.Timestamp(end_iso)
    events = load_events_between(start, end)
    beats = load_beats(start - pd.Timedelta(minutes=10),
                       end + pd.Timedelta(minutes=10))
    return ledger_data.ledger_for(load_rooms_config(), events, beats,
                                  load_assumptions(), start, end, campus)


def past_workdays(today, month, n=10):
    """The last n working days before today that the history reaches back
    to, as local midnights, oldest first."""
    first_day = to_local(month["timestamp"]).min().date()
    op_days = [d.strip().lower()[:3] for d in
               (load_hours() or {}).get("operations", {}).get(
                   "days", ["mon", "tue", "wed", "thu", "fri"])]
    past, d = [], today - timedelta(days=1)
    while len(past) < n and d >= first_day:
        if DAY_NAMES[d.weekday()] in op_days:
            past.append(d)
        d -= timedelta(days=1)
    return [pd.Timestamp(x).tz_localize(PKT) for x in sorted(past)]


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cached_ac_timings(day_iso):
    """Recommended AC timings for every room with a unit, both campuses.

    From the ten working days before day_iso: each room's people half hour
    by half hour (ac_plan.plan), and for a room a camera reads, what its
    units were seen doing (ac_plan.ran). Shared by Who comes when and the
    front page's "Recommended AC timings" (Shamroze, 13 Nov), and cached for
    six hours, keyed by the day: it walks every room through ten finished
    days (3 Dec: half an hour made Who comes when a 45 s page twice an hour).
    """
    import ac_plan
    import campus_view
    import day_story as ds
    import empty_view as evw

    today = pd.Timestamp(day_iso).date()
    rooms_cfg = load_rooms_config()
    month = load_history(days=21)
    if month.empty:
        return []
    starts = past_workdays(today, month)
    if not starts:
        return []
    seen = load_beats(starts[0] - pd.Timedelta(minutes=15),
                      starts[-1] + pd.Timedelta(days=1, minutes=15))
    read = campus_view.calibrated_counts()
    a = load_assumptions()
    rate = float(a.get("tariff_rs_per_kwh", 67) or 67)
    duty = float(a.get("ac_duty", 1.0) or 1.0)
    hours = work_hours()
    by_room = {n: r.sort_values("timestamp") for n, r in month.groupby("room")}
    none = month.iloc[0:0]
    items = []
    for _, room in rooms_cfg.iterrows():
        units = int(room.get("ac_count") or 0) if room.get("has_unit") else 0
        if units < 1 or not room.get("alerts", True):
            continue
        mine = by_room.get(room["room"], none)
        mins, ran_mins = [], []
        stamps = list(mine["timestamp"]) if len(mine) else []
        if read.get(room["room"]) and len(mine):
            # Units seen running on each row: the count where written, 0 for
            # a reading of off, unknown for no reading.
            values = []
            for _, r in mine.iterrows():
                n = r.get("ac_units_on")
                if n is not None and n == n:
                    values.append(int(n))
                elif r.get("ac_state") == "off":
                    values.append(0)
                elif r.get("ac_state") == "on":
                    values.append(1)
                else:
                    values.append(None)
        for s0 in starts:
            s1 = s0 + pd.Timedelta(days=1)
            mins.append(ds.by_minute(ds.spells(mine, s0, s1, seen), s0))
            if read.get(room["room"]) and stamps:
                i = max(0, sum(1 for t in stamps if t < s0) - 1)
                j = sum(1 for t in stamps if t < s1)
                ran_mins.append(ac_plan.units_minutes(
                    stamps[i:j], values[i:j], s0, evw.watched(seen, s0, s1)))
        ran = ac_plan.ran(ran_mins) if ran_mins else None
        # Every unit read: the most ever seen running is enough for the
        # busiest half hour (ac_plan.plan's cap). Part read, it is not.
        cap = (max([n for _, _, n in ran if n] or [0]) or None) \
            if ran and read.get(room["room"], 0) >= units else None
        bands = ac_plan.plan(mins, units, hours, cap=cap)
        if not bands:
            continue
        kw = float(room.get("unit_kw") or a.get("unit_kw", 1.2) or 1.2)
        base = units * (hours[1] - hours[0])
        items.append({
            "room": room["room"], "campus": room.get("campus"),
            "units": units, "read": int(read.get(room["room"], 0)),
            "bands": bands, "ran": ran, "cap": cap,
            "days": sum(1 for m in mins
                        if sum(1 for v in m if v is not None) >= 720),
            "saving_rs": (base - ac_plan.unit_hours(bands)) * kw * duty * rate})
    items.sort(key=lambda i: (-i["saving_rs"], i["room"]))
    return items


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cached_mdi(day_iso):
    """mdi_watch over the ten working days before day_iso: per meter (140-H)
    or block (141), the half hour when the most read units run at once, and
    when the most switch on together. Finished days only: six hours."""
    import campus_view
    import empty_view as evw
    import mdi_watch

    today = pd.Timestamp(day_iso).date()
    month = load_history(days=21)
    if month.empty:
        return {}
    starts = past_workdays(today, month)
    if not starts:
        return {}
    read = campus_view.calibrated_counts()
    a = load_assumptions()
    rooms = {}
    for _, r in load_rooms_config().iterrows():
        if not read.get(r["room"]):
            continue
        g = mdi_watch.group_of(r.get("campus"), r.get("meter"), r.get("floor"),
                               r.get("building"), r["room"])
        if g:
            rooms[r["room"]] = (g, float(r.get("unit_kw") or
                                         a.get("unit_kw", 1.2) or 1.2))
    sub = month[month["room"].isin(list(rooms))]
    has_n = "ac_units_on" in sub.columns
    rows = [(r.room, r.timestamp.timestamp(),
             mdi_watch.units_of(getattr(r, "ac_units_on") if has_n else None,
                                r.ac_state), r.people)
            for r in sub.itertuples(index=False)]
    first, end = starts[0], starts[-1] + pd.Timedelta(days=1)
    spans = evw.watched(load_beats(first - pd.Timedelta(minutes=15),
                                   end + pd.Timedelta(minutes=15)), first, end)
    alive = [(s.timestamp(), e.timestamp()) for s, e in spans]
    return mdi_watch.watch(rows, rooms, [s.timestamp() for s in starts],
                           alive)


AC_TIMES_CSS = """<style>
.ec-acbtn{display:flex;align-items:center;gap:12px;flex-wrap:wrap;
padding:15px 18px;border-radius:14px;border:1.5px solid #3987e5;
background:linear-gradient(90deg,rgba(57,135,229,.14),rgba(42,157,99,.10));
color:var(--t1)!important;margin:18px 0 4px;text-decoration:none!important}
.ec-acbtn:hover{transform:translateY(-1px);box-shadow:0 6px 18px
rgba(57,135,229,.18)}
.ec-acbtn b{font-size:15px}
.ec-acbtn span{font-size:13px;color:var(--t2);margin-left:auto}
.ec-acbtn i{font-style:normal;font-size:20px}
@media (max-width:560px){.ec-acbtn span{margin-left:0;width:100%}}
</style>""".replace("\n", " ")       # one line: markdown broke it otherwise


def ac_timings_button(mode):
    """On the front page, under the campuses: the way in to the timings."""
    href = overview.link(dict(LINK_BASE, campus=None), only="actimes")
    return (overview.css(mode) + AC_TIMES_CSS +
            '<div class="ec"><a target="_self" class="ec-acbtn" href="%s">'
            '<i>&#10052;</i><b>Recommended AC timings</b><span>when to run how'
            ' many units, room by room, from what the cameras saw &rarr;'
            '</span></a></div>' % overview.esc(href))


def emergency_button(mode):
    """On the front page, first: the way to the emergency headcount (17 Dec
    night, Shamroze: "1 to krdo ye acha hy") -- one tap. Since the same
    night ("bahut zyada red ... halka red"): a red tint and a red dot, not
    a solid red pill."""
    href = overview.link(dict(LINK_BASE, campus=None), only="emergency")
    ink = "#f87171" if mode == "dark" else "#dc2626"
    return (overview.css(mode) +
            '<div class="ec" style="display:flex;justify-content:flex-end;'
            'margin:0 0 6px"><a target="_self" href="%s" style="display:'
            'inline-flex;align-items:center;gap:8px;padding:6px 13px;'
            'border-radius:999px;background:rgba(239,68,68,.10);border:1px '
            'solid rgba(239,68,68,.32);color:%s;font-weight:600;font-size:'
            '13px;letter-spacing:.01em;text-decoration:none"><i style="'
            'width:7px;height:7px;border-radius:50%%;background:%s;'
            'box-shadow:0 0 0 3px rgba(239,68,68,.18)"></i>Emergency '
            'headcount</a>%s</div>' % (overview.esc(href), ink, ink,
                                       ceo_button(mode))).replace(
                'margin:0 0 6px">', 'margin:0 0 6px;gap:8px;flex-wrap:wrap">'
                + ac_now_button(mode), 1)


def ac_now_button(mode):
    """Beside the emergency pill: every running AC, both campuses, one tap
    (20 Dec, Shamroze: "portal p b asan jaga bnao jahan dekhlun bar bar
    tmare pas na ae")."""
    href = overview.link(dict(LINK_BASE, campus=None), only="ac")
    ink = "#60a5fa" if mode == "dark" else "#1d4ed8"
    # 20 Dec evening: how many empty rooms a camera sees cooling, on the
    # pill itself (141 Room 20 and 21 ran all weekend, nobody in)
    n = 0
    try:
        empty = everything["status"] != "occupied"
        n = int(((everything["ac_state"] == "on") & empty).sum())
    except Exception:                                       # noqa: BLE001
        n = 0
    badge = ('<b style="margin-left:2px;padding:1px 7px;border-radius:999px;'
             'background:#d97706;color:#fff;font-size:11.5px;font-weight:700"'
             ' title="AC a camera sees running, nobody in">%d empty</b>' % n
             if n else "")
    return ('<a target="_self" href="%s" style="display:inline-flex;'
            'align-items:center;gap:7px;padding:6px 13px;border-radius:999px;'
            'background:rgba(37,99,235,.09);border:1px solid rgba(37,99,235,'
            '.30);color:%s;font-weight:600;font-size:13px;letter-spacing:.01em;'
            'text-decoration:none">&#10052;&#xFE0E; AC on now%s</a>'
            % (overview.esc(href), ink, badge))


@st.cache_data(ttl=60, show_spinner=False)
def cached_ac_view(minute):
    """The act-now rooms' blurred pictures (ac_view.py, 21 Dec): the
    laptop's own file, else the loop's progress_days row on the hosted
    page. None when there is nothing to show."""
    import json as _json
    import ac_view_data as ac_view
    try:
        with open(ac_view.LOCAL, encoding="utf-8") as fh:
            return _json.load(fh)
    except (OSError, ValueError):
        pass
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
        try:
            cur = conn.cursor()
            cur.execute("SELECT payload FROM progress_days WHERE code = %s"
                        " ORDER BY day DESC LIMIT 1", (ac_view.CODE,))
            one = cur.fetchone()
            cur.close()
        finally:
            conn.close()
    except psycopg2.Error:
        return None
    if not one:
        return None
    return one[0] if isinstance(one[0], dict) else _json.loads(one[0])


@st.cache_data(ttl=900, show_spinner=False)
def cached_lights(quarter):
    """Last night's lights left on (lights.py, 22 Dec): rooms, hours and
    rupees; None when there is no night yet."""
    import lights_view
    return _night_row(lights_view.LOCAL, lights_view.CODE)


@st.cache_data(ttl=1800, show_spinner=False)
def cached_come_back(half_hour):
    """Which rooms are done for the day when they empty (come_back.py), and
    when each usually empties (closing_time.py, under "closing")."""
    return _night_row(come_back.LOCAL, come_back.CODE)


def _night_row(path, code):
    """What a night job left: the laptop's own file, else its newest
    progress_days row on the hosted page. None when there is none."""
    import json as _json
    try:
        with open(path, encoding="utf-8") as fh:
            return _json.load(fh)
    except (OSError, ValueError):
        pass
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
        try:
            cur = conn.cursor()
            cur.execute("SELECT payload FROM progress_days WHERE code = %s"
                        " ORDER BY day DESC LIMIT 1", (code,))
            one = cur.fetchone()
            cur.close()
        finally:
            conn.close()
    except psycopg2.Error:
        return None
    if not one:
        return None
    return one[0] if isinstance(one[0], dict) else _json.loads(one[0])


@st.cache_data(ttl=300, show_spinner=False)
def cached_closed_view(five):
    """The blurred picture of each room that has emptied this evening
    (closed_view.py, 22 Dec)."""
    import closing_time
    return _night_row(closing_time.LOCAL, closing_time.CODE)


def emptying(df, now, where):
    """What closing_time draws from for one campus: its share of the night's
    table, each room's state now, the evening's minute."""
    import closing_time
    local = now.tz_convert(PKT)
    day, minute = closing_time.evening(local)
    got = closing_time.of(cached_come_back(int(time.time() // 1800)), where,
                          local.strftime("%Y-%m-%d"))
    live = {}
    for _, r in df.iterrows():
        since = r.get("empty_since")
        live[r["room"]] = (r.get("status"), closing_time.minute_of(
            pd.Timestamp(since).tz_convert(PKT), day)
            if day and since is not None and pd.notna(since) else None)
    return got, live, minute, day


def show_emptying(mode, df, now):
    """When rooms, floors and departments empty for the day (22 Dec, Shamroze:
    "mera HR kitne baje khali hota hai ... forecast ... camera se tasveer
    bhi"), beside how they are now."""
    import closing_time
    import floors_view
    got, live, minute, day = emptying(df, now, campus)
    if not got:
        return
    views = None if ENERGY_ONLY else closing_time.fresh(
        cached_closed_view(int(time.time() // 300)), day) if day else {}
    st.markdown(closing_time.card(
        mode, got, campus, live, minute, views, floors_view.on_floor),
        unsafe_allow_html=True)


def ac_views():
    """{room: (base64 JPEG, "HH:MM")} fresh enough to show; never in the
    energy edition (no camera stills there)."""
    if ENERGY_ONLY:
        return None
    try:
        import ac_view_data
        return ac_view_data.fresh(cached_ac_view(int(time.time() // 60)),
                                  time.time())
    except Exception:                                       # noqa: BLE001
        return None


def show_ac_now(mode):
    """Every AC a camera reads, both campuses, the empty rooms' running
    units first -- live_ac's panel per campus, on a page of its own."""
    import analysis_view as av
    import campus_view
    import live_ac
    back = overview.link(dict(LINK_BASE, campus=None))
    a = load_assumptions()
    win = av.peak_window(a)
    local = now.tz_convert(PKT)
    hour = local.hour + local.minute / 60.0
    at_peak = win[0] <= hour < win[1]
    rate = float(a.get("peak_rs_per_kwh" if at_peak else "tariff_rs_per_kwh",
                       67) or 67)
    read = campus_view.calibrated_counts()
    unwatched = load_unwatched()
    st.markdown(
        overview.css(mode) + '<div class="ec"><div class="ec-h"><span '
        'class="t">AC on now</span><span class="c">both campuses &middot; '
        'what the cameras see running, the empty rooms first &middot; %s'
        '</span><a target="_self" class="ec-back" href="%s">&larr; both '
        'campuses</a></div></div>' % (local.strftime("%H:%M"),
                                      overview.esc(back)),
        unsafe_allow_html=True)
    for c in campuses:
        dfc = everything[everything["campus"] == c]
        items = live_ac.rows(dfc, read)
        total = int(dfc.loc[dfc["has_unit"], "ac_count"].sum()) + \
            int((unwatched.get(c) or (0, 0.0))[0])
        st.markdown('<div class="ec"><div class="ec-h" style="margin-top:26px">'
                    '<span class="t">%s</span></div></div>' % overview.esc(c),
                    unsafe_allow_html=True)
        st.markdown(live_ac.page(mode, items, rate, at_peak, total,
                                 dict(LINK_BASE, campus=c),
                                 float(a.get("unit_kw", 1.2) or 1.2),
                                 views=ac_views()),
                    unsafe_allow_html=True)
    if st.button("Refresh", type="primary"):
        load_state.clear()
        st.rerun()


def emergency_rows():
    """The page's rooms as emergency.headcount wants them."""
    cols = [c for c in ("room", "campus", "zone", "floor", "building",
                        "people", "status", "private_now")
            if c in everything.columns]
    return everything[cols].to_dict("records")


def show_emergency(mode):
    """Every floor's people now, both campuses, for a fire or a drill."""
    import emergency
    back = overview.link(dict(LINK_BASE, campus=None))
    _pk = now.tz_convert(PKT)
    try:
        presence = cached_presence(_pk.strftime("%Y-%m-%d %H:")
                                   + "%02d" % (_pk.minute // 5 * 5),
                                   _pk.strftime("%Y-%m-%d"))
    except Exception:                                       # noqa: BLE001
        presence = {}
    at = None if last_beat is None or pd.isna(last_beat) else last_beat
    st.markdown(overview.css(mode) + emergency.page(
        mode, emergency.headcount(emergency_rows()), at, now, healthy, back,
        presence), unsafe_allow_html=True)
    if st.button("Refresh the count", type="primary"):
        load_state.clear()
        st.rerun()


# The facility manager's issues: here, above the front door, for its CEO's
# screen (22 Dec); the campus tabs further down use them too.
def room_recorders(path="rooms.yaml"):
    """{room: (the recorders of all its cameras)} from rooms.yaml
    (facility_manager.recorders_by_room) -- a room with a camera on a
    second recorder still answers when one is down."""
    import facility_manager as fm
    return fm.recorders_by_room(yaml.safe_load(open(path, encoding="utf-8")))


def fm_issues(df, now, where=None, days=None, quick=False):
    """The AI Facility Manager's issues for this campus, and what the page
    says round them (facility_manager.gather over what the other pages
    already work out). Each source is tried on its own: one that fails
    leaves its issues out, never the page.

    where: the campus of df, on a page that has none of its own (the front
    door); days: its week_ledgers, where the caller holds them; quick (the
    CEO's screen, 22 Dec): without the parts that bring neither rupees nor
    anything urgent -- space, meeting rooms, the assets' score, the
    attendance's age, yesterday's waste -- and take most of the time."""
    import analysis_view as av
    import campus_view
    import energy_rooms as er
    import energy_view as ev
    import facility_manager as fm
    import floors_view
    import live_ac
    local = now.tz_convert(PKT)
    win = av.peak_window(assumptions)
    hour = local.hour + local.minute / 60.0
    rate = float(assumptions.get("peak_rs_per_kwh" if win[0] <= hour < win[1]
                                 else "tariff_rs_per_kwh", 67) or 67)
    duty = float(assumptions.get("ac_duty", 1) or 1)
    read = campus_view.calibrated_counts()
    items = live_ac.rows(df, read)
    kw_on = {r["room"]: r["kw"] * duty for r in items if r["state"] == "on"}

    def shut(v):                       # numpy's bool too; NaN is not private
        return v is not None and v == v and bool(v)
    rooms = []
    for _, r in df.iterrows():
        rooms.append({
            "room": r["room"], "status": r.get("status"),
            "level": r.get("level"), "private": shut(r.get("private_now")),
            # run_started: when the room's present state began, whatever it
            "since": r.get("occupied_since"),
            "floor": floors_view.floor_of(r), "has_unit": bool(
                r.get("has_unit")), "alerts": r.get("alerts", True),
            "ac_state": r.get("ac_state") if r.get("ac_state") in ("on", "off")
            else None, "empty_since": r.get("empty_since"),
            "occupied_since": r.get("occupied_since"),
            "people": r.get("people")})
    try:
        recorder_of = room_recorders()
    except (OSError, yaml.YAMLError):
        recorder_of = dict(zip(df["room"], df["recorder"])) \
            if "recorder" in df.columns else {}
    where = where or campus
    if days is None:
        days = []
        try:
            days = week_ledgers(local, where)
        except psycopg2.Error:
            pass
    whole = [d for d, _, so_far in days if not so_far]
    alerts = fm.alert_minutes("alerts_log.csv", whole[0].isoformat()) \
        if whole else {}
    daily = names = latest = None
    try:
        meters, readings, _ = load_meters()
        codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
        mine = [c for c in meters["code"] if c in codes] if len(meters) else []
        if mine:
            import meters_view
            daily = meters_view.daily_units(
                readings[readings["meter"].isin(mine)])
            names = dict(zip(meters["code"], meters["label"])) \
                if "label" in meters.columns else {}
            latest = {}
            for c in mine:
                got = ev.last_reading(readings, c)
                latest[c] = got[1] if got else None
    except psycopg2.Error:
        pass
    recs = None
    try:
        intel = None if quick else twin_intel(df, now, where)
        recs = (intel or {}).get("recs")
    except Exception:                                       # noqa: BLE001
        recs = None
    meeting_rows = None
    try:
        import meeting_rooms as mr
        got = None if quick else cached_meeting_rooms(
            local.date().isoformat(), where)
        meeting_rows = (got or {}).get("rows")
    except Exception:                                       # noqa: BLE001
        mr = None
    night = None
    try:
        import json as _json
        with open(os.path.join("people", "night_jobs_last.json"),
                  encoding="utf-8") as fh:
            night = _json.load(fh)
    except (OSError, ValueError):
        pass
    attendance_h = None
    if not ENERGY_ONLY and not quick:
        try:
            got = cached_presence(local.strftime("%Y-%m-%d %H:")
                                  + "%02d" % (local.minute // 5 * 5),
                                  local.strftime("%Y-%m-%d")).get(where)
            if got and got.get("as_of") is not None:
                t = pd.Timestamp(got["as_of"])
                t = t.tz_localize(PKT) if t.tzinfo is None else t
                attendance_h = max(0.0, (now - t).total_seconds() / 3600.0)
        except Exception:                                   # noqa: BLE001
            pass
    # the ACs to inspect (the Assets tab's attention score)
    try:
        assets_ = None if quick else asset_profiles(df, now, days)
    except Exception:                                       # noqa: BLE001
        assets_ = None
    # the nightly AC cameras' check (laptop only: the kept frames are here),
    # this campus's rooms
    trust = None
    try:
        trust = fm.load_trust()
        if trust:
            mine = {r["room"] for r in rooms}
            trust = dict(trust, blocks=[b for b in trust.get("blocks") or []
                                        if b.get("room") in mine])
    except Exception:                                       # noqa: BLE001
        trust = None
    issues = fm.gather(
        rooms, beat_age, now, recorder_of=recorder_of, kw_on=kw_on,
        rate=rate, days=days, alerts=alerts, daily=daily, meter_names=names,
        meter_latest=latest, local_hour=local.hour, recs=recs,
        meeting_rows=meeting_rows,
        verdict=mr.verdict if meeting_rows else None,
        seats_of=mr.seats_of if meeting_rows else None,
        label=mr.label if meeting_rows else None, night=night,
        attendance_h=attendance_h, people=not ENERGY_ONLY, assets=assets_,
        ac_trust=trust)
    # since yesterday: the AC seen cooling empty rooms, today so far against
    # yesterday up to the same clock (the Today page's own figures)
    waste = {}
    try:
        if quick:
            raise LookupError("not asked for")
        midnight = local.normalize()
        to = _to_5min(local)

        def _iso(t):
            return pd.Timestamp(t).tz_convert("UTC").isoformat()
        waste["waste_today"] = er.totals(cached_ledger(
            _iso(midnight), _iso(to), where)).get("seen_waste_rs")
        waste["waste_yday"] = er.totals(cached_ledger(
            _iso(midnight - pd.Timedelta(days=1)),
            _iso(to - pd.Timedelta(days=1)), where)).get("seen_waste_rs")
    except Exception:                                       # noqa: BLE001
        pass
    judged = [r for r in rooms if not r["private"]]
    answering = sum(1 for r in judged if r["status"] in ("occupied", "empty"))
    unseen_units, _ = load_unwatched().get(where, (0, 0.0))
    read_n = sum(n for room_name, n in read.items()
                 if room_name in set(df["room"]))
    all_n = int(df.loc[df["has_unit"], "ac_count"].sum()) + unseen_units
    fresh = {"last_pass_min": beat_age,
             "answering": (answering, len(judged)) if healthy else None,
             "ac_read": (read_n, all_n) if all_n else None}
    return (issues, fm.health(rooms, days, beat_age, fresh["ac_read"]),
            waste, fresh)


def ceo_button(mode):
    """On the front page, after the two pills (on a phone they keep the first
    line): both campuses on one screen (22 Dec, the strategy's item 5)."""
    ink = "#e5e9f0" if mode == "dark" else "#1f2937"
    return ('<a target="_self" href="%s" style="display:inline-flex;'
            'align-items:center;gap:7px;padding:6px 13px;border-radius:999px;'
            'background:rgba(120,130,150,.10);border:1px solid rgba(120,130,'
            '150,.34);color:%s;font-weight:600;font-size:13px;letter-spacing:'
            '.01em;text-decoration:none">CEO view</a>' % (overview.esc(
                overview.link(dict(LINK_BASE, campus=None), only="ceo")), ink))


@st.cache_data(ttl=120, show_spinner=False)
def cached_open_episodes(names, bucket):
    """{room: when its AC, on now, was seen to start with nobody in}
    (proof.episodes, four days back)."""
    import empty_view as evw
    import proof
    now = pd.Timestamp.now(tz="UTC")
    start = pd.Timestamp(_to_5min(now.tz_convert(PKT))).tz_convert("UTC") \
        - pd.Timedelta(days=4)
    alive = evw.watched(load_beats(start - pd.Timedelta(minutes=10), now),
                        start, now)
    return {e["room"]: e["start"] for e in proof.episodes(
        load_events_between(start, now), list(names), now, alive)
        if e.get("open")}


def ceo_figures():
    """ceo_view.figures over what the other pages work out, both campuses.
    The two weeks of ledgers are the ones the Savings tab keeps."""
    import analysis_view as av
    import campus_bills as cb
    import campus_view
    import ceo_view
    import issue_register as ir
    import live_ac
    import night_rates
    import progress_data
    import trust_view
    local, a = now.tz_convert(PKT), load_assumptions()
    win = av.peak_window(a)
    hour = local.hour + local.minute / 60.0
    rate = float(a.get("peak_rs_per_kwh" if win[0] <= hour < win[1]
                       else "tariff_rs_per_kwh", 67) or 67)
    duty = float(a.get("ac_duty", 1) or 1)
    read = campus_view.calibrated_counts()
    days = week_ledgers(local, None, days=14)
    # what management dismissed is kept on the office laptop only
    reg = ir.load() if os.path.exists(progress_data.CONFIG) else None
    camps, units = [], [0, 0]
    for name in campuses:
        df = everything[everything["campus"] == name].copy()
        issues, _, _, fresh = fm_issues(df, now, name, [
            (d, [r for r in led if r.get("campus") == name], so)
            for d, led, so in days[-7:]], quick=True)
        for i in issues if reg else ():
            i["state"] = ir.view(reg, i["key"], local.strftime("%Y-%m-%d"))
        for k, n in enumerate(fresh["ac_read"] or (0, 0)):
            units[k] += n
        kw = {r["room"]: r["kw"] for r in live_ac.rows(df, read)
              if r["state"] == "on"}
        on = tuple(sorted(i["where"]["room"] for i in issues
                          if i["kind"] == ceo_view.NOW))
        since = cached_open_episodes(on, _to_5min(local)) if on else {}
        camps.append({"name": name, "issues": issues, "live": {r: {
            "since": since.get(r),
            "rs_hour": kw[r] * duty * rate if kw.get(r) else None,
            "left": night_rates.cost(kw[r], local, night_rates.until_morning(
                local), a) if kw.get(r) else None} for r in on}})
    return ceo_view.figures(
        camps, days, now, beat_age, cb.forecast(cb.load()),
        trust_view.load(), tuple(units))


def show_ceo(mode):
    """Both campuses on one screen: what is wasted, where, who fixes it
    (ceo_view.py)."""
    import ceo_view
    with st.spinner("Adding up two weeks of rooms..."):
        f = ceo_figures()
    st.markdown(ceo_view.page(mode, f, overview.link(
        dict(LINK_BASE, campus=None))), unsafe_allow_html=True)


def show_ac_timings(mode, today):
    """Every room's recommended AC timings, both campuses (Shamroze, 13 Nov:
    on the front page, one click -- the rooms whose AC a camera reads, with
    what was observed, or every room with a unit)."""
    import ac_plan
    back = overview.link(dict(LINK_BASE, campus=None))
    st.markdown(
        overview.css(mode) + '<div class="ec"><div class="ec-h"><span '
        'class="t">Recommended AC timings</span><span class="c">both '
        'campuses</span><a target="_self" class="ec-back" href="%s">&larr; '
        'both campuses</a></div></div>' % overview.esc(back),
        unsafe_allow_html=True)
    try:
        every = cached_ac_timings(today.isoformat())
    except psycopg2.Error as e:
        st.error("Could not read the rooms (%s)." % type(e).__name__)
        return
    names = ["Rooms whose AC a camera reads", "Every room with an AC"]
    if hasattr(st, "segmented_control"):
        pick = st.segmented_control("Show", names, default=names[0],
                                    key="actimes_scope") or names[0]
    else:
        pick = st.radio("Show", names, horizontal=True, key="actimes_scope")
    items = [i for i in every if i["read"]] if pick == names[0] else every
    if not items:
        st.info("No room has enough days watched yet.")
        return
    hours = work_hours()
    rate = float(load_assumptions().get("tariff_rs_per_kwh", 67) or 67)
    colours = ac_timing_colours(mode)
    days = max(i["days"] for i in items)
    total = sum(max(0.0, i["saving_rs"]) for i in items)
    best = max(items, key=lambda i: i["saving_rs"])

    # Three numbers first, then one line of how, then the cards: whoever
    # opens it reads the whole of it from the first screen (13 Nov).
    def tile(label, value, note):
        return ('<div style="flex:1 1 180px;background:%s;border:1px solid %s;'
                'border-radius:14px;padding:12px 16px"><div style="font-size:'
                '1.5rem;font-weight:740;color:%s;line-height:1.15">%s</div>'
                '<div style="font-size:.72rem;color:%s;margin-top:3px">%s</div>'
                '<div style="font-size:.66rem;color:%s">%s</div></div>'
                % (SURFACE, LINE, TEXT, value, MUTED, label, FAINT, note))
    st.markdown(
        '<div style="display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 6px">'
        '%s%s%s</div><div style="font-size:.76rem;color:%s;line-height:1.5;'
        'margin:6px 0 4px">When people are usually in each room, from up to'
        ' the last %d working day%s, and how many of its units that needs.'
        ' The office runs %s to %s; after that one unit only where people'
        ' are usually still there. Open a card for its whole day%s. Rs %.0f'
        ' a unit.</div>'
        % (tile("a day less, if followed", "Rs %s" % format(
                    int(round(total)), ","),
                "against every unit from %s to %s" % (
                    ac_plan._clock(hours[0] * 60),
                    ac_plan._clock(hours[1] * 60))),
           tile("rooms", str(len(items)),
                "whose AC a camera reads" if pick == names[0]
                else "with an AC"),
           tile("saves the most", overview.esc(best["room"]),
                "about Rs %s a day" % format(int(round(best["saving_rs"])),
                                             ",")),
           MUTED, days, "" if days == 1 else "s",
           ac_plan._clock(hours[0] * 60), ac_plan._clock(hours[1] * 60),
           " and, in amber, what its units really did"
           if pick == names[0] else "", rate),
        unsafe_allow_html=True)
    for camp in sorted({i["campus"] for i in items}):
        mine = [i for i in items if i["campus"] == camp]
        st.markdown(
            '<div style="font-size:1rem;font-weight:740;color:%s;margin:'
            '20px 0 0">%s <span style="font-weight:400;color:%s;font-size:'
            '.78rem">&middot; %d room%s &middot; about Rs %s a day</span></div>'
            % (TEXT, camp, MUTED, len(mine), "" if len(mine) == 1 else "s",
               format(int(round(sum(max(0.0, i["saving_rs"])
                                    for i in mine))), ",")),
            unsafe_allow_html=True)
        st.markdown(ac_plan.page(mine, colours, days, hours, rate,
                                 heading=False), unsafe_allow_html=True)


def ac_timing_colours(mode):
    t = THEMES[mode]
    return {"text": TEXT, "muted": MUTED, "faint": FAINT, "line": LINE,
            "off": t["slot_empty"], "on": t["ink"]["Cool"]["bar"],
            "ran": t["ink"]["Amber"]["bar"], "surface": SURFACE}


@st.cache_data(ttl=1800, show_spinner=False)
def cached_seating(day_iso, now_iso=None, sheet_stamp=None):
    """Desks against people, every space on the seating sheet.

    Shamroze, 13 Nov: the admin team's seating sheet (desks per room, given
    to somebody or not) against what the cameras counted, Envoy-style. Each
    space's rooms minute by minute over the last ten working days, added
    up where several cameras share the desks; each campus the same, every
    watched space added up, for its busiest moment and the hour-by-hour
    picture. Cached for half an hour: it walks every room through ten days.

    sheet_stamp is seating.yaml's modification time, there only to key the
    cache: a corrected or refreshed sheet shows at once, not half an hour
    later (13 Nov, the data centre's desks).

    Today counts too, up to now_iso, once half its office hours so far were
    watched: 141's second floor was first watched on 12 Nov, and a page of
    "not watched yet" until a whole day had passed was no use to anybody.
    """
    import day_story as ds
    import seating
    data = seating.load()
    got = {"as_of": data["as_of"], "source": data["source"], "days": 0,
           "campuses": {}}
    if not data["spaces"]:
        return got
    today = pd.Timestamp(day_iso).date()
    month = load_history(days=21)
    starts = past_workdays(today, month) if not month.empty else []
    hours = work_hours()
    # Today, so far: its office hours end at now where now is earlier.
    ends = [hours] * len(starts)
    if now_iso and not month.empty:
        here = pd.Timestamp(now_iso).tz_convert(PKT)
        start = pd.Timestamp(today).tz_localize(PKT)
        op_days = [d.strip().lower()[:3] for d in
                   (load_hours() or {}).get("operations", {}).get(
                       "days", ["mon", "tue", "wed", "thu", "fri"])]
        so_far = (here - start).total_seconds() / 3600.0
        if DAY_NAMES[today.weekday()] in op_days and so_far > hours[0] + 1:
            starts.append(start)
            ends.append((hours[0], min(hours[1], so_far)))
    seen = load_beats(starts[0] - pd.Timedelta(minutes=15),
                      starts[-1] + pd.Timedelta(days=1, minutes=15)) \
        if starts else []
    by_room = ({n: r.sort_values("timestamp") for n, r in month.groupby("room")}
               if not month.empty else {})
    none = month.iloc[0:0]
    cache = {}

    def room_days(name):
        if name not in cache:
            mine = by_room.get(name, none)
            cache[name] = [ds.by_minute(ds.spells(
                mine, s0, s0 + pd.Timedelta(days=1), seen), s0)
                for s0 in starts]
        return cache[name]

    got["days"] = len(starts)
    for camp in sorted({s["campus"] for s in data["spaces"]}):
        items, totals = [], []
        for sp in data["spaces"]:
            if sp["campus"] != camp:
                continue
            it = dict(sp, summary=None)
            if sp["rooms"] and starts:
                per_day = [seating.combined([room_days(r)[k]
                                             for r in sp["rooms"]])
                           for k in range(len(starts))]
                it["summary"] = seating.summary(
                    [seating.day_figures(m, e) for m, e in zip(per_day, ends)])
                totals.append(per_day)
            items.append(it)
        heat_rows, fig = [], None
        if totals:
            watched = sum(i["seats"] for i in items if i["rooms"])
            whole = [seating.combined([t[k] for t in totals])
                     for k in range(len(starts))]
            fig = seating.summary([seating.day_figures(m, e)
                                   for m, e in zip(whole, ends)])
            for s0, m, e in zip(starts, whole, ends):
                values = seating.hourly(m, e)
                if any(v is not None for v in values):
                    heat_rows.append(("Today" if s0.date() == today
                                      else s0.strftime("%a %d"), watched,
                                      values))
        got["campuses"][camp] = (items, heat_rows, fig)
    return got


def seating_colours(mode):
    t = THEMES[mode]
    ink = t["ink"]
    dark = mode == "dark"
    return {"text": TEXT, "muted": MUTED, "faint": FAINT, "line": LINE,
            "surface": SURFACE, "track": t["sunken"],
            "track_dark": t["slot_unknown"], "given": t["slot_unknown"],
            "peak": "#1c5cab" if dark else "#9ec5f4",
            "mean": "#6da7ec" if dark else "#2a78d6",
            "unwatched": t["slot_none"],
            # Numbers on the heatmap: light on the dark steps, dark on the
            # light ones, whichever way round the ramp runs.
            "cell_ink": (["#f0efec"] * 4 + ["#0b0b0b"] * 2) if dark
            else (["#0b0b0b"] * 3 + ["#ffffff"] * 3),
            "tones": {k: (ink[v]["bg"], ink[v]["fg"]) for k, v in (
                ("empty", "Red"), ("low", "Amber"), ("half", "Fault"),
                ("good", "Green"), ("over", "Cool"), ("unwatched", "Fault"))}}


def live_people():
    """People in each room this minute, where the loop is reporting."""
    out = {}
    if not healthy:
        return out
    for _, r in everything.iterrows():
        if r["status"] == "occupied":
            p = r.get("people")
            out[r["room"]] = int(p) if p == p and p is not None else 1
        elif r["status"] == "empty":
            out[r["room"]] = 0
    return out


def seating_items(items, rooms_cfg, live):
    """The cached items, with today's verdict, AC and people now."""
    import seating
    cfg = rooms_cfg.set_index("room")
    out = []
    for it in items:
        it = dict(it, verdict=seating.verdict(it["summary"], it["seats"]))
        mine = [r for r in it["rooms"] if r in cfg.index]
        units = sum(int(cfg.at[r, "ac_count"] or 0) for r in mine
                    if cfg.at[r, "has_unit"])
        tons = [cfg.at[r, "tons_total"] for r in mine if cfg.at[r, "has_unit"]]
        if units:
            known = all(t == t and t is not None for t in tons)
            it["ac"] = "%d AC%s cooling these desks" % (
                units, (" · %s ton" % ("%g" % sum(tons))) if known else "")
        now = [live.get(r) for r in it["rooms"]]
        it["now"] = sum(now) if now and all(n is not None for n in now) \
            else None
        out.append(it)
    return out


def seating_button(mode):
    """On the front page: the way in to desks and how full they are."""
    import seating
    data = seating.load()
    if not data["spaces"]:
        return ""
    seats = sum(s["seats"] for s in data["spaces"])
    given = sum(s["allocated"] for s in data["spaces"])
    live = live_people()
    watched = [s for s in data["spaces"] if s["rooms"]]
    now = [live.get(r) for s in watched for r in s["rooms"]]
    known = [n for n in now if n is not None]
    note = ("%d desks, %d%% given to somebody" % (
        seats, round(100.0 * given / seats))) if seats else ""
    if known:
        note = "%d people at their desks now &middot; %s" % (sum(known), note)
    href = overview.link(dict(LINK_BASE, campus=None), only="seats")
    return ('<div class="ec"><a target="_self" class="ec-acbtn" href="%s" '
            'style="margin-top:10px;border-color:%s;background:linear-'
            'gradient(90deg,rgba(57,135,229,.10),rgba(154,153,143,.08))">'
            '<i>&#129681;</i><b>Desks &amp; space</b><span>%s &rarr;</span>'
            '</a></div>' % (overview.esc(href), LINE, note))


def savings_button(mode, campuses):
    """On the front page, beside AC timings and Desks: the way in to the
    savings scoreboard, carrying last week's "could have been saved"
    (18 Nov). The finished days are kept on disk, so this costs the front
    page nothing once they are worked out."""
    import analysis_view as av
    import savings
    note = "this week against the last, and every room's peak hours"
    try:
        days = week_ledgers(now.tz_convert(PKT), None, days=8)
        week = savings.weeks(days)[0]
        window = av.peak_window(load_assumptions())
        if week:
            total = sum(savings.save_rs(er_totals(d[1])) for d in week)
            peak = savings.per_day(week, "peak_rs",
                                   lambda d: savings.peak_whole(d, window))
            note = ("Rs %s could have been saved, %s%s" % (
                format(int(round(total)), ","), savings.week_text(week),
                (" &middot; peak hours Rs %s a day" % format(
                    int(round(peak)), ",")) if peak else ""))
    except Exception:                                       # noqa: BLE001
        pass                     # the door still opens; it just says less
    href = overview.link(dict(LINK_BASE, campus=campuses[0]),
                         view="Savings & peak", scope="both")
    return ('<div class="ec"><a target="_self" class="ec-acbtn" href="%s" '
            'style="margin-top:10px;border-color:#2a9d63;background:linear-'
            'gradient(90deg,rgba(42,157,99,.12),rgba(229,72,77,.07))">'
            '<i>&#128176;</i><b>Savings &amp; peak</b><span>%s &rarr;</span>'
            '</a></div>' % (overview.esc(href), note))


def er_totals(rows):
    import energy_rooms as er
    return er.totals(rows)


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=6)
def cached_office_days(day_iso, names):
    """{day: office_use.day_slots} over the last four weeks' working days,
    for the rooms in `names` (a campus's, indoors). Six hours, keyed by the
    day: finished days do not move. Each room's own use is in it since 22
    Dec (the cleaning list)."""
    import day_story as ds
    import office_use
    month = load_history(days=28)
    if month.empty:
        return {}
    starts = past_workdays(pd.Timestamp(day_iso).date(), month, 20)
    if not starts:
        return {}
    seen = load_beats(starts[0] - pd.Timedelta(minutes=15),
                      starts[-1] + pd.Timedelta(days=1, hours=8))
    mine = month[month["room"].isin(names)]
    by_room = {n: r for n, r in mine.groupby("room")}
    none = month.iloc[0:0]
    # each room's four weeks at once, a minute at a time, and the days cut out
    # of it (22 Dec: a room and a day at a time, twice, took 24 to 40 s)
    end = starts[-1] + pd.Timedelta(days=1, hours=7)
    long = int((end - starts[0]).total_seconds() // 60)
    whole = {n: ds.by_minute(ds.spells(by_room.get(n, none), starts[0], end,
                                       seen), starts[0], long) for n in names}
    out = {}
    for s0 in starts:
        i = int((s0 - starts[0]).total_seconds() // 60)
        got = office_use.day_slots({n: m[i:i + 1440]
                                    for n, m in whole.items()})
        # the night after it too, till 07:00 (the night round)
        got["night"] = {n: office_use.night_stays(m[i:i + office_use.NIGHT[1]])
                        for n, m in whole.items()}
        out[s0.strftime("%Y-%m-%d")] = got
    return out


def show_office_use(mode, df, now):
    """How full the campus is, as large companies read theirs (21 Dec,
    Shamroze: "jo internationally bari companies mein hota hai ... hum miss
    kar rahe hain"): office_use.py, from the room counts alone."""
    import office_use
    import seating
    here = LINK_BASE.get("campus") or "140-H"
    today = now.tz_convert(PKT).strftime("%Y-%m-%d")
    inside = df[~df["zone"].isin(overview.OUTSIDE_ZONES)
                & (df["zone"] != "Unused")]
    with st.spinner("Adding up four weeks..."):
        days = cached_office_days(today, tuple(sorted(inside["room"])))
        desks = sum(int(s["seats"] or 0) for s in seating.load()["spaces"]
                    if s["campus"] == here and s["rooms"])
        f = office_use.figures(days, desks, today,
                               set(inside[inside["has_unit"]]["room"]))
        clean = office_use.cleaning(days, today, set(
            inside[inside["zone"] == "Server rooms"]["room"]))
        stack = office_stacking(days, today, inside, here)
        night = office_night(days, today, inside)
        pop = office_use.popular(days, today)
    here_now = now.tz_convert(PKT)
    live = {r["room"]: int(r["people"]) for _, r in inside.iterrows()
            if r["status"] in ("occupied", "empty")
            and pd.notna(r["people"])}
    st.markdown(office_use.page(
        mode, f, here, clean, stack, night, pop, live,
        here_now.hour * 2 + here_now.minute // 30), unsafe_allow_html=True)
    if night:
        with st.expander("The night round as a message for the guard"):
            st.code(office_use.night_text(night, here), language=None,
                    wrap_lines=True)
    import lights_view
    left_on = lights_view.card(mode, cached_lights(int(time.time() // 900)),
                               here, today)
    if left_on:
        st.markdown(left_on, unsafe_allow_html=True)


def office_night(days, today, inside):
    """The night round (22 Dec): office_use.night_round over the campus's
    rooms with an AC, server rooms aside. None where it cannot be told."""
    import re

    import floors_view
    import office_use
    try:
        ac = inside[inside["has_unit"] & (inside["zone"] != "Server rooms")]
        if "alerts" in ac:
            ac = ac[ac["alerts"].fillna(True).astype(bool)]
        rooms = {}
        for _, r in ac.iterrows():
            floor = floors_view.floor_of(r)
            rooms[r["room"]] = {
                "kw": float(r.get("unit_kw") or 0)
                * int(r.get("ac_count") or 0), "floor": floor,
                "rank": floors_view.floor_rank(floor),
                "short": re.sub(r"^141(-[CD])? ", "",
                                floors_view.on_floor(r["room"]))}
        site = ledger_data.assumptions()
        return office_use.night_round(
            days, today, rooms,
            rate=float(site.get("tariff_rs_per_kwh", 67) or 67),
            duty=float(site.get("ac_duty", 1) or 1))
    except Exception:                                       # noqa: BLE001
        return None


def office_stacking(days, today, inside, campus):
    """Quiet days (22 Dec): office_use.stacking over the campus's offices
    with an AC the page alerts on, each room's own desks from the seating
    sheet where one space is one room. None where it cannot be told.
    Meeting rooms, stores and the like are neither moved nor moved into:
    people work at desks there, and a meeting room is for meetings."""
    import floors_view
    import meeting_rooms
    import office_use
    import seating
    try:
        ac = inside[inside["has_unit"]
                    & inside["zone"].astype(str).str.contains("ffice|Basement")
                    & ~inside["room"].astype(str).str.contains(
                        r"Meeting|\bMR ?\d|MR\d|Store|Assembly|Board")]
        ac = ac[[not meeting_rooms.is_meeting(n) for n in ac["room"]]]
        if "alerts" in ac:
            ac = ac[ac["alerts"].fillna(True).astype(bool)]
        rooms = {r["room"]: {"floor": floors_view.floor_of(r),
                             "kw": float(r.get("unit_kw") or 0)
                             * int(r.get("ac_count") or 0)}
                 for _, r in ac.iterrows()}
        seats = {s["rooms"][0]: int(s["seats"])
                 for s in seating.load()["spaces"]
                 if s["campus"] == campus and s.get("rooms")
                 and len(s["rooms"]) == 1 and s.get("seats")}
        site = ledger_data.assumptions()
        return office_use.stacking(
            days, today, rooms, seats,
            rate=float(site.get("tariff_rs_per_kwh", 67) or 67),
            duty=float(site.get("ac_duty", 1) or 1))
    except Exception:
        return None


def show_seating(mode, today, campus=None):
    """Desks against people (Shamroze, 13 Nov: the seating sheet, Envoy's
    workplace utilization from the cameras). Both campuses from the front
    page; one from its own tab."""
    import seating
    if campus is None:
        back = overview.link(dict(LINK_BASE, campus=None))
        st.markdown(
            overview.css(mode) + '<div class="ec"><div class="ec-h"><span '
            'class="t">Desks &amp; space</span><span class="c">both campuses'
            '</span><a target="_self" class="ec-back" href="%s">&larr; both '
            'campuses</a></div></div>' % overview.esc(back),
            unsafe_allow_html=True)
    try:
        try:
            stamp = os.path.getmtime(seating.PATH)
        except OSError:
            stamp = None
        got = cached_seating(today.isoformat(),
                             _to_5min(now).floor("30min").isoformat(), stamp)
    except psycopg2.Error as e:
        st.error("Could not read the rooms (%s)." % type(e).__name__)
        return
    if not got["campuses"]:
        st.info("No seating sheet yet: seating.yaml has no desks.")
        return
    rooms_cfg = load_rooms_config()
    live = live_people()
    blocks = []
    for camp, (items, heat_rows, fig) in sorted(got["campuses"].items()):
        if campus and camp != campus:
            continue
        blocks.append((camp, seating_items(items, rooms_cfg, live),
                       heat_rows, fig))
    if not blocks:
        st.info("The seating sheet has no desks on this campus yet.")
        return
    st.markdown(seating.page(
        blocks, seating_colours(mode),
        seating.RAMP_DARK if mode == "dark" else seating.RAMP_LIGHT,
        work_hours(), got["as_of"], got["source"], got["days"]),
        unsafe_allow_html=True)


@st.cache_data(ttl=1800, show_spinner=False)
def cached_meeting_rooms(day_iso, campus):
    """A campus's meeting rooms over the last ten working days, minute by
    minute in office hours (meeting_rooms.py): how much each was really in
    use, by how many, and how many at once. 3 Dec, Envoy's room analytics
    from the cameras instead of bookings. Cached half an hour."""
    import day_story as ds
    import meeting_rooms as mr
    cfg = load_rooms_config()
    names = [r["room"] for _, r in cfg.iterrows()
             if r.get("campus") == campus and mr.is_meeting(
                 r["room"], r.get("dept"), r.get("private_hours"))]
    if not names:
        return None
    month = load_history(days=21)
    if month.empty:
        return None
    starts = past_workdays(pd.Timestamp(day_iso).date(), month)
    if not starts:
        return None
    hours = work_hours()
    seen = load_beats(starts[0] - pd.Timedelta(minutes=15),
                      starts[-1] + pd.Timedelta(days=1, minutes=15))
    mine = month[month["room"].isin(names)]
    by_room = {n: r.sort_values("timestamp") for n, r in mine.groupby("room")}
    none = month.iloc[0:0]
    per = {n: [(ds.by_minute(ds.spells(by_room.get(n, none), s0,
                                       s0 + pd.Timedelta(days=1), seen), s0),
                hours) for s0 in starts] for n in names}
    return {"rows": [(n, overview.short(n), mr.figures(per[n])) for n in names],
            "together": mr.together(per), "days": len(starts),
            # 3 Dec evening, Envoy's Rooms: when they are busy, and the
            # campus's meetings in one line
            "heat": mr.heat(per, [s0.weekday() for s0 in starts]),
            "summary": mr.summary(per)}


def show_meeting_rooms(mode, today, campus):
    """The Desks tab's second part: the campus's meeting rooms."""
    import meeting_rooms as mr
    if not campus:
        return
    try:
        got = cached_meeting_rooms(today.isoformat(), campus)
    except psycopg2.Error:
        return
    if not got:
        return
    live = live_people()
    free = ([overview.short(n) for n, _, _ in got["rows"] if live.get(n) == 0]
            if healthy else None)
    # each room now, from the loop's latest pass -- only while it reports
    board = None
    if healthy:
        now_rows = {}
        for _, r in everything.iterrows():
            since = (r.get("occupied_since") if r.get("status") == "occupied"
                     else r.get("empty_since"))
            now_rows[r["room"]] = {
                "status": r.get("status"), "people": r.get("people"),
                "since": None if since is None or pd.isna(since) else since}
        board = mr.now_board(now_rows, [n for n, _, _ in got["rows"]])
    st.markdown(mr.page(got["rows"], got["together"], free,
                        ac_timing_colours(mode), got["days"],
                        mr.UNSEEN.get(campus), board=board,
                        heat_=got.get("heat"), summ=got.get("summary")),
                unsafe_allow_html=True)


def _to_5min(t):
    """Now, to the five minutes before: so a cache can hold for a while."""
    return pd.Timestamp(t).floor("5min")


def show_room_energy(df, now):
    """Room by room, what the ACs ran, used and cost; against the day before.

    Asked for on 12 Nov so that a better day can be shown as a better day:
    "today we used this much, it cost this, this much of it with nobody in".
    """
    import energy_rooms as er

    campus_here = LINK_BASE.get("campus")
    local = now.tz_convert(PKT)
    midnight = local.normalize()
    day = pd.Timedelta(days=1)
    names = ["Today so far", "Yesterday"]
    if hasattr(st, "segmented_control"):
        pick = st.segmented_control("Day", names, default=names[0],
                                    key="energy_day",
                                    label_visibility="collapsed")
        pick = pick if pick in names else names[0]
    else:
        pick = st.radio("Day", names, horizontal=True, key="energy_day",
                        label_visibility="collapsed")
    if pick == "Today so far":
        upto = _to_5min(local)
        start, end = midnight, upto
        c_start, c_end = midnight - day, upto - day
        title = "AC electricity today, room by room"
        label = "yesterday by this time"
    else:
        start, end = midnight - day, midnight
        c_start, c_end = midnight - 2 * day, midnight - day
        title = "AC electricity yesterday, room by room"
        label = "the day before"

    def iso(t):
        return pd.Timestamp(t).tz_convert("UTC").isoformat()

    try:
        rows = cached_ledger(iso(start), iso(end), campus_here)
        before = cached_ledger(iso(c_start), iso(c_end), campus_here)
    except psycopg2.Error as e:
        st.error("Could not read the rooms (%s)." % type(e).__name__)
        return
    duty = float(load_assumptions().get("ac_duty", 1.0) or 1.0)
    unseen, _ = load_unwatched().get(campus_here, (0, 0.0))
    # The estimate held up against the meters: the latest stretch between
    # two readings, the ledger over the same hours, side by side.
    check = None
    try:
        meters, readings, _ = load_meters()
        codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
        mine = meters[meters["code"].isin(codes)] if len(meters) else meters
        check = er.meter_window(readings, list(mine["code"]) if len(mine)
                                else [], load_solar())
        if check:
            check["ac_kwh"] = er.totals(cached_ledger(
                iso(check["from"]), iso(check["to"]), campus_here))["kwh"]
    except psycopg2.Error:
        check = None
    st.markdown(er.page(LINK_BASE.get("theme") or "dark", title, rows,
                        LINK_BASE, er.totals(before), label, unseen, check,
                        duty), unsafe_allow_html=True)

    # The week, a column a day: is it getting better?
    try:
        week_rows = week_ledgers(local, campus_here)
        week = [(d, er.totals(got), so_far) for d, got, so_far in week_rows]
    except psycopg2.Error:
        week, week_rows = [], []

    # One room's report card, one room at a time (Shamroze, 25 Nov: "AC ke
    # report card bhi ... munasib"; and 24 Nov: one at a time, a picker --
    # never a grid). The costliest room first.
    if rows:
        theme = LINK_BASE.get("theme") or "dark"
        st.markdown(er.ev.css(theme) + '<div class="ec"><div class="ec-h" '
                    'style="margin-top:22px"><span class="t">AC report card'
                    '</span><span class="c">one room at a time &middot; the '
                    'costliest first &middot; against its usual day</span>'
                    '</div></div>', unsafe_allow_html=True)
        names = [r["room"] for r in rows]
        chosen = st.selectbox("Room", names, key="ac_card_room",
                              label_visibility="collapsed")
        row = next((r for r in rows if r["room"] == chosen), rows[0])
        st.markdown(er.ac_card(theme, row, week_rows,
                               so_far=(pick == "Today so far"),
                               upto_h=local.hour + local.minute / 60.0,
                               day=start), unsafe_allow_html=True)
    st.markdown(er.trend(LINK_BASE.get("theme") or "dark", week),
                unsafe_allow_html=True)
    st.markdown(er.rooms_week(LINK_BASE.get("theme") or "dark", week_rows,
                              LINK_BASE), unsafe_allow_html=True)

    # Hour by hour, for the campus, with its last days (Shamroze, 16 Nov:
    # what the ACs cost each day, how much was waste, from which hour to
    # which -- and a chart to keep tracking it). One room's own hours are
    # on its report card above (25 Nov).
    if rows:
        st.markdown(er.hours_page(
            LINK_BASE.get("theme") or "dark", rows, None, week_rows,
            so_far=(pick == "Today so far")), unsafe_allow_html=True)
        st.markdown(er.too_many(
            LINK_BASE.get("theme") or "dark", rows,
            so_far=(pick == "Today so far")), unsafe_allow_html=True)


def er_tot(rows):
    """energy_rooms.totals of a day's ledger rows."""
    import energy_rooms as er
    return er.totals(rows)


@st.cache_data(ttl=600, show_spinner=False)
def cached_proof(campus, bucket):
    """proof.compare over the month's history: every episode of an AC seen
    running in an empty room, before and after the alerts, on the rooms a
    camera reads (alerts on), for one campus or both. Ten minutes."""
    import campus_view
    import empty_view as evw
    import proof
    now = pd.Timestamp.now(tz="UTC")
    month = load_history()
    if month.empty:
        return proof.compare([], now, now)
    cfg = load_rooms_config()
    if campus:
        cfg = cfg[cfg["campus"] == campus]
    read = campus_view.calibrated_counts()
    names = [r["room"] for _, r in cfg.iterrows()
             if read.get(r["room"]) and r.get("alerts", True)]
    first = month["timestamp"].min()
    alive = evw.watched(load_beats(first, now), first, now)
    eps = proof.episodes(month, names, now, alive)
    return proof.compare(eps, first, now,
                         since=proof.first_read(month, names))


def show_savings(now):
    """The savings scoreboard and every room's peak hours (Shamroze, 18 Nov:
    "the savings scoreboard" and "the peak hours' cost in a tab of its own,
    every room's"). Both campuses unless one is picked: the meters are
    140-H's, the rooms are wherever the cameras are."""
    import analysis_view as av
    import energy_view as ev
    import savings

    local = now.tz_convert(PKT)
    mode = LINK_BASE.get("theme") or "dark"
    names = ["Both campuses"] + sorted(set(load_rooms_config()["campus"])
                                       - {"unknown"})
    # The campus the page is on, as every other tab (19 Nov, Shamroze: on
    # 141-C/D this tab opened on both campuses, 140-H's meters and rooms
    # first -- "whatever I open says 140-H"). Both campuses only from the
    # front page's door (?scope=both), or when picked here.
    here = LINK_BASE.get("campus")
    if st.query_params.get("scope") == "both":
        st.session_state["savings_campus"] = names[0]
        try:
            del st.query_params["scope"]
        except Exception:                                   # noqa: BLE001
            pass
    elif st.session_state.get("savings_for") != here:
        # A campus switched in the bar above brings this tab with it.
        st.session_state["savings_campus"] = here if here in names \
            else names[0]
    st.session_state["savings_for"] = here
    if hasattr(st, "segmented_control"):
        pick = st.segmented_control("Campus", names, key="savings_campus",
                                    label_visibility="collapsed")
        pick = pick if pick in names else names[0]
    else:
        pick = st.radio("Campus", names, horizontal=True,
                        key="savings_campus", label_visibility="collapsed")
    where = None if pick == names[0] else pick
    a = load_assumptions()
    rates = ledger_data.rates_of(a)
    with st.spinner("Adding up two weeks of rooms..."):
        try:
            days = week_ledgers(local, where, days=14)
        except psycopg2.Error as e:
            st.error("Could not read the rooms (%s)." % type(e).__name__)
            return
    est, bills = None, None
    try:
        meters, readings, bills = load_meters()
        est = ev.month_estimate(readings, meters, rates, av.peak_window(a))
    except psycopg2.Error:
        est = None
    # The meters are 140-H's: not 141's scoreboard.
    sb = savings.scoreboard(days, est if where in (None, "140-H") else None,
                            bills, av.peak_window(a))
    st.markdown(savings.scoreboard_page(mode, sb), unsafe_allow_html=True)
    # 3 Dec: before and after the alerts -- the proof the page could not
    # show (proof.py); a failure is one line, never the page
    try:
        import proof
        cmp_ = cached_proof(where, local.strftime("%Y-%m-%d %H:")
                            + "%02d" % (local.minute // 10 * 10))
        st.markdown(proof.page(mode, cmp_, proof.money(
            [(d, er_tot(led), so) for d, led, so in days])),
            unsafe_allow_html=True)
    except Exception as e:                                  # noqa: BLE001
        st.caption("The before-and-after could not be worked out (%s)."
                   % type(e).__name__)
    # The scoreboard's seven days and today: the same "usual day" twice.
    st.markdown(savings.peak_page(mode, days[-8:], rates, av.peak_window(a),
                                  LINK_BASE, pick), unsafe_allow_html=True)


def show_energy(df, recent, now):
    """Meters and Analysis as one tab: the readings form first, as the daily
    job; the day-by-day meters; the AC electricity room by room; then the
    analysis of where the empty, cooled hours are (12 Nov: two tabs for one
    question was one too many).

    18 Nov: fifteen sections down one page, seventeen seconds to open. Now
    three parts behind a switch at the top, each drawing only its own:
    the meters and the bill (the readings form first, the daily job), the
    AC room by room, and where to start.
    """
    # 17 Dec: "Campus bills" -- every KE bill of the three campuses
    # (campus_bills.py; Shamroze: "c ka ktna kharcha h d ka ktna h ka ktna")
    parts = ["Meters & bill", "Campus bills", "AC room by room",
             "Where to start"]
    # A campus with no meter recorded (141-C/D, 19 Nov) opened on a single
    # line about 140-H's meters: it opens on the campuses' bills instead.
    has_meters = "meter" in df.columns and bool(df["meter"].notna().any())
    first = parts[0] if has_meters else parts[1]
    if hasattr(st, "segmented_control"):
        pick = st.segmented_control("Part", parts, default=first,
                                    key="energy_part",
                                    label_visibility="collapsed")
        pick = pick if pick in parts else first
    else:
        pick = st.radio("Part", parts, index=parts.index(first),
                        horizontal=True, key="energy_part",
                        label_visibility="collapsed")
    if pick == parts[0]:
        show_meters(df, recent, now)
    elif pick == parts[1]:
        show_campus_bills()
    elif pick == parts[2]:
        show_room_energy(df, now)
    else:
        show_analysis(df, recent, now)


def show_campus_bills():
    """Every K-Electric bill of 140-H, 141-C and 141-D (campus_bills.csv):
    each campus's year, its average month, winter against summer, a chart
    of the months and the meters one by one."""
    import campus_bills as cb

    rows = cb.load()
    s = cb.summary(rows)
    mode = LINK_BASE.get("theme") or "dark"
    # 17 Dec, Shamroze: "pehle k bills vs after k" -- first, and short
    if rows:
        st.markdown(cb.before_after_html(cb.before_after(rows),
                                         proof_line(None), mode),
                    unsafe_allow_html=True)
    if s and s["chart"]:
        d = pd.DataFrame(s["chart"], columns=["month", "campus", "rs"])
        d["Rs lakh"] = (d["rs"] / 1e5).round(1)
        d["bill"] = [cb.label(m) for m in d["month"]]
        st.markdown("**The bills month by month, Rs lakh**")
        fig = px.line(d, x="bill", y="Rs lakh", color="campus", markers=True,
                      category_orders={"campus": cb.CAMPUSES},
                      color_discrete_sequence=["#f08a24", "#4aa3ff",
                                               "#3ecf8e"],
                      labels={"bill": "", "campus": ""})
        # the same transparent, theme=None look as the page's other charts
        fig.update_layout(height=280, margin=dict(l=34, r=4, t=30, b=40),
                          plot_bgcolor="rgba(0,0,0,0)",
                          paper_bgcolor="rgba(0,0,0,0)",
                          font=dict(color=MUTED),
                          legend=dict(orientation="h", y=1.12, x=0),
                          xaxis=dict(tickfont=dict(color=MUTED), nticks=12,
                                     automargin=True),
                          yaxis=dict(gridcolor=LINE, automargin=True,
                                     tickfont=dict(color=MUTED)))
        st.plotly_chart(fig, use_container_width=True, theme=None,
                        config={"displayModeBar": False})
    st.markdown(cb.page_html(s, mode, "cards"), unsafe_allow_html=True)
    # 17 Dec: the latest bill against a year before, the weather taken out
    # (karachi_heat.py, Karachi's temperatures in karachi_heat.csv)
    try:
        import karachi_heat
        heat = karachi_heat.lines(rows)
    except Exception:                                       # noqa: BLE001
        heat = []
    if heat:
        st.markdown("  \n".join(heat))
    if s:
        with st.expander("More: winter vs summer, every meter"):
            st.markdown(cb.page_html(s, mode, "detail"),
                        unsafe_allow_html=True)
            # 17 Dec evening: ways to save, estimates (save_ideas.py)
            try:
                import energy_view
                import karachi_heat
                import save_ideas
                made = energy_view.solar_months(load_solar(400))
                st.markdown("  \n".join(save_ideas.lines(
                    rows, karachi_heat.load(), made)))
            except Exception:                               # noqa: BLE001
                pass


def proof_line(campus):
    """The cameras' own before and after in a sentence (proof.compare, as
    the Savings & peak tab's card): how long an AC left on in an empty room
    ran, before the alerts and since. None when it cannot be worked out."""
    try:
        local = pd.Timestamp.now(tz=PKT)
        c = cached_proof(campus, local.strftime("%Y-%m-%d %H:")
                         + "%02d" % (local.minute // 10 * 10))
    except Exception:                                       # noqa: BLE001
        return None
    b, a = c["before"], c["after"]
    if c["verdict"] == "too early" or not b.get("median"):
        return ("Cameras: too early to compare the empty rooms' ACs (%.0f "
                "days since the alerts)." % c["after_days"])
    if not a.get("n"):
        return ("Cameras: before the alerts an AC left on in an empty room "
                "ran %d min (median); since, none seen." % b["median"])
    return ("Cameras, %d rooms: ACs running in empty rooms %.1f h a day "
            "before the alerts, %.1f h a day since (%.0f days); each time a "
            "median of %d min before, %d min since."
            % (len(c["rooms"]), b.get("hours_per_day") or 0,
               a.get("hours_per_day") or 0, c["after_days"], b["median"],
               a["median"]))


def show_arrivals(df, now):
    """Each room's day, in the order it happened -- one day, or many averaged.

    Controls: a range of days (one day shows that day in full; several
    show each room's usual day, averaged), whether to include the street
    and car parks, and a time window -- the peak tariff by default, since
    that is where the money is, or any stretch of the day. The arithmetic
    is in day_story.py, where it is tested; this only lays it out.
    """
    import analysis_view as av
    import campus_view
    import day_story as ds

    local_now = now.tz_convert(PKT)
    today = local_now.date()
    try:
        month = load_history()
    except psycopg2.Error as e:
        st.error("Could not load history (%s)." % type(e).__name__)
        return
    if month.empty:
        st.info("No history yet.")
        return
    first_day = to_local(month["timestamp"]).min().date()

    assumptions = load_assumptions()
    pk_a, pk_b = av.peak_window(assumptions)

    # One click, no forms. 12 Nov, from the person this page is for: a date
    # picker and a dropdown of time windows lose a newcomer -- the office
    # boy, a technician, the CEO -- before they have seen a single room.
    # So the page opens on a finished day (the last working one; this
    # morning's "today" is three hours of cleaners), and every other view
    # is one button away. Dates and custom times are still there, behind
    # "Choose dates".
    op_days = [d.strip().lower()[:3] for d in
               (load_hours() or {}).get("operations", {}).get(
                   "days", ["mon", "tue", "wed", "thu", "fri"])]

    def workday(d):
        return DAY_NAMES[d.weekday()] in op_days

    last_work = today - timedelta(days=1)
    for _ in range(7):
        if workday(last_work) or last_work <= first_day:
            break
        last_work -= timedelta(days=1)
    last_work = max(last_work, first_day)
    day_options = {
        "%s (%s)" % ("Yesterday" if last_work == today - timedelta(days=1)
                     else "Last working day", last_work.strftime("%a %d %b")):
            (last_work, last_work, False),
        "Today so far": (today, today, False),
        "Last 7 working days, averaged":
            (max(first_day, today - timedelta(days=7)),
             today - timedelta(days=1), True),
        "Choose dates": None,
    }
    hour_options = {
        "Whole day": (0.0, 24.0),
        "Working hours, 10–8": (10.0, 20.0),
        "Morning arrivals, 6–11": (6.0, 11.0),
        "Peak tariff, 6:30–10:30 pm": (pk_a, pk_b),
        "Night, 9 pm–midnight": (21.0, 24.0),
    }

    def one_click(label, options, key):
        """A row of buttons where Streamlit has them, a radio where not."""
        names = list(options)
        if hasattr(st, "segmented_control"):
            got = st.segmented_control(label, names, default=names[0],
                                       key=key)
            return got if got in options else names[0]
        return st.radio(label, names, index=0, horizontal=True, key=key)

    day_pick = one_click("Day", day_options, "arrivals_day")
    only_workdays = False
    if day_options[day_pick] is None:
        c1, c2 = st.columns([1.6, 3])
        picked = c1.date_input("Days", value=(last_work, last_work),
                               min_value=first_day, max_value=today)
        if isinstance(picked, (list, tuple)):
            d_from, d_to = (picked[0], picked[-1]) if picked else \
                (last_work, last_work)
        else:
            d_from = d_to = picked
    else:
        d_from, d_to, only_workdays = day_options[day_pick]
    hour_pick = one_click("Hours", hour_options, "arrivals_hours")
    w_a, w_b = hour_options[hour_pick]
    with_outside = st.checkbox("Include outside", value=False,
                               help="The street, the car parks, the"
                                    " smoking area and the plant.")

    # A department is several rooms read as one: Squat Wolf is five rooms,
    # and the question about it is when the department started and finished,
    # not when Room 3 did. Offered first wherever departments have been
    # written down; a campus with none opens on rooms as before.
    named = bool((df["dept"].astype(str) != "").any()) if "dept" in df else False
    groups = ["By department", "By room"] if named else \
        ["By room", "By department"]
    by_dept = one_click("Show", dict.fromkeys(groups),
                        "arrivals_group") == "By department"
    noun = "Department" if by_dept else "Room"

    day_starts = [pd.Timestamp(d).tz_localize(PKT)
                  for d in pd.date_range(d_from, d_to, freq="D")]
    # An average over a week that counts Saturday and Sunday as two days
    # nobody came is an average of nothing in particular.
    if only_workdays:
        day_starts = [d for d in day_starts if workday(d)] or day_starts
    try:
        beats = load_beats(day_starts[0] - pd.Timedelta(days=1, minutes=15),
                           min(day_starts[-1] + pd.Timedelta(days=1),
                               local_now) + pd.Timedelta(minutes=15))
    except psycopg2.Error:
        beats = None

    # The time window is only worth reading on days it has happened. At
    # eleven in the morning today's peak tariff is seven hours away, and the
    # first version showed an empty table at the top of the page for it.
    win_days = [d for d in day_starts
                if d + pd.Timedelta(hours=w_a) < local_now]
    win_note = ""
    if not win_days:
        win_days = [day_starts[0] - pd.Timedelta(days=1)]
        win_note = "today's has not started yet, so this is yesterday's"
    # Split once. Filtering the month for every room on every day, twice
    # over now that departments are worked out beside rooms, was thousands
    # of passes over the same table for a four-week range.
    by_room = {name: rows for name, rows in month.groupby("room")}
    none_yet = month.iloc[0:0]

    def day_for(names, start, end):
        # One room's day, or a department's: its rooms' days laid together.
        return ds.combine([ds.spells(by_room.get(n, none_yet), start, end,
                                     beats) for n in names])

    def entity_rows(entities):
        out = []
        for room in entities:
            stories, windows, last = [], [], None
            for start in day_starts:
                end = min(start + pd.Timedelta(days=1), local_now)
                if end <= start:
                    continue
                day = day_for(room["members"], start, end)
                story = ds.story(day, start)
                story["brief"] = len(ds.kinds(ds.visits(day))[0])
                # Still busy when the day ended -- at midnight, or now for
                # today -- is not a departure. The first cut only checked
                # today, and a room busy round the clock averaged a "last
                # out" of midnight.
                story["left"] = not (
                    story["last_out"] is not None
                    and story["last_out"] >= end - pd.Timedelta(minutes=1))
                stories.append(story)
                last = (start, end, day, story)
            for start in win_days:
                end = min(start + pd.Timedelta(days=1), local_now)
                windows.append(ds.window(day_for(room["members"], start, end),
                                         start, w_a, w_b))
            if stories:
                out.append((room, stories, windows, last))
        return out

    singles = []
    for _, room in df.iterrows():
        if campus_view.place(room["room"], room.get("zone")) == "outside" \
                and not with_outside:
            continue
        singles.append(dict(room, members=[room["room"]],
                            work=room.get("zone") in overview.WORK_ZONES))
    room_rows = entity_rows(singles)

    if by_dept:
        # A working room nobody has given a department to is its own
        # department, under its own name (Marketing, HR Room); a lobby or a
        # cafe is grouped by its zone. Nothing is filed under a department
        # somebody would have had to guess.
        groups = {}
        for room in singles:
            # The same rule as the overview's department cards, so a
            # department is the same set of rooms on both pages.
            name = overview.department_of(room["room"], room.get("zone"),
                                          room.get("dept")) or room.get("zone")
            groups.setdefault(name or "Other", []).append(room)
        depts = []
        for name, members in sorted(groups.items()):
            units = sum(int(m.get("ac_count") or 0) for m in members
                        if m.get("has_unit"))
            depts.append({
                "room": name if len(members) == 1 else
                "%s \u00b7 %d rooms" % (name, len(members)),
                "members": [m["room"] for m in members],
                "has_unit": bool(units), "ac_count": units,
                "alerts": any(m.get("alerts", True) for m in members),
                "work": any(m["work"] for m in members),
            })
        rows = entity_rows(depts)
    else:
        rows = room_rows

    single = len(day_starts) == 1
    span_text = (("Today" if d_from == today else d_from.strftime("%a %d %b"))
                 if single else "%s – %s, %d days, averaged"
                 % (d_from.strftime("%d %b"), d_to.strftime("%d %b"),
                    len(day_starts)))

    cell = ('padding:5px 8px;border-bottom:1px solid %s;font-size:.76rem;'
            'white-space:nowrap;' % LINE)

    def table(head, body, aligns=None):
        aligns = aligns or ["left"] * len(head)
        html = ('<div style="overflow-x:auto;"><table style="border-collapse:'
                'collapse;width:100%%;"><tr>%s</tr>'
                % "".join('<th style="%stext-align:%s;color:%s;font-weight:600;'
                          'font-size:.7rem;">%s</th>' % (cell, al, MUTED, h)
                          for h, al in zip(head, aligns)))
        for r in body:
            html += "<tr>%s</tr>" % "".join(
                '<td style="%stext-align:%s;">%s</td>' % (cell, al, v)
                for v, al in zip(r, aligns))
        return html + "</table></div>"

    dash = '<span style="color:%s">—</span>' % FAINT

    def muted(text):
        return '<span style="color:%s">%s</span>' % (MUTED, text)

    later = []
    # ---- the time window: what happened inside it, per room -------------
    rate_frac = max(0.0, min(w_b, pk_b) - max(w_a, pk_a)) / max(1e-9, w_b - w_a)
    rate = (assumptions.get("peak_rs_per_kwh", 81) * rate_frac
            + assumptions.get("tariff_rs_per_kwh", 67) * (1 - rate_frac))
    kw = assumptions.get("unit_kw", 1.2)
    # Money is worked out room by room whichever way the page is grouped:
    # a department with one room busy is "busy", but the empty room next
    # door is still cooling nobody, and that is the money.
    win_rows, at_stake, empty_units_h, room_money = [], 0.0, 0.0, {}
    # 3 Dec (Shamroze's rule, every page): rupees only for a room whose
    # units a camera reads; a unit nobody reads is "not read", never money
    import campus_view as _cv
    known, unread = _cv.calibrated_counts(), set()
    for room, stories, windows, last in room_rows:
        a = ds.average_days(stories, windows)["window"]
        if a["busy_pct"] is None:
            continue
        units = int(room.get("ac_count") or 0) if room.get("has_unit") else 0
        load = float(room.get("ac_load") or units) if units else 0.0
        seen = units and known.get(room["room"], 0) >= units
        if units and not seen:
            unread.add(room["room"])
        money = (a["empty_min"] / 60.0 * kw * load * rate
                 if seen and room.get("alerts", True) else None)
        if money:
            at_stake += money
            empty_units_h += a["empty_min"] / 60.0 * units
            room_money[room["room"]] = money
    for room, stories, windows, last in rows:
        a = ds.average_days(stories, windows)["window"]
        if a["busy_pct"] is None:
            continue
        units = int(room.get("ac_count") or 0) if room.get("has_unit") else 0
        money = sum(room_money.get(m, 0.0) for m in room["members"])
        win_rows.append((money or 0, a["busy_pct"], [
            room["room"],
            "<b>%d%%</b>" % round(a["busy_pct"]),
            "%.1f" % a["avg"] if a["avg"] else muted("0"),
            str(a["most"]) if a["most"] else muted("0"),
            ds.spell(a["empty_min"]) if a["empty_min"] else muted("0"),
            ("%.1f" % a["brief"] if not single else "%d" % a["brief"])
            if a["brief"] else muted("0"),
            ds.clock_minutes(a["left_at"]) if a["left_at"] is not None
            else dash,
            ("Rs %s" % format(int(round(money)), ",")) if money else
            (muted("no unit") if not units else
             muted("not read") if any(m in unread for m in
                                      room.get("members") or [room["room"]])
             else dash),
        ]))
    win_rows.sort(key=lambda r: (-r[0], -r[1]))
    label = ("%s – %s" % (ds.clock_minutes(w_a * 60),
                               ds.clock_minutes(w_b * 60 - 1)
                               if w_b >= 24 else ds.clock_minutes(w_b * 60)))
    later.append(lambda: st.markdown(
        '<div style="font-size:1.1rem;font-weight:720;margin:6px 0 2px;">'
        '%s</div><div style="font-size:.74rem;color:%s;margin-bottom:8px;">'
        '%s · %s. Busy is the share of the window somebody was there;'
        ' <b>empty</b> is per day; <b>Rs at stake</b> is that empty time'
        ' multiplied by each room\'s units at %.1f kW and Rs %.0f a unit'
        '%s -- only for rooms whose AC a camera reads ("not read": no'
        ' camera sees the unit, so no rupees are guessed).%s</div>'
        % (hour_pick, MUTED, label,
           win_note or span_text, kw, rate,
           " (the peak rate)" if rate_frac >= 0.999 else
           " (blended with the peak rate)" if rate_frac > 0 else "",
           " A department is busy while any of its rooms is, with its"
           " people added up across them; its Rs is still added up room by"
           " room, so an empty room beside a busy one still counts."
           if by_dept else ""),
        unsafe_allow_html=True))
    if at_stake:
        later.append(lambda: st.markdown(
            '<div style="font-size:.85rem;margin-bottom:8px;">Rooms with a'
            ' unit sat empty for <b>%.1f unit-hours</b> a day in this window'
            ' — up to <b>Rs %s a day</b>, Rs %s over 30 days.</div>'
            % (empty_units_h, format(int(round(at_stake)), ","),
               format(int(round(at_stake * 30)), ",")),
            unsafe_allow_html=True))
    later.append(lambda: st.markdown(table(
        [noun, "Busy", "Avg people", "Most", "Empty", "Brief visits",
         "Last left", "Rs at stake"],
        [r[2] for r in win_rows],
        ["left", "right", "right", "right", "right", "right", "left",
         "right"]), unsafe_allow_html=True))

    # ---- empty, with the AC on: every building, not just this campus ------
    # 12 Nov: until the cameras are re-aimed most units cannot be read, so
    # the question meanwhile is how long each room sat empty while its AC
    # ran or would have -- across 140-H and 141's three buildings at once,
    # inside the hours picked above, so "Peak tariff" means the peak.
    def empty_with_ac():
        import energy_rooms as er

        rates = (float(assumptions.get("tariff_rs_per_kwh", 67) or 67),
                 float(assumptions.get("peak_rs_per_kwh", 81) or 81))
        duty = float(assumptions.get("ac_duty", 1.0) or 1.0)
        upto = _to_5min(local_now)
        days = []
        for start in day_starts:
            a = start + pd.Timedelta(hours=w_a)
            b = min(start + pd.Timedelta(hours=w_b), upto)
            if b > a:
                # A finished day is kept an hour; today, five minutes.
                fn = (cached_ledger_past
                      if start + pd.Timedelta(days=1) <= upto
                      else cached_ledger)
                try:
                    days.append(fn(
                        a.tz_convert("UTC").isoformat(),
                        b.tz_convert("UTC").isoformat(), None))
                except psycopg2.Error:
                    return
        if not days:
            return
        rows_e = days[0] if len(days) == 1 else er.average(days)
        when = span_text + ("" if hour_pick == "Whole day"
                            else " · " + hour_pick.lower())
        if len(days) > 1:
            when += " · a day, on average"
        st.markdown(er.empty_page(mode, rows_e, LINK_BASE, when,
                                  rates=rates, duty=duty),
                    unsafe_allow_html=True)

    mode = LINK_BASE.get("theme") or "dark"
    mode = mode if mode in ("light", "dark") else "dark"

    # ---- recommended AC timings (Shamroze, 13 Nov) --------------------------
    # From the usual day, not the day picked above: the last ten working
    # days, each room's people half hour by half hour, turned into how many
    # of its units to run when. The arithmetic is in ac_plan.py, tested.
    def recommended_ac():
        import ac_plan
        try:
            every = cached_ac_timings(today.isoformat())
        except psycopg2.Error:
            return
        here = {r["room"] for r in singles}
        items = [i for i in every if i["room"] in here]
        if not items:
            return
        hours = work_hours()
        rate = float(assumptions.get("tariff_rs_per_kwh", 67) or 67)
        colours = ac_timing_colours(mode)
        days = max(i["days"] for i in items)
        st.markdown(ac_plan.page(items[:8], colours, days, hours, rate),
                    unsafe_allow_html=True)
        if items[8:]:
            with st.expander("The other %d rooms with a unit"
                             % len(items[8:])):
                st.markdown(ac_plan.page(items[8:], colours, days, hours,
                                         rate, heading=False),
                            unsafe_allow_html=True)

    # ---- who comes when ----------------------------------------------------
    st.markdown(
        '<div style="font-size:1.1rem;font-weight:720;margin:22px 0 2px;">'
        'Who comes when</div><div style="font-size:.74rem;color:%s;'
        'margin-bottom:8px;">%s, earliest start first. An <b>early visit</b>'
        ' is a short first spell followed by at least half an hour empty --'
        ' usually housekeeping -- and the day starts after it. <b>Brief'
        ' visits</b> are fifteen minutes or less, one or two people: an'
        ' office boy, the cleaner, a guard.</div>' % (MUTED, span_text),
        unsafe_allow_html=True)

    if not single:
        # What each room's AC wasted a day, on average over these days -- as
        # the one-day lines say it (Shamroze, 12 Nov). Whole days, this
        # campus, the same ledger as the Energy tab.
        waste_day, n_days = {}, 0
        try:
            upto = _to_5min(local_now)
            for d0 in day_starts:
                d1 = min(d0 + pd.Timedelta(days=1), upto)
                if d1 <= d0:
                    continue
                fn = (cached_ledger_past
                      if d0 + pd.Timedelta(days=1) <= local_now
                      else cached_ledger)
                led = fn(d0.tz_convert("UTC").isoformat(),
                         d1.tz_convert("UTC").isoformat(),
                         LINK_BASE.get("campus"))
                # A day the loop barely watched would pull the average
                # down: only days watched for half of them or more count.
                if not led or led[0].get("watched_h", 24) < 12:
                    continue
                n_days += 1
                for r in led:
                    waste_day[r["room"]] = (waste_day.get(r["room"], 0.0)
                                            + r["waste_rs"])
        except psycopg2.Error:
            waste_day = {}

        def wasted(members):
            if not n_days:
                return dash
            rs = sum(waste_day.get(m, 0.0) for m in members) / n_days
            if not any(m in waste_day for m in members):
                return muted("no AC")
            return ('<b style="color:#d18a00">Rs %s</b>'
                    % format(int(round(rs)), ",")) if rs >= 1 else muted("0")

        body = []
        for room, stories, windows, last in rows:
            a = ds.average_days(stories)
            if not a["days_used"]:
                continue
            body.append((a["starts"] if a["starts"] is not None else 9e9, [
                room["room"],
                "%d of %d" % (a["days_used"], a["days"]),
                ds.clock_minutes(a["first_in"]) if a["first_in"] is not None
                else dash,
                ("%d of %d days" % (a["early_days"], a["days_used"])
                 + muted(", then empty %s" % ds.spell(a["early_empty"])))
                if a["early_days"] else dash,
                "<b>%s</b>" % ds.clock_minutes(a["starts"])
                if a["starts"] is not None else dash,
                "%d %s" % (a["peak"], muted("usually ~%s" %
                                            ds.clock_minutes(a["peak_at"])))
                if a["peak"] else dash,
                "%d%%" % round(a["busy_pct"]) if a["busy_pct"] is not None
                else dash,
                "%.1f" % a["brief"] if a["brief"] else muted("0"),
                ds.clock_minutes(a["last_out"]) if a["last_out"] is not None
                else dash,
                wasted(room["members"]),
            ]))
        body.sort(key=lambda b: b[0])
        st.markdown(table(
            [noun, "Days used", "First in", "Early visit", "Day starts",
             "Peak", "Busy", "Brief / day", "Last out",
             "Wasted / day" + (" (%d watched)" % n_days if n_days else "")],
            [b[1] for b in body],
            ["left", "right", "left", "left", "left", "left", "right",
             "right", "left", "right"]), unsafe_allow_html=True)
        empty_with_ac()
        for show in later:
            show()
        recommended_ac()
        return

    # One day: four numbers, then the timeline, then the detail for anyone
    # who wants it.
    import day_timeline as dt

    # The theme lives in the address (LINK_BASE), not the session: read from
    # the session it was always "dark", so in the light theme every track
    # was drawn dark and every department's name in a grey meant for a dark
    # page -- on white, the names could not be read at all.
    mode = LINK_BASE.get("theme") or "dark"
    mode = mode if mode in ("light", "dark") else "dark"
    # Who opened the place is a question about where people work: the
    # cafe's breakfast and the guard at the gate are not the day starting,
    # and the overview already says so -- the two pages name the same room.
    # Nor is the night: AutoOS "first to arrive at 2:38 night" on 12 Nov.
    stayed = [(room, s) for room, _, _, (_, _, _, s) in rows
              if s["starts"] is not None and not s["carried"]
              and not s.get("unseen")
              and room.get("work", True)
              and pd.Timestamp(s["starts"]).tz_convert(PKT).hour
              >= overview.DAY_OPENS_AT]
    # Rooms already in use when the cameras came on (18 Nov: the loop back
    # at 10:25, and every room "arrived" then): the first arrival was
    # before that, and the page says so rather than naming the restart.
    came_on = [s["first_in"] for room, _, _, (_, _, _, s) in rows
               if s.get("unseen") and room.get("work", True)]
    # each room's 24 hours worked out once (3 Dec: once for every hour, 24
    # times over -- 1.5 s of the page)
    per_room = [ds.hourly(day, st_) for _, _, _, (st_, _, day, _) in rows]
    totals = []
    for i in range(24):
        hour = [h[i] for h in per_room if h[i] is not None]
        totals.append(sum(hour) if hour else None)
    busiest = max(range(24), key=lambda i: totals[i] or 0)
    if came_on:
        first_tile = ("First to arrive", "before %s" % ds.clock(min(came_on)),
                      "the cameras came on then, %d room%s in use"
                      % (len(came_on), "" if len(came_on) == 1 else "s"))
    else:
        first_tile = (
            "First to arrive",
            ds.clock(min(s["starts"] for _, s in stayed)) if stayed
            else "\u2014",
            min(stayed, key=lambda r: r[1]["starts"])[0]["room"] if stayed
            else "")
    tiles = [
        first_tile,
        ("The day started",
         ds.clock_minutes(sorted(ds.minute_of_day(s["starts"])
                                 for _, s in stayed)[len(stayed) // 2])
         if stayed else "\u2014",
         "median of the rooms seen arriving" if came_on
         else "median across rooms"),
        ("Busiest hour",
         "~%d people" % round(totals[busiest]) if totals[busiest] else "\u2014",
         "around %s" % ds.clock(day_starts[0] + pd.Timedelta(hours=busiest))
         if totals[busiest] else ""),
        # The window picked above, not always the peak (26 Nov: "Whole day"
        # was titled "in the peak tariff"), and an upper bound -- every unit
        # running while its room sat empty -- beside the cameras' own
        # figure ("Empty, with the AC on") further down.
        ("Empty rooms, %s" % (str(hour_pick).split(",")[0].lower()
                              if hour_pick and hour_pick != "Whole day"
                              else "all day"),
         ("up to Rs %s" % format(int(round(at_stake)), ",")) if at_stake
         else "\u2014",
         ("if every unit ran while its room was empty: %.0f unit-hours%s"
          % (empty_units_h, ", yesterday" if win_note else ""))
         if at_stake else "no room with a unit sat empty"),
    ]
    st.markdown(
        '<div style="display:flex;flex-wrap:wrap;gap:12px;margin:4px 0 16px;">'
        + "".join(
            '<div style="flex:1 1 180px;padding:12px 14px;border:1px solid %s;'
            'border-radius:10px;background:%s;"><div style="font-size:.7rem;'
            'color:%s;">%s</div><div style="font-size:1.55rem;font-weight:700;'
            'color:%s;line-height:1.2;margin-top:2px;">%s</div>'
            '<div style="font-size:.7rem;color:%s;margin-top:2px;">%s</div>'
            '</div>' % (LINE, SURFACE, MUTED, k, TEXT, v, MUTED, n)
            for k, v, n in tiles) + "</div>", unsafe_allow_html=True)

    empty_with_ac()

    ordered = sorted(rows, key=lambda r: (
        r[3][3]["first_in"] is None, r[3][3]["starts"] is None,
        r[3][3]["starts"] or r[3][3]["first_in"] or r[3][0], r[0]["room"]))
    # On each room's own line, beside its 24 hours: how long it sat empty
    # and what its AC wasted (Shamroze, 12 Nov) -- the whole day, whatever
    # hours are picked above, from the same ledger as the Energy tab.
    led = {}
    try:
        d0 = day_starts[0]
        d1 = min(d0 + pd.Timedelta(days=1), _to_5min(local_now))
        fn = (cached_ledger_past if d0 + pd.Timedelta(days=1) <= local_now
              else cached_ledger)
        if d1 > d0:
            led = {r["room"]: r for r in fn(
                d0.tz_convert("UTC").isoformat(),
                d1.tz_convert("UTC").isoformat(), None)}
    except psycopg2.Error:
        led = {}
    extra = {}
    for r in ordered:
        s = r[3][3]
        if s["busy_pct"] is None:
            continue
        empty_min = s["watched_min"] * (1 - s["busy_pct"] / 100.0)
        mine = [led[m] for m in r[0]["members"] if m in led]
        waste = sum(x["waste_rs"] for x in mine)
        text = "empty %s" % ds.spell(empty_min) if empty_min >= 1 \
            else "never empty"
        if waste >= 1:
            text += " · Rs %s wasted" % format(int(round(waste)), ",")
        elif mine:
            text += " · no AC wasted"
        extra[r[0]["room"]] = (text, waste >= 1)
    st.markdown(dt.render(
        [(r[0]["room"], r[3][2], r[3][3], r[3][3]["left"]) for r in ordered],
        day_starts[0], local_now, (pk_a, pk_b), mode, extra, work_hours()),
        unsafe_allow_html=True)

    for show in later:
        show()
    recommended_ac()

    detail = st.expander("Every number for this day, as tables")
    body, strips = [], []
    for room, stories, windows, (start, end, day, s) in rows:
        stretch = (ds.peak_stretch(ds.by_minute(day, start))
                   if s["starts"] is not None else None)
        if s["first_in"] is None:
            first_in = muted("nobody" if s["busy_pct"] is not None
                             else "not watched")
        elif s["carried"]:
            first_in = muted("from last night")
        elif s.get("unseen"):
            first_in = muted("in before the cameras came on, %s"
                             % ds.clock(s["first_in"]))
        else:
            first_in = ds.clock(s["first_in"]) + (
                '<br><span style="color:%s;font-size:.7rem">brief visits'
                ' only</span>' % MUTED if s["starts"] is None else "")
        early = ("%s–%s %s" % (ds.clock(s["early"]["from"]),
                                    ds.clock(s["early"]["to"]),
                                    muted("then empty %s" % ds.spell(
                                        s["early"]["empty_after_min"])))
                 if s["early"] else dash)
        if stretch:
            def at_min(m):
                return ds.clock(start + pd.Timedelta(minutes=m))
            out = ("nobody left" if not stretch["breaks"] else
                   "out %d×, %s in all" % (stretch["breaks"],
                                               ds.spell(stretch["away_min"])))
            stretch_html = ('%s → %s<br><span style="color:%s;'
                            'font-size:.7rem">%s · longest stay %s</span>'
                            % (at_min(stretch["from"]), at_min(stretch["to"]),
                               MUTED, out, ds.spell(stretch["longest_stay"])))
        else:
            stretch_html = dash
        hours = ds.hourly(day, start)
        top = max([v for v in hours if v] or [1])
        strip = "".join(
            '<span title="%s: %s" style="display:inline-block;width:4.1%%;'
            'height:12px;margin-right:.07%%;border-radius:1px;background:%s;'
            'opacity:%.2f;"></span>'
            % (ds.clock(start + pd.Timedelta(hours=i)),
               "not watched" if v is None else "%.1f people" % v,
               SUNKEN if v is None or v == 0 else SLOT_INK["occupied"],
               0.35 if v is None else 1.0 if v == 0 else
               0.25 + 0.75 * min(1.0, v / top))
            for i, v in enumerate(hours))
        strip = ('<span style="display:inline-block;min-width:260px;'
                 'width:100%%;">%s</span>' % strip)
        body.append((s["starts"] is None, s["starts"] or start, [
            room["room"], first_in, early,
            muted("from last night") if s["carried"] else
            muted("before %s" % ds.clock(s["starts"]))
            if s.get("unseen") and s["starts"] == s["first_in"] else
            "<b>%s</b>" % ds.clock(s["starts"]) if s["starts"] else dash,
            "%d %s" % (s["peak"], muted("at %s" % ds.clock(s["peak_at"])))
            if s["peak_at"] is not None else dash,
            stretch_html,
            str(s["brief"]) if s["brief"] else muted("0"),
            "%d%%" % round(s["busy_pct"]) if s["busy_pct"] is not None
            else dash,
            muted("still in") if not s["left"] else
            ds.clock(s["last_out"]) if s["last_out"] else dash,
            strip]))
        strips.append((room["room"], s, ds.parts(day, start)))
    body.sort(key=lambda b: (b[0], b[1]))
    axis = ('<span style="display:inline-block;min-width:260px;width:100%%;">'
            + "".join('<span style="display:inline-block;width:25%%;">%s</span>'
                      % lab for lab in ("12 night", "6 morn", "noon", "6 eve"))
            + "</span>")
    body.append((True, None, [""] * 9 + [
        '<span style="font-size:.64rem;color:%s">%s</span>' % (FAINT, axis)]))
    detail.markdown(table(
        [noun, "First in", "Early visit", "Day starts", "Peak",
         "Busy stretch", "Brief visits", "Busy", "Last out", ""],
        [b[2] for b in body],
        ["left", "left", "left", "left", "left", "left", "center", "right",
         "left", "left"]), unsafe_allow_html=True)

    titles = ["After midnight<br>12–5", "Morning<br>5–12",
              "Afternoon<br>12–5", "Evening<br>5–9",
              "Night<br>9–12"]
    part_rows = []
    for name, s, parts in strips:
        if s["first_in"] is None:
            continue
        cells = [name]
        for part in parts:
            if part["busy_pct"] is None:
                cells.append(muted("not watched"))
            elif not part["busy_pct"] and not part["brief"]:
                cells.append(muted("empty"))
            else:
                bits = ["<b>%d%%</b>" % round(part["busy_pct"])]
                if part["most"]:
                    bits.append("max %d" % part["most"])
                if part["brief"]:
                    bits.append(muted("%d brief" % part["brief"]))
                cells.append(" · ".join(bits))
        part_rows.append(cells)
    detail.markdown(
        '<div style="font-size:1rem;font-weight:700;margin:22px 0 2px;">'
        'Parts of the day</div><div style="font-size:.74rem;color:%s;'
        'margin-bottom:8px;">one person in and out is an office boy or a'
        ' guard; one person sitting there all evening is somebody working'
        ' late.</div>' % MUTED, unsafe_allow_html=True)
    detail.markdown(table([noun] + titles, part_rows),
                    unsafe_allow_html=True)


def split_by_day(start, end):
    """Minutes between two moments, split across the local days they fall in."""
    out = {}
    if end <= start:
        return out
    cursor = start
    while cursor < end:
        local = to_local(pd.Series([cursor])).iloc[0]
        midnight = (local.normalize() + pd.Timedelta(days=1)).tz_convert("UTC")
        step = min(midnight, end)
        out[local.date()] = out.get(local.date(), 0.0) + \
            (step - cursor).total_seconds() / 60.0
        cursor = step
    return out


def day_calendar(month, rooms, now, coverage, days=28):
    """A square per day: how much air-conditioned room sat empty that day.

    Weeks as columns, weekdays as rows, so a habit shows up as a stripe --
    every Saturday dark, or every evening after a particular change. A day
    nothing was watching is drawn differently from a day nothing happened,
    because on a calendar those two look the same and only one is good news.
    """
    per_day = {}
    for room in rooms:
        mine = month[month["room"] == room].sort_values("timestamp")
        if mine.empty:
            continue
        edges = list(mine["timestamp"]) + [now]
        for index, state in enumerate(mine["status"]):
            if state != "empty":
                continue
            for day, minutes in split_by_day(edges[index], edges[index + 1]).items():
                per_day[day] = per_day.get(day, 0.0) + minutes

    today = to_local(pd.Series([now])).iloc[0].date()
    first = today - pd.Timedelta(days=days - 1)
    # Start the grid on the Monday on or before the first day, so the rows
    # line up as weekdays rather than drifting.
    first = first - pd.Timedelta(days=first.weekday())
    weeks = ((today - first).days // 7) + 1
    worst = max(per_day.values()) if per_day else 1.0

    rows = ""
    for weekday in range(7):
        cells = ""
        for week in range(weeks):
            day = first + pd.Timedelta(days=week * 7 + weekday)
            if day > today:
                cells += '<span style="width:15px;height:15px;"></span>'
                continue
            watched = coverage.get(day, 0.0)
            if watched < 1.0:
                fill, title = SUNKEN, "%s - nothing was watching" % day
            else:
                share = min(1.0, (per_day.get(day, 0.0) / worst) if worst else 0)
                fill = ("rgba(192,91,69,%.2f)" % (0.16 + 0.84 * share)
                        if share > 0.02 else SUNKEN)
                title = ("%s - %s of empty cooled room, %s watched"
                         % (day, spell(per_day.get(day, 0.0)),
                            spell(watched * 60)))
            cells += ('<span title="%s" style="width:15px;height:15px;'
                      'border-radius:3px;background:%s;display:inline-block;'
                      '"></span>' % (title, fill))
        rows += ('<div style="display:flex;gap:3px;margin-bottom:3px;'
                 'align-items:center;">'
                 '<span style="flex:0 0 30px;font-size:.6rem;color:%s;">%s'
                 '</span>%s</div>'
                 % (FAINT, ["Mon", "", "Wed", "", "Fri", "", "Sun"][weekday],
                    cells))
    return rows


def show_cameras(df, now):
    """Which cameras answer, and which ones do not.

    Measured from the one thing that actually says so: a room goes to
    "unknown" when a camera it depends on did not reply, and that state is
    recorded like any other. Nothing here is inferred from whether anyone was
    seen -- an empty room and a blind one look identical from the outside, and
    treating them as the same is how a dead camera turns into a quiet month of
    "nobody uses that room".
    """
    try:
        month = load_history()
    except psycopg2.Error as e:
        st.error("Could not load history (%s)." % type(e).__name__)
        return

    week_start = now - pd.Timedelta(days=7)
    rows = []
    for _, room in df.iterrows():
        mine = month[month["room"] == room["room"]].sort_values("timestamp")
        blind = status_minutes(month, room["room"], week_start, now).get(
            "unknown", 0.0)
        # Times it went silent, not rows: a camera that flaps produces a row
        # each way, and counting rows would double every outage.
        drops = 0
        previous = None
        for state in mine["status"]:
            if state == "unknown" and previous != "unknown":
                drops += 1
            previous = state
        answered = mine[mine["status"] != "unknown"]
        rows.append({
            "room": room["room"], "zone": room["zone"],
            "cameras": room["cameras"], "level": room["level"],
            "silent_now": room["status"] == "unknown",
            "blind_minutes": blind, "drops": drops,
            "last_answer": (answered["timestamp"].max()
                            if not answered.empty else pd.NaT)})
    health = pd.DataFrame(rows)

    silent = health[health["silent_now"]]
    flaky = health[(~health["silent_now"]) & (health["drops"] > 0)]
    week_minutes = 7 * 24 * 60.0
    worst = health["blind_minutes"].max()

    st.markdown(
        '<div style="display:flex;gap:11px;flex-wrap:wrap;margin-bottom:14px;">'
        '%s%s%s%s</div>' % (
            figure_row("Cameras", int(df["cameras"].sum()),
                       "across %d rooms" % len(df)),
            figure_row("Silent right now", len(silent),
                       "rooms whose camera did not reply",
                       INK["Fault"]["fg"] if len(silent) else TEXT),
            figure_row("Dropped out this week", int(health["drops"].sum()),
                       "separate outages, not readings",
                       INK["Amber"]["fg"] if health["drops"].sum() else TEXT),
            figure_row("Worst room", spell(worst) if worst else "\u2014",
                       "longest unanswered in seven days")),
        unsafe_allow_html=True)

    if not silent.empty:
        st.markdown(
            '<div style="background:%s;border:1px solid %s;border-left:5px '
            'solid %s;border-radius:11px;padding:12px 16px;margin-bottom:14px;">'
            '<div style="font-weight:680;color:%s;margin-bottom:4px;">'
            'Not answering now</div>'
            '<div style="font-size:.8rem;color:%s;">%s</div>'
            '<div style="font-size:.72rem;color:%s;margin-top:5px;">These'
            ' rooms are reported as unknown, never as empty. A camera that'
            ' stopped looking is not a room that stopped being used.</div>'
            '</div>'
            % (INK["Fault"]["bg"], INK["Fault"]["edge"], INK["Fault"]["bar"],
               INK["Fault"]["fg"], INK["Fault"]["fg"],
               ", ".join("%s (last answered %s)"
                         % (r["room"],
                            "never" if pd.isna(r["last_answer"]) else
                            "%s ago" % spell(minutes_since(r["last_answer"], now)))
                         for _, r in silent.iterrows()),
               MUTED), unsafe_allow_html=True)

    st.markdown(
        '<div style="font-size:1.1rem;font-weight:720;margin-bottom:2px;">'
        'Time unanswered, last seven days</div>'
        '<div style="font-size:.74rem;color:%s;margin-bottom:9px;">'
        'every room, worst first. A bar that is barely there is a camera doing'
        ' its job.</div>' % MUTED, unsafe_allow_html=True)

    health = health.sort_values("blind_minutes", ascending=False)
    bars = ""
    for _, r in health.iterrows():
        share = 100.0 * r["blind_minutes"] / week_minutes
        colour = (INK["Fault"]["bar"] if r["silent_now"]
                  else INK["Amber"]["bar"] if r["drops"]
                  else INK["Green"]["bar"])
        bars += (
            '<div style="display:flex;align-items:center;gap:9px;'
            'margin-bottom:4px;">'
            '<span style="flex:0 0 150px;font-size:.76rem;color:%s;'
            'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">%s'
            '</span>'
            '<span style="flex:1 1 auto;height:12px;background:%s;'
            'border-radius:3px;overflow:hidden;">'
            '<span style="display:block;height:12px;width:%.2f%%;background:%s;'
            'border-radius:3px;"></span></span>'
            '<span style="flex:0 0 86px;text-align:right;font-size:.72rem;'
            'color:%s;">%s</span>'
            '<span style="flex:0 0 78px;text-align:right;font-size:.68rem;'
            'color:%s;">%s</span></div>'
            % (INK[r["level"]]["fg"], r["room"], SUNKEN, max(share, 0.4),
               colour, MUTED,
               spell(r["blind_minutes"]) if r["blind_minutes"] else "\u2014",
               FAINT,
               "%d drop%s" % (r["drops"], "" if r["drops"] == 1 else "s")
               if r["drops"] else "steady"))
    st.markdown(bars, unsafe_allow_html=True)
    st.caption("Measured from the rooms' own recorded state, not guessed at"
               " from whether anybody was seen. Counted as separate outages"
               " rather than readings, so a camera that flaps in and out is"
               " one drop per outage. Only covers time the loop was running:"
               " a camera cannot be found silent while nothing was asking.")


def show_stills(cooled, now):
    """The walk round, without the walk.

    Ten past seven, the office emptying, somebody wants to see the rooms
    before going home. A still answers that; a video stream would not answer
    it any better and would be a far larger thing to have built.
    """
    shots = []
    if os.path.isdir(SNAPSHOT_DIR):
        for _, room in cooled.iterrows():
            safe = "".join(c if c.isalnum() else "_" for c in room["room"])
            path = os.path.join(SNAPSHOT_DIR, "%s.jpg" % safe)
            if os.path.exists(path):
                shots.append((room, path,
                              (time.time() - os.path.getmtime(path)) / 60))
    if not shots:
        st.info("No stills yet. Turn them on in rooms.yaml — set"
                " `snapshots: enabled: true` — and restart the loop."
                " Pictures are a different kind of data from counts, so this"
                " is off until somebody decides otherwise.")
        return
    st.caption("Faces, screens, keyboards and phones are blurred before the"
               " file is written — the same pass that blurs an alert"
               " snapshot. One still per room, overwritten every pass, kept on"
               " this machine and never sent to the database.")
    for start in range(0, len(shots), 4):
        for column, (room, path, age) in zip(st.columns(4),
                                             shots[start:start + 4]):
            column.image(path, use_container_width=True)
            column.markdown(
                '<div style="font-size:.78rem;font-weight:600;color:%s;'
                'margin-top:-6px;">%s</div><div style="font-size:.66rem;'
                'color:#7E888E;">%s &middot; %s</div>'
                % (INK[room["level"]]["fg"], room["room"], room["headline"],
                   "%d min old" % age if age >= 1 else "just now"),
                unsafe_allow_html=True)


def show_numbers(df, cooled, recent, now):
    """What the empty cooled-room time would amount to, and the week behind it.

    Every figure here is conditional and the page says so out loud. How long
    each air-conditioned room stood empty is measured. Whether its unit was
    running is not, because none is calibrated. So this answers "if they were
    running, how much is sitting on the table", which is the question worth
    asking before anyone spends a Saturday moving cameras, and is not the same
    claim as a saving.
    """
    assumptions = load_assumptions()
    month = month_rows()
    day_start = now - pd.Timedelta(hours=DETAIL_HOURS)

    # Rooms whose cooling is a choice. The server rooms have units and are
    # empty of people nearly always, so counting their empty hours here put
    # them at the top of the waste list and inflated every figure under it --
    # with time that is not waste at all, but the thing keeping the equipment
    # alive. A number that goes into a business case cannot include it.
    discretionary = cooled[cooled["alerts"]]
    empty_minutes = sum(
        status_minutes(recent, room, day_start, now).get("empty", 0.0)
        for room in discretionary["room"])
    kwh = empty_minutes / 60.0 * assumptions.get("unit_kw", 1.2)
    rupees = kwh * assumptions.get("tariff_rs_per_kwh", 55)
    co2 = kwh * assumptions.get("co2_kg_per_kwh", 0.45)

    # Tree-YEARS, with no multiplying by 365. Projecting one day's carbon
    # across a year turned 89 kg into "1,544 trees" -- a number nobody would
    # believe and nobody should.
    trees = co2 / max(assumptions.get("co2_kg_per_tree_year", 21), 1)

    st.markdown(
        '<div style="display:flex;align-items:baseline;gap:10px;'
        'margin:0 0 3px;"><span style="font-size:1.1rem;font-weight:720;">'
        'What that empty time is worth</span>'
        '<span style="font-size:.72rem;color:#8A949A;">last %dh</span></div>'
        '<div style="font-size:.76rem;color:#8A949A;margin-bottom:10px;'
        'max-width:980px;">An upper bound, not a saving, and a loose one. The'
        ' empty time is measured; whether any unit was running is not, because'
        ' none is calibrated. It covers the night as well, when the units are'
        ' presumably already off, so the real figure is well below this. Read'
        ' it as <b>if every unit in those rooms had run through all of it</b>,'
        ' at %s kW each and Rs %s a unit.</div>'
        % (DETAIL_HOURS, assumptions.get("unit_kw", 1.2),
           assumptions.get("tariff_rs_per_kwh", 55)), unsafe_allow_html=True)

    # ---- which hours the money is actually in -----------------------------
    #
    # A room left cooling through a lunch break costs about fifty rupees. The
    # same room left cooling from eight at night until ten the next morning
    # costs about nine hundred, and across a weekend about four thousand. One
    # night is worth eighteen lunch breaks and one weekend eighty-three.
    #
    # A single total hides that completely, and a total that hides where the
    # money is sends people to chase the wrong thing -- walking the floor at
    # lunchtime while the real figure is made overnight by nobody.
    by_period = {WORKING: 0.0, AFTER_HOURS: 0.0, WEEKEND: 0.0}
    week_start = now - pd.Timedelta(days=7)
    for room in discretionary["room"]:
        mine = month[month["room"] == room].sort_values("timestamp")
        if mine.empty:
            continue
        edges = list(mine["timestamp"]) + [now]
        for index, state in enumerate(mine["status"]):
            if state != "empty":
                continue
            began, ended = max(edges[index], week_start), edges[index + 1]
            if ended <= began:
                continue
            for bucket, minutes in split_by_period(began, ended, hours).items():
                by_period[bucket] += minutes

    if sum(by_period.values()) > 0:
        st.divider()
        biggest = max(by_period, key=by_period.get)
        tiles = "".join(
            figure_row(name.title(), "Rs %s" % format(round(money(mins, assumptions)[1]), ","),
                       "%s empty" % spell(mins),
                       "#A33434" if name == biggest else "#E6EAED")
            for name, mins in ((WORKING, by_period[WORKING]),
                               (AFTER_HOURS, by_period[AFTER_HOURS]),
                               (WEEKEND, by_period[WEEKEND])))
        st.markdown(
            '<div style="font-size:1.1rem;font-weight:720;margin-bottom:2px;">'
            'Which hours it happens in</div>'
            '<div style="font-size:.74rem;color:#8A949A;margin-bottom:9px;">'
            'the last seven days, split by the kind of time &mdash; same upper'
            ' bound, same assumptions</div>'
            '<div style="display:flex;gap:11px;flex-wrap:wrap;">%s</div>'
            % tiles, unsafe_allow_html=True)
        st.caption("One night left running is worth about eighteen lunch"
                   " breaks, and one weekend about eighty-three. If the"
                   " largest figure here is not working hours, walking the"
                   " floor at lunchtime is not where the money is \u2014"
                   " timers and an evening sweep are.")

    st.markdown(
        '<div style="display:flex;gap:11px;flex-wrap:wrap;margin-bottom:6px;">'
        '%s%s%s%s</div>' % (
            figure_row("Empty cooled-room time", spell(empty_minutes),
                       "%d rooms added together" % len(discretionary)),
            figure_row("Electricity at stake", "%s kWh" % format(round(kwh), ","),
                       "at %s kW per unit" % assumptions.get("unit_kw", 1.2)),
            figure_row("Rupees at stake", "Rs %s" % format(round(rupees), ","),
                       "at Rs %s a unit"
                       % assumptions.get("tariff_rs_per_kwh", 55)),
            figure_row("Carbon at stake", "%s kg" % format(round(co2), ","),
                       "what about %d trees take up in a year"
                       % max(round(trees), 1))), unsafe_allow_html=True)
    st.caption("Change any of these in the `assumptions` block of rooms.yaml"
               " — they are kept there, not in the code, so they can be"
               " argued with.")

    # ---- where the empty cooled-room time actually goes -------------------
    #
    # The total says there is something to look at. It does not say where, and
    # thirty rooms is too many to work through evenly. Ranked, it usually turns
    # out that three or four rooms carry most of it, and those are the ones
    # worth a timer, a word with whoever uses them, or a camera moved.
    st.divider()
    ranked = sorted(
        ((room, status_minutes(recent, room, day_start, now).get("empty", 0.0))
         for room in discretionary["room"]), key=lambda pair: -pair[1])[:8]
    if ranked and ranked[0][1] > 0:
        worst = ranked[0][1]
        bars = "".join(
            '<div style="display:flex;align-items:center;gap:9px;'
            'margin-bottom:4px;">'
            '<span style="flex:0 0 150px;font-size:.78rem;white-space:nowrap;'
            'overflow:hidden;text-overflow:ellipsis;">%s</span>'
            '<span style="flex:1 1 auto;height:13px;background:#1B2228;'
            'border-radius:3px;overflow:hidden;">'
            '<span style="display:block;height:13px;width:%.1f%%;'
            'background:#C05B45;border-radius:3px;"></span></span>'
            '<span style="flex:0 0 72px;text-align:right;font-size:.74rem;'
            'color:#8A949A;">%s</span></div>'
            % (room, 100.0 * minutes / worst, spell(minutes))
            for room, minutes in ranked)
        st.markdown(
            '<div style="font-size:1.1rem;font-weight:720;margin-bottom:2px;">'
            'Where that time goes</div>'
            '<div style="font-size:.74rem;color:#8A949A;margin-bottom:8px;">'
            'air-conditioned rooms, longest empty first, last %dh</div>%s'
            % (DETAIL_HOURS, bars), unsafe_allow_html=True)
        st.caption("Three or four rooms usually carry most of it. Those are"
                   " the ones worth a timer, a word with whoever uses them, or"
                   " a camera moved — rather than working evenly through"
                   " thirty.")

    # ---- a month of days ---------------------------------------------------
    st.divider()
    try:
        coverage = load_daily_coverage()
    except psycopg2.Error:
        coverage = {}
    st.markdown(
        '<div style="font-size:1.1rem;font-weight:720;margin-bottom:2px;">'
        'Day by day</div>'
        '<div style="font-size:.74rem;color:%s;margin-bottom:10px;">'
        'a square per day, darker where more air-conditioned room sat empty.'
        ' Flat grey means nothing was watching that day, which is not the same'
        ' as nothing happening.</div>%s'
        % (MUTED, day_calendar(month, discretionary["room"], now, coverage)),
        unsafe_allow_html=True)

    # ---- the week as a picture --------------------------------------------
    st.divider()
    try:
        watched, possible = load_coverage()
    except psycopg2.Error:
        watched, possible = 0.0, 1.0
    share = watched / possible if possible else 0.0
    if share < 0.9:
        st.warning(
            "**The last seven days were only watched for %s of %s hours"
            " (%d%%).** Everything below is drawn from recorded changes, and"
            " nothing is recorded while the loop is stopped \u2014 so a pale"
            " patch may mean the room was empty, or it may mean nobody was"
            " looking. The gaps are the nights and weekends, which is exactly"
            " where the money is."
            % (spell(watched * 60), int(possible), round(100 * share)))
    try:
        week = load_history()
    except psycopg2.Error:
        week = pd.DataFrame()
    if not week.empty:
        st.markdown(
            '<div style="font-size:1.1rem;font-weight:720;margin-bottom:2px;">'
            'When each room is used</div>'
            '<div style="font-size:.74rem;color:#8A949A;margin-bottom:8px;">'
            'each square is an hour of the day; darker means the room was in'
            ' use on more of the last seven days</div>', unsafe_allow_html=True)
        rows_html, advice = "", []
        for _, room in df.iterrows():
            share, days_seen = hour_pattern(week, room["room"], now)
            if days_seen == 0:
                continue
            rows_html += pattern_row(room["room"], share,
                                     INK[room["level"]]["fg"])
            if room["has_unit"] and room["alerts"]:
                hour = settles_at(share)
                if hour is not None and days_seen >= 3:
                    advice.append((room["room"], hour, days_seen))
        ticks = "".join('<span style="flex:1 1 0;text-align:center;">%s</span>'
                        % (("%02d" % h) if h % 3 == 0 else "")
                        for h in range(24))
        st.markdown(
            rows_html +
            '<div style="display:flex;align-items:center;gap:8px;'
            'margin-top:2px;"><span style="flex:0 0 140px;"></span>'
            '<span style="flex:1 1 auto;display:flex;font-size:.6rem;'
            'color:#7E888E;">%s</span></div>' % ticks,
            unsafe_allow_html=True)

        if advice:
            # The point of the picture. A room reliably empty after six does
            # not need an alert at all -- it needs a timer, and then it stops
            # being a problem instead of being reported as one every evening.
            lines = "".join(
                '<li style="margin-bottom:2px;"><b>%s</b> is reliably empty'
                ' after %02d:00 &mdash; a timer at %02d:15 would stop it being'
                ' reported at all <span style="color:#7E888E;">(%d days'
                ' seen)</span></li>' % (room, hour, hour, days)
                for room, hour, days in sorted(advice, key=lambda a: a[1]))
            st.markdown(
                '<div style="background:%s;border:1px solid %s;'
                'border-radius:11px;padding:12px 16px;margin-top:14px;">'
                '<div style="font-weight:680;color:%s;margin-bottom:5px;">'
                'Worth setting a timer for</div>'
                '<ul style="margin:0;padding-left:18px;font-size:.82rem;'
                'color:%s;">%s</ul></div>'
                % (GOOD_BG, GOOD_LINE, GOOD_FG, GOOD_FG, lines),
                unsafe_allow_html=True)
            st.caption("Reliably means used on fewer than one day in five"
                       " after that hour. A room used on two afternoons out of"
                       " seven gets no suggestion, because switching it off"
                       " would catch somebody sitting under it.")

    st.divider()
    st.markdown('<div style="font-size:1.1rem;font-weight:720;">When rooms'
                ' fill and empty</div>', unsafe_allow_html=True)
    st.caption("Built from the recorded changes, so it covers only the time"
               " the loop was actually running.")
    try:
        history = load_history()
    except psycopg2.Error as e:
        st.error("Could not load history (%s)." % type(e).__name__)
        return
    if history.empty:
        st.info("No history yet.")
        return
    history = history[history["room"].isin(set(df["room"]))]
    busy_only = history[history["status"] == "occupied"].copy()
    history = busy_only
    history["day"] = to_local(history["timestamp"]).dt.date
    day = st.selectbox("Day", sorted(history["day"].unique(), reverse=True))
    chosen = history[history["day"] == day]
    summary = chosen.groupby("room").agg(
        first_seen=("timestamp", "min"), last_seen=("timestamp", "max"),
        most_at_once=("people", "max")).reset_index()
    for column in ("first_seen", "last_seen"):
        summary[column] = to_local(summary[column]).dt.strftime("%H:%M")
    st.dataframe(summary.rename(columns={
        "room": "Room", "first_seen": "First seen", "last_seen": "Last seen",
        "most_at_once": "Most at once"}), hide_index=True,
        use_container_width=True)
    st.caption("First and last seen are when people were detected, not when"
               " the building opened: a room nobody entered before 11am"
               " reports 11am.")


# --------------------------------------------------------------------------
# One job on screen at all times, everything else behind a chooser.
#
# Written for three campuses and a hundred and fifty rooms rather than for the
# thirty there are today. A single scrolling page works at thirty and stops
# working somewhere around sixty: the action list gets pushed up out of sight
# by the sheer length of everything under it, which is exactly backwards.
#
# So the header and the walking list are always rendered, and the rest -- the
# room board, one room close up, the stills, the figures and history -- are
# views you pick. Nothing that matters is ever more than one screen away, and
# adding a campus adds an entry to a dropdown rather than another page length.

# ---- where we are: the address says which campus and which theme ----------
#
# Both live in the query string rather than only in the session, because the
# welcome page and the room chips are links, and a link that dropped the
# theme would turn the page white halfway through somebody's evening.
#
# Painted before anything is read: on 12 Nov a light-theme page sat black
# and empty for the seconds the data took ("ajeeb sa loading"), because the
# palette only arrived with the page. Now the palette and a small loading
# line come first, and the line goes once the rooms are in.
# Light by default since 17 Nov (Shamroze: Envoy's look, "pyara sa
# khoobsurat sa"); ?theme=dark keeps the dark page.
mode = st.query_params.get("theme", DEFAULT_THEME)
mode = mode if mode in THEMES else DEFAULT_THEME
# The page's own choice, kept for the links: the Management Preview
# (27 Nov night, the mock-ups' dark navy screen) is always drawn dark, and
# leaving it by a link goes back to the theme the reader had.
CHOSEN_MODE = mode
if "Management Preview" in (st.session_state.get("view"),
                            st.query_params.get("view")):
    mode = "dark" if "dark" in THEMES else mode
use_theme(mode)
st.markdown(app_chrome(mode), unsafe_allow_html=True)

try:
    rooms = load_rooms_config()
    latest, recent, last_beat, beats = load_state()
except FileNotFoundError:
    _BOOT.empty()
    st.error("rooms.yaml not found. Run this from the project folder.")
    st.stop()
except psycopg2.Error as e:
    if getattr(e, "pgcode", None) == "42501" and USING_APP_CREDENTIAL:
        st.error(
            "This is connecting as the camera machine, which is not allowed to"
            " read room data — it can see the timestamp column and nothing"
            " else, so that a machine in a corridor cupboard cannot answer who"
            " was in which room.\n\nAdd the read-only role from"
            " sql/02_roles.sql to .env as `DASHBOARD_DATABASE_URL`. Do not"
            " widen the camera machine's grants to make this page work.")
    else:
        st.error("Database unreachable (%s).\n\n%s%s\n\nWhat the database"
                 " said, with its address and the user hidden:\n\n`%s`"
                 % (type(e).__name__, why_unreachable(e),
                    connection_hint(DATABASE_URL),
                    masked_text(e, DATABASE_URL).replace("`", "'")))
    _BOOT.empty()
    st.stop()

now = pd.Timestamp.now(tz="UTC")
everything = rooms.merge(latest, on="room", how="left")
everything["status"] = everything["status"].fillna("unknown")
everything["private_now"] = [
    private_now(spec, pd.Timestamp.now(tz=PKT))
    for spec in everything.get("private_hours",
                               pd.Series([""] * len(everything)))]

campuses = sorted(everything["campus"].unique())
campus = st.query_params.get("campus")
if campus not in campuses:
    campus = None
LINK_BASE.clear()
# The theme rides on every link, light or dark, so no view falls back to
# the other one ("or 'dark'" in the views predates light being the default).
LINK_BASE.update({"campus": campus, "theme": CHOSEN_MODE,
                  # the entry ticket rides on every link (see guard)
                  "k": current_ticket()})

hours = load_hours()
assumptions = load_assumptions()
beat_age = minutes_since(last_beat, now)
healthy = beat_age is not None and beat_age <= STALE_AFTER_MINUTES
live_text = (("live · reported %s ago" % spell(beat_age)) if healthy
             else ("silent for %s" % spell(beat_age)) if beat_age is not None
             else "never reported")
when = "%s · %s" % (now.tz_convert(PKT).strftime("%A %d %B"),
                         overview.clock(now))

# Every room graded once, on every campus: the welcome page needs both, and
# grading is the same arithmetic the alerts use, so no page can disagree with
# them about which rooms want a walk.
# recent split by room once (3 Dec): each room's run and strip were found
# by scanning every room's rows, twice a room, about a second a page
_RECENT_BY_ROOM = {r: g for r, g in recent.groupby("room", sort=False)}
_NO_ROWS = recent.iloc[0:0]
everything["occupied_since"] = everything["room"].apply(
    lambda r: run_started(_RECENT_BY_ROOM.get(r, _NO_ROWS), r, now))
everything["unit_off_since"] = everything["room"].apply(
    lambda r: unit_off_started(_RECENT_BY_ROOM.get(r, _NO_ROWS), r))
come_back.use(cached_come_back(int(time.time() // 1800)),
              now.tz_convert(PKT).strftime("%Y-%m-%d"))
graded = everything.apply(lambda r: grade(r, now, hours), axis=1)
everything["level"] = [g[0] for g in graded]
everything["headline"] = [g[1] for g in graded]
everything["sub"] = [g[2] for g in graded]
everything["age"] = everything["timestamp"].apply(
    lambda t: "never" if minutes_since(t, now) is None
    else "%s ago" % spell(minutes_since(t, now)))
everything["slots"] = everything["room"].apply(
    lambda r: slot_states(_RECENT_BY_ROOM.get(r, _NO_ROWS), r, now))
everything = everything.sort_values(
    by=["level", "room"],
    key=lambda c: c.map(RANK) if c.name == "level" else c)


def stake_caveat(rooms_in_figure):
    """What the money figure is resting on, in one line.

    The figure is empty room-hours multiplied by an assumed 1.2 kW and the
    off-peak rate. The empty hours are measured. Everything else is not: it
    assumes every one of these rooms had its unit running for every empty
    minute, and for a room whose unit nobody has calibrated that is an
    assumption, not a reading. With one unit measured out of forty-one, the
    figure is almost entirely assumption -- which is fine for an upper bound
    and dishonest as a headline, so the page says which it is and how far
    the assumption reaches.
    """
    import campus_view

    known = campus_view.calibrated_counts()
    unread = sum(1 for r in rooms_in_figure if not known.get(r))
    total = len(list(rooms_in_figure))
    if not total:
        return "nothing to count"
    if unread:
        return ("working hours · upper bound · %d of %d units unread,"
                " assumed running" % (unread, total))
    return "working hours · upper bound, not a bill"


# A month of rows and two days of beats, read once a run and only by the
# pages that use them -- the front door, Overview and Numbers (3 Dec: every
# tab read them, about 1.3 s, the 3D and Today included).
_ONCE = {}


def month_rows():
    """load_history(), or an empty frame when the database is away."""
    if "month" not in _ONCE:
        try:
            _ONCE["month"] = load_history()
        except psycopg2.Error:
            _ONCE["month"] = pd.DataFrame()
    return _ONCE["month"]


def beats_two_days():
    """load_beats_since(50), or None when the database is away."""
    if "beats" not in _ONCE:
        try:
            _ONCE["beats"] = load_beats_since(50)
        except psycopg2.Error:
            _ONCE["beats"] = None
    return _ONCE["beats"]


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=4)
def cached_events_past(start_iso, end_iso):
    """load_events_between over a finished stretch: six hours."""
    return load_events_between(pd.Timestamp(start_iso), pd.Timestamp(end_iso))


def two_days_events():
    """Every change since yesterday's local midnight, with each room's state
    then -- all the front pages' campus summary reads (yesterday and today).
    3 Dec: it was given the whole month, and walked each room's 28 days for
    each of the two days: 1.3-3.9 s of the front door, Today, Overview and
    Monitor. Yesterday is kept six hours; today is the five-minute window
    the other pages read (load_events_between); the rows both carry -- the
    state at midnight -- are taken once."""
    if "two_days" not in _ONCE:
        mid = now.tz_convert(PKT).normalize().tz_convert("UTC")
        try:
            past = cached_events_past((mid - pd.Timedelta(days=1)).isoformat(),
                                      mid.isoformat())
            today = load_events_between(mid, _to_5min(now).tz_convert("UTC"))
            both = pd.concat([p for p in (past, today) if len(p)] or
                             [past], ignore_index=True)
            _ONCE["two_days"] = both.drop_duplicates().sort_values(
                ["room", "timestamp"], kind="stable").reset_index(drop=True)
        except psycopg2.Error:
            _ONCE["two_days"] = recent
    return _ONCE["two_days"]


def front_figures(name):
    """One campus, as the welcome card and the overview tell it. Worked out
    once a run (20 Dec: the chat's tiles asked again for what the page had
    just drawn -- 2.5 s a campus, on every page, chat open or not)."""
    key = ("front_figures", name)
    if key not in _ONCE:
        # and kept a minute across runs, keyed by the loop's last beat: a
        # tab change within the minute (the chat's tiles on every tab) no
        # longer works the campus out again
        beat = str(last_beat) if last_beat is not None else ""
        try:
            _ONCE[key] = _front_figures_cached(
                name, beat, now.floor("min").isoformat(), bool(healthy))
        except Exception:                                   # noqa: BLE001
            _ONCE[key] = _front_figures(name)
    return _ONCE[key]


@st.cache_data(ttl=120, show_spinner=False, max_entries=16)
def _front_figures_cached(name, beat, minute, live):
    return _front_figures(name)


def _front_figures(name):
    here = everything[everything["campus"] == name]
    events = two_days_events()
    events = events if len(events) else recent
    # 3 Dec: the same figure as Today's and the Monday mail's -- the AC a
    # camera saw running in an empty room, today so far (the AC ledger's
    # seen waste). It was a third formula: every empty room with a unit
    # taken to be cooling, a unit nobody reads included.
    stake, note = 0.0, "AC a camera saw running, nobody in · today so far"
    try:
        import energy_rooms as er
        local = now.tz_convert(PKT)

        def _iso(t):
            return pd.Timestamp(t).tz_convert("UTC").isoformat()
        stake = er.totals(cached_ledger(_iso(local.normalize()),
                                        _iso(_to_5min(local)), name)
                          ).get("seen_waste_rs", 0.0)
    except Exception:                                       # noqa: BLE001
        note = "not worked out just now"
    return overview.campus_summary(
        name, here, events, beats_two_days(), now, stake=stake,
        stake_note=note, live=healthy)


def attendance_stamp():
    """The attendance export's files and their times: what a cached summary
    is keyed by -- it changes twice a day, not every five minutes."""
    import glob as _glob
    import attendance
    return tuple((f, os.path.getmtime(f)) for f in sorted(
        _glob.glob(os.path.join(attendance.FOLDER, "*.csv"))))


@st.cache_data(ttl=12 * 3600, show_spinner=False, max_entries=4)
def cached_summary(stamp, prefix):
    """attendance.summary(prefix), worked out again only when the export's
    files change (1 Dec audit: 16 s for both campuses, and the front door
    and Today redid it every five minutes -- a 30 s Today)."""
    import attendance
    return attendance.summary(prefix)


@st.cache_data(ttl=300, show_spinner=False)
def cached_presence(bucket, day):
    """{campus name: productivity_view.present_now(...)} -- the staff in by
    the attendance machines, workforce apart and by department, for the
    front door (28 Nov, Shamroze: "kaun se department mein kitne log office
    mein maujood hain"). Counts only. The laptop reads its own export; the
    hosted page the rows the laptop sent (progress_days "_attendance" and
    "_attendance_141"). {} when there are none; never raises."""
    import json as _json
    import productivity_view as prv
    import progress_data

    # 17 Dec (Shamroze: on the front door, who came in today, by team): the
    # machines' export ended 2 Dec, so the faces the cameras named today
    # stand in (productivity_view.seen_today) -- counts only, teams under
    # three folded, so shown in the energy edition too, where the machines'
    # line stays out
    def machines(rows, roster=None):
        return None if ENERGY_ONLY else prv.present_now(rows, day, roster)
    # the bucket's clock (PKT, "YYYY-MM-DD HH:MM"): who was seen inside
    # lately, for the IN / OUT card (17 Dec)
    try:
        hh, mm = str(bucket)[-5:].split(":")
        now_min = int(hh) * 60 + int(mm)
    except ValueError:
        now_min = None
    try:
        if os.path.exists(progress_data.CONFIG):
            import attendance
            import desks_data
            roster = {attendance.code(r["employee_id"]): r
                      for r in desks_data.load_roster()}
            stamp = attendance_stamp()
            marks = prv.face_marks([day])
            # 17 Dec: the turnstiles' faces (people leaving) -- IN / OUT
            gate = prv.gate_marks([day])
            out = {}
            for name, prefix in (("140-H", "140-H"), ("141-C/D", "141")):
                rows = cached_summary(stamp, prefix)
                out[name] = (machines(rows, roster)
                             or prv.seen_today(rows, marks, day, roster,
                                               gate, now_min))
            return out
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
        try:
            cur = conn.cursor()
            cur.execute("SELECT code, payload FROM progress_days WHERE day ="
                        " (SELECT max(day) FROM progress_days WHERE code NOT"
                        " IN ('_twin_live', '_ac_view', '_gate')) AND code IN"
                        " ('_attendance', '_attendance_141')")
            got = dict(cur.fetchall())
            cur.close()
        finally:
            conn.close()
        out = {}
        for name, code in (("140-H", "_attendance"),
                           ("141-C/D", "_attendance_141")):
            p = got.get(code)
            if isinstance(p, str):
                p = _json.loads(p)
            rows = (p or {}).get("rows")
            out[name] = (machines(rows)
                         or prv.seen_today(rows, (p or {}).get("faces"), day,
                                           gate=(p or {}).get("gate"),
                                           now_min=now_min))
        return out
    except Exception:                                       # noqa: BLE001
        return {}


@st.cache_data(ttl=60, show_spinner=False)
def cached_gate(minute, day):
    """{campus: gate_count.totals(...)} today, from the loop's "_gate" row
    (21 Dec: everybody over each turnstile's line, no names). {} without."""
    import json as _json
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
        try:
            cur = conn.cursor()
            cur.execute("SELECT payload FROM progress_days WHERE code ="
                        " '_gate' AND day = %s", (day,))
            one = cur.fetchone()
            cur.close()
        finally:
            conn.close()
    except psycopg2.Error:
        return {}
    if not one:
        return {}
    p = one[0] if isinstance(one[0], dict) else _json.loads(one[0])
    return p.get("campus") or {}


def with_gate(presence, pk):
    """The front door's presence with each campus's gate count on it. A
    campus with a gate and no faces yet still gets its card."""
    try:
        gate = cached_gate(int(time.time() // 60), pk.strftime("%Y-%m-%d"))
    except Exception:                                       # noqa: BLE001
        gate = {}
    out = dict(presence or {})
    for name, g in gate.items():
        p = dict(out.get(name) or {})
        if p.get("how") == "faces" or not p:
            p.setdefault("how", "faces")
            p.setdefault("left", 0)
            p["gate_line"] = g
            out[name] = p
        else:
            out[name] = dict(p, gate_line=g)
    return out


@st.cache_data(ttl=3600, show_spinner=False)
def cached_dept_hours(bucket, what="hours"):
    """{campus name: today_view.dept_hours(...)} -- when each department's
    office staff come and go, for planning maintenance (1 Dec, Shamroze).
    what="weekdays": today_view.dept_weekdays instead -- each department's
    share in on each weekday (3 Dec, Envoy's attendance analytics).
    what="arrivals": today_view.arrivals -- the front door's "who comes
    when", workforce groups too (17 Dec night; teams' clock times only, so
    in the energy edition as well, as the front door's In / Out is).
    The laptop reads its export; the hosted page the rows the laptop sent.
    {} without them; never raises. Clock times, counts and shares only."""
    import json as _json
    import productivity_view as prv
    import progress_data
    import today_view
    fn = {"weekdays": today_view.dept_weekdays,
          "arrivals": today_view.arrivals}.get(what, today_view.dept_hours)
    if ENERGY_ONLY and what != "arrivals":
        return {}                     # the energy edition: no people as such
    try:
        if os.path.exists(progress_data.CONFIG):
            import attendance
            import desks_data
            roster = {attendance.code(r["employee_id"]): r
                      for r in desks_data.load_roster()}
            stamp = attendance_stamp()
            return {name: fn(cached_summary(stamp, prefix), roster,
                             prv.crew_group)
                    for name, prefix in (("140-H", "140-H"),
                                         ("141-C/D", "141"))}
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
        try:
            cur = conn.cursor()
            cur.execute("SELECT code, payload FROM progress_days WHERE day ="
                        " (SELECT max(day) FROM progress_days WHERE code NOT"
                        " IN ('_twin_live', '_ac_view', '_gate')) AND code IN"
                        " ('_attendance', '_attendance_141')")
            got = dict(cur.fetchall())
            cur.close()
        finally:
            conn.close()
        out = {}
        for name, code in (("140-H", "_attendance"),
                           ("141-C/D", "_attendance_141")):
            p = got.get(code)
            if isinstance(p, str):
                p = _json.loads(p)
            out[name] = fn((p or {}).get("rows"), None, prv.crew_group)
        return out
    except Exception:                                       # noqa: BLE001
        return {}


# The chat's helpers sit above the front door so its chat can use them
# too (16 Dec, Shamroze: the bot on the page with both campuses).
def bill_day(my_bills, a):
    """The day the bill under way started (14 Dec): the latest bill typed
    with its own dates, or worked out from the readings, says it
    (bill_entry.bill_day_from); else rooms.yaml's `bill_day`, else the 7th."""
    import bill_entry as be
    import energy_view as ev
    got = None
    if my_bills is not None and len(my_bills):
        try:
            got = be.bill_day_from(my_bills.to_dict("records"))
        except Exception:                                   # noqa: BLE001
            got = None
    return int(got or a.get("bill_day", ev.BILL_DAY) or ev.BILL_DAY)


def bill_check(ds, bills, mine):
    """Our reckoning against the latest bill (14 Dec, Shamroze: "apna
    estimate jo tumne lagaya tha, actual bill wo bhi likh dena ... today so
    far me"): for each meter's latest bill, the units its own readings add
    up to over the bill's dates (an unread day at the readings' mean, as
    guess_period does) beside the bill's units, and the rupees at the
    bill's own rate. None where the readings cover under 80% of the days."""
    if bills is None or not len(bills) or ds is None or not len(ds):
        return None
    out = []
    for code in mine["code"]:
        b = bills[bills["meter"] == code]
        if not len(b) or code not in ds:
            continue
        b = b.sort_values("period_end").iloc[-1]
        s, e = pd.Timestamp(b["period_start"]), pd.Timestamp(b["period_end"])
        win = ds[(ds["day"] >= s) & (ds["day"] <= e)][code].dropna()
        n = (e - s).days + 1
        if len(win) < 0.8 * n:
            continue
        est = float(win.sum()) + (n - len(win)) * float(win.mean())
        units, rs = float(b["units"]), float(b["amount_rs"] or 0)
        out.append({"meter": code, "start": s, "end": e, "bill_units": units,
                    "bill_rs": rs, "est_units": est,
                    "est_rs": est * rs / units if units else None})
    return out or None


def today_power(df, now, where=None):
    """today_view.power's figures for this campus's meters (where: the
    campus df is of, when not this page's -- the chat on 141-C/D asks for
    140-H's meters): the last whole
    day of readings (units, solar), the AC ledger that day per meter, this
    bill so far / expected, and the bills of the same month a year and two
    years before, beside the last bill. None where the campus has no meter
    (141-C/D) or no readings."""
    import energy_view as ev
    import today_view
    meters, readings, bills = load_meters()
    codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
    mine = meters[meters["code"].isin(codes)] if len(meters) else meters
    if not len(mine):
        return None
    order = [(c, METER_NAMES.get(c, (lab,))[0])
             for c, lab in zip(mine["code"], mine["label"])]
    a = load_assumptions()
    solar = load_solar()
    ds = ev.day_series(readings[readings["meter"].isin(codes)], mine, solar)
    last = ev.last_full_day(ds, list(mine["code"])) if len(ds) else None
    day = None
    sun = None
    ac = None
    if last is not None:
        d0 = pd.Timestamp(last["day"])
        day = (d0.strftime("%a %d %b"),
               {c: float(last[c]) for c, _ in order
                if pd.notna(last.get(c))})
        if last.get("solar") is not None and pd.notna(last.get("solar")):
            sun = float(last["solar"])
        # the AC ledger over the same stretch as the meters' units -- the
        # reading before to the day's reading (evening to evening), not the
        # calendar day -- per meter (the rooms' meter in rooms.yaml)
        try:
            r = readings[readings["meter"].isin(codes)].dropna(
                subset=["reading"]).sort_values("taken")
            when = r["taken"].dt.tz_convert(PKT)
            ends = when[when.dt.date == d0.date()]
            t1 = ends.max()
            t0 = when[when < ends.min() - pd.Timedelta(hours=6)].max()
            if pd.isna(t0) or pd.isna(t1):
                raise ValueError("no stretch")
            rows = cached_ledger_past(_to_5min(t0).tz_convert("UTC").isoformat(),
                                      _to_5min(t1).tz_convert("UTC").isoformat(),
                                      where or campus)
            meter_of = dict(zip(df["room"], df["meter"]))
            ac = {}
            # only what a camera measured: the assumed units' rated-kW guess
            # came out above the whole meter on the first floor (1 Dec, 176
            # kWh against 150 units) -- never shown beside a meter's count
            for r in rows or []:
                m = meter_of.get(r["room"])
                if m in codes and r.get("measured_kwh", 0) > 0:
                    k, u, n = ac.get(m, (0.0, 0, 0))
                    ac[m] = (k + r["measured_kwh"],
                             u + int(r.get("read") or 0), n + 1)
        except Exception:                                   # noqa: BLE001
            ac = None
    my_bills = bills[bills["meter"].isin(codes)] if len(bills) else None
    cyc = ev.cycle_estimate(ds, mine, my_bills, now, bill_day(my_bills, a)) \
        if len(ds) else None
    months = []
    if my_bills is not None and len(my_bills):
        mb = ev.month_bills(my_bills, mine)
        mb = mb[~mb["impossible"]]
        # the month a bill is for: its middle (14 Dec: a 14 Nov-13 Dec bill,
        # its dates worked out from the readings, is November's, not Dec's)
        s0, e0 = pd.to_datetime(mb["period_start"]), pd.to_datetime(mb["period_end"])
        mb = mb.assign(m=(s0 + (e0 - s0) / 2).dt.to_period("M"))
        per = {p: dict(zip(g["meter"], g["units"].astype(float)))
               for p, g in mb.groupby("m")}
        # the bill under way is mostly the month it starts in (the 7th to the
        # 7th): November's usage is the November of other years
        here = (cyc["start"] + pd.Timedelta(days=15)) if cyc else \
            now.tz_convert(PKT).tz_localize(None)
        month = pd.Timestamp(here).to_period("M")
        latest = max(per) if per else None
        if latest is not None and latest != month:
            months.append(("Last bill, %s" % latest.strftime("%b %Y"),
                           per[latest]))
        for back in (12, 24):
            p = month - back
            if p in per:
                months.append((p.strftime("%b %Y"), per[p]))
    out = today_view.power(order, day, cyc, months, ac, sun)
    if out:
        try:
            out["bill_check"] = bill_check(ds, my_bills, mine)
        except Exception:                                   # noqa: BLE001
            out["bill_check"] = None
    return out


def chat_context(df, now):
    """What the corner chat (chatbot.py, 7 Dec) answers from: the page's
    own figures -- today_power and the bills for the bills, live_ac + the
    AC ledger for the ACs, gensets.yaml and the bills for the unit prices,
    cached_dept_hours for the teams -- and the readings form's own save
    (write_reading) and checks. Each answer is read when asked.

    The meters are every campus's (Shamroze, 7 Dec: "kahin se b open kro
    reading mange"): on 141-C/D's page the chat still takes 140-H's
    readings and shows its bills."""
    import chatbot
    import energy_view as ev
    local = pd.Timestamp.now(tz=PKT).floor("min").to_pydatetime()
    try:
        meters, readings, bills_df = load_meters()
    except psycopg2.Error:
        meters, readings, bills_df = (pd.DataFrame(), pd.DataFrame(),
                                      pd.DataFrame())
    where = {}                         # meter -> the campus it feeds
    if "meter" in everything.columns:
        for m, cp in zip(everything["meter"], everything["campus"]):
            if m == m and m is not None:
                where.setdefault(m, cp)
    mine = meters[meters["code"].isin(set(where))] if len(meters) else meters
    # the meters by their label only -- never the serial METER_NAMES holds
    order = []
    for c, lab in zip(mine.get("code", []), mine.get("label", [])):
        name = METER_NAMES.get(c, (lab,))[0]
        if where.get(c) != campus:
            name = "%s (%s)" % (name, where.get(c))
        order.append((c, name))
    homes = sorted(set(where.get(c) for c, _ in order))
    home = campus if campus in homes else (homes[0] if homes else campus)
    home_df = everything[everything["campus"] == home]

    def months():
        if not len(bills_df) or not len(mine):
            return []
        b = ev.month_bills(bills_df[bills_df["meter"].isin(set(where))],
                           mine)
        rows = []
        for _, r in b.iterrows():
            end = pd.Timestamp(r["period_end"])
            # a bill's month is its middle (07 Nov - 06 Dec is November's)
            mid = pd.Timestamp(r["period_start"]) + (
                end - pd.Timestamp(r["period_start"])) / 2
            rows.append({"month": mid.strftime("%Y-%m"), "meter": r["meter"],
                         "units": float(r["units"] or 0),
                         "rs": float(r.get("amount_rs") or 0),
                         "end": end.date(), "bad": bool(r["impossible"])})
        return chatbot.bill_months(rows)

    def bills():
        p = today_power(home_df, now, where=home)
        head = ["Electricity at %s." % home] if home != campus else []
        return head + chatbot.bill_history(months(), len(order),
                                           (p or {}).get("pace"))

    def bill_meters():
        return chatbot.bills_lines(today_power(home_df, now, where=home))

    def prices():
        import yaml as _yaml
        ms = [m for m in months() if not m["bad"]
              and len(m["meters"]) >= len(order)][-3:]
        units = sum(m["units"] for m in ms)
        rate = sum(m["rs"] for m in ms) / units if units else None
        span = ("the last %d bills (%s to %s)" % (len(ms), ms[0]["label"],
                                                   ms[-1]["label"])
                if ms else "")
        try:
            with open("gensets.yaml", encoding="utf-8") as fh:
                cfg = _yaml.safe_load(fh) or {}
        except OSError:
            cfg = {}
        sun = None
        try:
            sol = load_solar()
            if len(sol) and ms and ms[-1].get("end"):
                keep = ~sol["note"].map(ev.month_row) \
                    if "note" in sol.columns else True
                t = pd.to_datetime(sol["taken"], utc=True).dt.tz_convert(PKT)
                after = t.dt.date > ms[-1]["end"]
                sun = float(sol.loc[keep & after, "kwh"].astype(float).sum())
        except Exception:                                   # noqa: BLE001
            sun = None
        since = ("Since the last bill closed (%s)" % ms[-1]["end"].strftime(
            "%d %b").lstrip("0")) if ms and ms[-1].get("end") else ""
        return chatbot.price_lines(rate, span, cfg, sun, since)

    def ac():
        import campus_view
        import energy_rooms as er
        import live_ac
        t0 = pd.Timestamp(local).normalize()
        today = er.totals(cached_ledger(
            t0.tz_convert("UTC").isoformat(),
            _to_5min(pd.Timestamp(local)).tz_convert("UTC").isoformat(),
            campus))
        return ["AC at %s." % (campus or "both campuses")] + chatbot.ac_lines(
            live_ac.rows(df, campus_view.calibrated_counts()), today) + [
            "[Every running AC, both campuses](%s)" % overview.link(
                dict(LINK_BASE, campus=None), only="ac")]

    def hours():
        dh = cached_dept_hours(pd.Timestamp(local).strftime("%Y-%m-%d %H"))
        if campus is not None:
            return chatbot.hours_lines(dh.get(campus), campus)
        # the front door (16 Dec): each campus in turn
        out = []
        for c in campuses:
            out += chatbot.hours_lines(dh.get(c), c)
        return out

    def usual(code):
        try:
            est = ev.month_estimate(readings, mine, (67.0, 81.0))
            return (est["meters"] if est else {}).get(code)
        except Exception:                                   # noqa: BLE001
            return None

    def save(code, value, at):
        try:
            write_reading(code, at, value, None, None, None)
        except psycopg2.Error as e:
            if getattr(e, "pgcode", None) == "42501":
                raise PermissionError("read-only") from None
            raise
        load_meters.clear()

    def saving():
        # 17 Dec: the bills before and after EnergyCam's alerts, and the
        # cameras' own before and after
        import campus_bills as cbl
        return cbl.before_after_chat(cbl.before_after(cbl.load()),
                                     proof_line(None))

    def mdi():
        # 17 Dec: the half hour when the read ACs run together, per meter
        import campus_bills as cbl
        import mdi_watch
        s = cbl.summary(cbl.load())
        return mdi_watch.chat_lines(cached_mdi(local.date().isoformat()),
                                    (s or {}).get("meters"))

    def ideas():
        # 17 Dec evening: ways to save -- 26 C, 141 solar, MDI over
        # sanction, meters billed for nothing (save_ideas.py)
        import campus_bills as cbl
        import karachi_heat
        import save_ideas
        try:
            made = ev.solar_months(load_solar(400))
        except Exception:                                   # noqa: BLE001
            made = None
        return save_ideas.lines(cbl.load(), karachi_heat.load(), made)

    # 17 Dec night, the ideas Shamroze put in the chat (emergency.py): the
    # headcount, the closing checklist, before the peak, last night's AC --
    # both campuses from any page
    def _live_all():
        import campus_view
        import live_ac
        return live_ac.rows(everything, campus_view.calibrated_counts())

    def headcount():
        import emergency
        at = None if last_beat is None or pd.isna(last_beat) else last_beat
        return emergency.chat_lines(emergency.headcount(emergency_rows()),
                                    at, now, healthy) + [
            "[Open the emergency headcount](%s)" % overview.link(
                dict(LINK_BASE, campus=None), only="emergency")]

    def closing():
        import emergency
        return emergency.closing_lines(emergency.headcount(emergency_rows()),
                                       _live_all(), local)

    def empties():
        # 22 Dec: when each room, floor and department empties for the day
        import closing_time
        import floors_view
        out = []
        for c in ([campus] if campus is not None else campuses):
            got, live, minute, _ = emptying(
                everything[everything["campus"] == c], now, c)
            out += closing_time.chat_lines(got, c, live, minute,
                                           floors_view.on_floor)
        return out

    def before_peak():
        import emergency
        return emergency.before_peak_lines(_live_all(), emergency.setup(),
                                           local)

    def last_night():
        import emergency
        a = load_assumptions()
        start, end = emergency.last_night_window(local, a)
        t0 = pd.Timestamp(start).tz_localize(PKT) if pd.Timestamp(
            start).tzinfo is None else pd.Timestamp(start)
        t1 = pd.Timestamp(end).tz_localize(PKT) if pd.Timestamp(
            end).tzinfo is None else pd.Timestamp(end)
        rows = cached_ledger(t0.tz_convert("UTC").isoformat(),
                             _to_5min(t1).tz_convert("UTC").isoformat(), None)
        return emergency.night_lines(rows, start, end)

    def tank():
        # the water tank (9 Dec): tank/latest.json, this laptop only
        import water_tank
        return water_tank.chat_lines(water_tank.card(
            local.replace(tzinfo=None)))

    # 17 Dec evening: the help, A to Z (chat_help.py) -- KE's peak window
    # from rooms.yaml, and links to this page's own tabs (140-H's from the
    # front door, which has no campus)
    import analysis_view as av
    shown = globals().get("VIEWS")
    base = dict(LINK_BASE, campus=LINK_BASE.get("campus") or "140-H")
    help_info = {
        "peak": av.peak_window(load_assumptions()),
        "links": {v: overview.link(base, view=v)
                  for v in ("Today", "Energy", "Rooms", "Savings & peak",
                            "3D", "AI Facility Manager")
                  if shown is None or v in shown}}

    # 20 Dec (Shamroze: "chezen bot me easy kro"): a room by its name, the
    # day in a few lines, and the cameras not answering -- every campus's
    rooms_all = everything[~everything["zone"].fillna("").isin(
        ("Outside", "Outside & plant"))] \
        if "zone" in everything.columns else everything

    def _val(r, k):
        v = r.get(k)
        return None if v is None or (isinstance(v, float) and v != v) else v

    def room(name):
        hit = rooms_all[rooms_all["room"] == name]
        if not len(hit):
            return ["I do not know that room."]
        r = hit.iloc[0]
        d = {k: _val(r, k) for k in ("room", "campus", "status", "people",
                                     "ac_state", "ac_units_on")}
        d["has_unit"] = bool(_val(r, "has_unit"))
        units = _val(r, "ac_count")
        try:
            d["units"] = int(units) if units is not None else None
        except (TypeError, ValueError):
            d["units"] = None
        d["private"] = bool(_val(r, "private_now"))
        import closing_time
        return chatbot.room_lines(d, closing_time.room_line(
            cached_come_back(int(time.time() // 1800)), name,
            pd.Timestamp(local).strftime("%Y-%m-%d")))

    def today():
        snap = chat_snapshot(df)
        unread = int((df["status"].fillna("unknown") == "unknown").sum()) \
            if "status" in df.columns else None
        return ["Today at %s." % (campus or "both campuses")] + \
            chatbot.today_lines(snap, chat_nudge(), unread)

    def cameras():
        rows = rooms_all[rooms_all["status"].fillna("unknown") == "unknown"] \
            if "status" in rooms_all.columns else rooms_all.iloc[0:0]
        rec = rows["recorder"] if "recorder" in rows.columns else \
            [None] * len(rows)
        return chatbot.camera_lines(list(zip(rows["room"], rec)))

    return {"meters": order, "now": local, "hours_ok": not ENERGY_ONLY,
            "help_info": help_info,
            "room_names": list(rooms_all["room"]), "room": room,
            "today": today, "cameras": cameras,
            "bills": bills, "bill_meters": bill_meters, "ac": ac,
            "hours": hours, "prices": prices, "empties": empties,
            "tank": tank, "saving": saving, "mdi": mdi, "ideas": ideas,
            "headcount": headcount, "closing": closing,
            "before_peak": before_peak, "last_night": last_night,
            "last": lambda c: ev.last_reading(readings, c),
            "check": lambda c, v, at: chatbot.check_reading(
                readings, c, v, at, usual(c)),
            "save": save}


def chat_nudge():
    """The greeting's reminder when today's readings are not all in."""
    import energy_view as ev
    try:
        meters, readings, _ = load_meters()
    except psycopg2.Error:
        return None
    codes = set(everything["meter"].dropna()) \
        if "meter" in everything.columns else set()
    mine = [c for c in meters["code"] if c in codes] if len(meters) else []
    if not mine:
        return None
    today = pd.Timestamp.now(tz=PKT).date()
    done = sum(1 for c in mine if (lambda v: v is not None and v[1].tz_convert(
        PKT).date() == today)(ev.last_reading(readings, c)))
    if done >= len(mine):
        return None
    return "\U0001F4DD Readings due today (%d/%d)." % (done, len(mine))


def chat_snapshot(frame):
    """NEXA's tiles (16 Dec): this campus's rooms as the last pass left
    them -- the same rooms the floor view draws (no street or plant)."""
    import floors_view
    rows = frame[~frame["zone"].fillna("").isin(floors_view.OUTSIDE)] \
        if "zone" in frame.columns else frame
    status = rows["status"].fillna("")
    occupied = status == "occupied"
    people = pd.to_numeric(rows.loc[occupied, "people"], errors="coerce")
    unit = rows["has_unit"].fillna(False).astype(bool) \
        if "has_unit" in rows.columns else False
    waste = rows[(status == "empty") & (rows["ac_state"] == "on") & unit]
    at = None
    if last_beat is not None and not pd.isna(last_beat):
        at = last_beat.tz_convert(PKT).strftime("%H:%M")
    snap = {"people": int(people.fillna(0).sum()),
            "occupied": int(occupied.sum()), "rooms": len(rows),
            "read": int((status != "unknown").sum()),
            "waste": sorted(waste["room"]), "at": at, "old": not healthy}
    # People and rooms in use as the welcome card and the campus page say
    # them (front_figures), so NEXA never gives a second figure (16 Dec: the
    # tiles said 117 where the front door said 147).
    try:
        names = [campus] if campus is not None else list(campuses)
        figs = [front_figures(n) for n in names]
        snap.update(people=sum(int(f["inside_now"]) for f in figs),
                    occupied=sum(int(f["rooms_busy"]) for f in figs),
                    rooms=sum(int(f["rooms_total"]) for f in figs))
    except Exception:                                       # noqa: BLE001
        pass
    return snap


def _front_chat():
    import chatbot
    try:
        nudge = chat_nudge()
    except Exception:                                       # noqa: BLE001
        nudge = None
    try:
        snap = chat_snapshot(everything)
    except Exception:                                       # noqa: BLE001
        snap = None
    chatbot.render(lambda: chat_context(everything, now),
                   hours_ok=not ENERGY_ONLY, nudge=nudge, snap=snap)


if campus is None:
    if st.query_params.get("only") == "actimes":
        # ---- one click from the front door: every room's AC timings -------
        show_ac_timings(mode, now.tz_convert(PKT).date())
        _BOOT.empty()
        st.stop()
    if st.query_params.get("only") == "seats":
        # ---- one click from the front door: desks and how full -----------
        show_seating(mode, now.tz_convert(PKT).date())
        _BOOT.empty()
        st.stop()
    if st.query_params.get("only") == "ac":
        # ---- 20 Dec: every running AC, both campuses ---------------------
        _BOOT.empty()
        guarded("AC on now", lambda: show_ac_now(mode))
        st.stop()
    if st.query_params.get("only") == "emergency":
        # ---- 17 Dec night: the emergency headcount, floor by floor -------
        _BOOT.empty()
        guarded("The emergency headcount", lambda: show_emergency(mode))
        st.stop()
    if st.query_params.get("only") == "ceo":
        # ---- 22 Dec: both campuses on one screen, for the CEO ------------
        guarded("The CEO's screen", lambda: show_ceo(mode))
        _BOOT.empty()
        st.stop()
    # ---- the front door: both campuses, each a way in --------------------
    # 17 Dec night: the emergency headcount first, one red tap
    st.markdown(emergency_button(mode), unsafe_allow_html=True)
    # st.markdown, not st.html: st.html sanitises every SVG away, which
    # took the charts, the strips and the company mark with it.
    _pk = now.tz_convert(PKT)
    st.markdown(overview.welcome([front_figures(c) for c in campuses], mode,
                                 wordmark(mode), live_text, healthy, when,
                                 dict(LINK_BASE, campus=None),
                                 presence=with_gate(cached_presence(
                                     _pk.strftime("%Y-%m-%d %H:")
                                     + "%02d" % (_pk.minute // 5 * 5),
                                     _pk.strftime("%Y-%m-%d")), _pk),
                                 # "|2": people an hour since 18 Dec (a
                                 # new key, not the hour's older figures)
                                 arrivals=cached_dept_hours(
                                     _pk.strftime("%Y-%m-%d %H") + "|2",
                                     "arrivals"),
                                 tagline=BRAND_LINES[
                                     _pk.dayofyear % len(BRAND_LINES)]),
                unsafe_allow_html=True)
    # Under the people and the campuses (Shamroze, 13 Nov).
    st.markdown(ac_timings_button(mode), unsafe_allow_html=True)
    # And the desks (13 Nov: the seating sheet against the cameras).
    st.markdown(seating_button(mode), unsafe_allow_html=True)
    # And the savings (18 Nov).
    st.markdown(savings_button(mode, campuses), unsafe_allow_html=True)
    # NEXA on the front door too, over both campuses (16 Dec, Shamroze:
    # "home page jahan dono campus show hore wahan b kaam krna chayye").
    guarded("The chat", _front_chat)
    _BOOT.empty()
    st.stop()

def _done():
    """A campus tab is drawn: its signature under it, the curtain lifted,
    the run ended (20 Dec, Shamroze: "Disrupt k chezen lao ... touch ae
    disrupt ka ... make it international")."""
    # 22 Dec (the strategy: "har page ke saath likha ho ke wo kitne % sahi
    # hai"): one quiet line, opened by a tap
    import trust_view
    guarded("How right it is", lambda: st.markdown(trust_view.fold(
        mode, trust_view.load(), campus), unsafe_allow_html=True))
    guarded("The footer", lambda: st.markdown(brand_footer(mode),
                                              unsafe_allow_html=True))
    _BOOT.empty()
    st.stop()


df = everything[everything["campus"] == campus].copy()
# A switch of campus keeps the tab that is open; One room is a room of this
# campus, so the other campus opens on its Overview.
# On the load a link opened, the tab is still in the address (?view=,
# taken below), not yet in the session.
_open_view = st.query_params.get("view") or st.session_state.get("view")
KEEP_VIEW = ({"view": _open_view}
             if _open_view and _open_view not in ("Overview", "One room")
             else {})
st.markdown(overview.campus_head({"name": campus}, campuses, mode,
                                 wordmark(mode), live_text, healthy, when,
                                 LINK_BASE, KEEP_VIEW), unsafe_allow_html=True)

@st.cache_data(ttl=120, show_spinner=False)
def cached_progress_cloud_days(bucket):
    """The days the office laptop has sent, newest first (at most 30)."""
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
    except psycopg2.Error:
        return []
    try:
        cur = conn.cursor()
        # (not the 3D's quick look: its row is no day of anybody's)
        cur.execute("SELECT DISTINCT day FROM progress_days"
                    " WHERE code NOT IN ('_twin_live', '_ac_view', '_gate')"
                    " ORDER BY day DESC LIMIT 30")
        days = [r[0].isoformat() for r in cur.fetchall()]
        cur.close()
    except psycopg2.Error:
        return []
    finally:
        conn.close()
    return days


@st.cache_data(ttl=120, show_spinner=False)
def cached_progress_cloud(bucket, day=None):
    """The numbers the office laptop sent (progress_days, sql/11) -- for
    the hosted page, which has none of its files: for `day`, or the latest
    day. None when there are none yet (or the table is not there)."""
    import progress_data
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                                connect_timeout=10)
    except psycopg2.Error:
        return None
    try:
        cur = conn.cursor()
        # updated_at too: a row the laptop stopped sending (a desk since
        # listed under an employee's code, 25 Nov: P13 twice) is older
        # than the day's last send, and from_payloads leaves it out -- the
        # laptop may not delete rows (its grant stays narrow).
        # (21 Dec: never the act-now pictures, "_ac_view" -- the Today tab
        # reads those, and they are the day's heaviest row)
        if day:
            cur.execute("SELECT code, payload, updated_at FROM progress_days"
                        " WHERE day = %s AND code NOT IN ('_ac_view',"
                        " '_closed_view')", (day,))
        else:
            cur.execute("SELECT code, payload, updated_at FROM progress_days"
                        " WHERE day = (SELECT max(day) FROM progress_days"
                        " WHERE code NOT IN ('_twin_live', '_ac_view', '_gate'))"
                        " AND code NOT IN ('_ac_view', '_closed_view')")
        rows = cur.fetchall()
        cur.close()
    except psycopg2.Error:
        return None
    finally:
        conn.close()
    return progress_data.from_payloads(rows) if rows else None


@st.cache_data(ttl=300, show_spinner=False)
def cached_progress(today, stamp, bucket, hours):
    """progress.yaml and every desk's last five working days. `stamp` (the
    file's time) and `bucket` (five minutes) only key the cache."""
    import progress_data
    cfg = progress_data.load()
    # The loop's own board of the last ten minutes when it has one (26
    # Nov: building it here took a minute behind a spinner every five).
    # A review or a desk named since it was built means building it here.
    review = os.path.join(progress_data.ACTIVITY, "review_%s.csv" % today)
    people = progress_data.latest_board(
        today, hours, newer=[review, os.path.join("people",
                                                  "desk_names.csv")])
    if people is None:
        people = progress_data.build(cfg, today, hours)
    return cfg, people


SIGHT_GUESS = "guess"                # the picker's "yes, it is them"
SIGHT_NOBODY = "nobody"              # "not them, and I don't know who"


def show_sightings(mode, people):
    """The day's possible sightings, for a person to say who it really is
    (Shamroze, 23 Nov: "where did they go"; rebuilt 24 Nov the way Name
    the desks works: "1 line me 1 image do or agay uska name dalne ka kaho
    me choose krlunga"). One picture to a line -- the old row of five, each
    with its own Yes and No under it, was the grid he could not follow --
    and beside it "who is this?": the employee the network guessed, any
    name in the directory, or "not them". Nothing is written until Save.
    The guess (or their own employee ID) is a "yes" and the sighting
    becomes a place in their day; anybody else is a "no" for the guess and
    is kept as who the picture shows (people/sighting_names.csv, this
    laptop only). Pictures from this laptop only."""
    import desks_data
    import progress_data
    import progress_view
    todo = [(p, s) for p in people
            for s in ((p.get("focus") or {}).get("possible") or [])]
    if not todo:
        return
    todo.sort(key=lambda ps: ps[1]["time"])
    day = next(p["focus"]["day"] for p in people if p.get("focus"))
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">Where did they go? Sightings to check'
                '</span><span class="c">%d to check &middot; the re-ID '
                'network&rsquo;s best guess on another camera while somebody '
                'was away from the desk &middot; say who it is, then Save'
                '</span></div></div>' % len(todo), unsafe_allow_html=True)
    roster = desks_data.load_roster() or []
    person = {r["employee_id"]: r for r in roster}
    directory = ["%s · %s · %s" % (r["employee_id"], r["name"],
                                   r["designation"]) for r in roster]

    def save(p, s, key, picture):
        pick = st.session_state.get(key) or ""
        if not pick:
            return
        own = str(p.get("employee_id") or "")
        eid = "" if pick in (SIGHT_GUESS, SIGHT_NOBODY) else \
            pick.split(" · ")[0]
        yes = pick == SIGHT_GUESS or (own and eid == own)
        progress_data.save_review(day, s["time"], p["code"], s["room"],
                                  "yes" if yes else "no")
        if eid and not yes:
            progress_data.save_sighting_name(
                day, s["time"], p["code"], s["room"], s["recorder"],
                s["channel"], picture, eid)
        cached_progress.clear()

    for n, (p, s) in enumerate(todo):
        pic = progress_data.seen_picture(day, p["code"], s["time"],
                                         s["recorder"], s["channel"])
        key = "sw_%s_%s_%s%s" % (p["code"], s["time"], s["recorder"],
                                 s["channel"])
        guess = "It is %s (the guess)" % progress_view.who(p)
        options = ["", SIGHT_GUESS, SIGHT_NOBODY] + directory
        with st.container(border=True):
            left, right = st.columns([3, 2], gap="large")
            with left:
                if pic:
                    stretch(st.image, pic)
                else:
                    st.caption("The picture is gone (kept a week).")
            with right:
                st.markdown("**%d of %d** &nbsp;·&nbsp; %s &nbsp;·&nbsp; %s "
                            "&nbsp;·&nbsp; score %.2f  \nThe network thinks "
                            "this is **%s** (desk in %s)."
                            % (n + 1, len(todo), s["time"][:5], s["room"],
                               s["score"], progress_view.who(p),
                               p.get("department", "")))
                ref = progress_data.desk_picture(day, p["code"])
                if ref:
                    st.image(ref, width=220, caption="%s at the desk"
                             % progress_view.who(p))
                st.selectbox(
                    "Who is this?", options, key=key,
                    format_func=lambda o, g=guess: (
                        "Who is this? Choose" if not o else g
                        if o == SIGHT_GUESS else "Not them, I don't know who"
                        if o == SIGHT_NOBODY else o))
                pick = st.session_state.get(key) or ""
                if pick and pick not in (SIGHT_GUESS, SIGHT_NOBODY):
                    eid = pick.split(" · ")[0]
                    icon = progress_data.photo_icon(eid, size=160)
                    r = person.get(eid) or {}
                    ph, tx = st.columns([1, 2])
                    with ph:
                        if icon:
                            st.markdown('<img src="' + icon + '" alt="" '
                                        'style="width:100%;max-width:120px;'
                                        'border-radius:10px">',
                                        unsafe_allow_html=True)
                    with tx:
                        st.markdown("**%s**  \nID %s  \n%s"
                                    % (r.get("name", ""), eid,
                                       r.get("department", "")))
                stretch(st.button, "✓ Save", key="save_" + key,
                        type="primary", disabled=not pick, on_click=save,
                        args=(p, s, key, pic))


def twin(mode, employees=None, height=640):
    """The building as a 3D twin, live (twin_view.py): its rooms from
    building.yaml, their people and ACs from the latest readings."""
    import streamlit.components.v1 as components
    import building
    import twin_view
    b = building.load()
    if not b:
        st.info("building.yaml is missing, so there is no building to draw.")
        return
    try:
        latest = load_state()[0].to_dict("records")
    except Exception:                                       # noqa: BLE001
        latest = []
    data = twin_view.scene_data(b, latest, employees)
    components.html(twin_view.page(data, mode, height), height=height + 8)


@st.cache_data(ttl=300, show_spinner=False)
def twin_ac_kinds():
    """rooms.yaml's `ac:` per room, for the plan twin."""
    import twin_plan
    return twin_plan.ac_kinds()


@st.cache_data(ttl=3600, show_spinner=False)
def twin_desks():
    """Desks per room for the furniture drawn: HR's counts, and on this
    laptop the desks the cameras find (twin_plan.desk_counts)."""
    import twin_plan
    return twin_plan.desk_counts()


@st.cache_data(ttl=600, show_spinner=False)
def twin_clouds(stamp):
    """The rooms' clouds and 3D photos from their own cameras (made by
    twin_depth.py, read by twin_look.py) -- made of camera pictures, so read
    on this laptop only: frames/twin/ is never in git, and only where
    progress.yaml is. `stamp` keys the cache."""
    import twin_look
    return twin_look.clouds()


@st.cache_data(ttl=3600, show_spinner=False)
def twin_desks_at(day, stamp=None):
    """{room: [[x, y]]}: the desks the cameras find, on the plan
    (twin_seats; this laptop's progress/desks.csv and seat notes).
    `stamp` (twin_cameras.yaml's time) only keys the cache."""
    import twin_plan
    import twin_seats
    return twin_seats.desk_positions(
        twin_seats.load(), twin_plan.load(),
        seats_csv=os.path.join("seats", "%s.csv" % day))


def twin_people_at(now, most_min=30):
    """{room: [[x, y]]}: the people of each camera's latest pass (at most
    `most_min` old) where their feet are, on the plan (twin_seats; this
    laptop's seat notes -- {} elsewhere)."""
    import progress_data
    import twin_plan
    import twin_seats
    if not os.path.exists(progress_data.CONFIG):
        return {}
    day = now.tz_convert(PKT).strftime("%Y-%m-%d")
    passes = twin_seats.last_pass(os.path.join("seats", "%s.csv" % day),
                                  now.tz_convert(PKT).to_pydatetime(),
                                  most_min)
    return twin_seats.positions(passes, twin_seats.load(), twin_plan.load())


def twin_cloud_stamp():
    """frames/twin/'s newest file time on this laptop; None elsewhere."""
    import progress_data
    import twin_look
    if not os.path.exists(progress_data.CONFIG) or \
            not os.path.isdir(twin_look.OUT):
        return None
    times = [os.path.getmtime(os.path.join(twin_look.OUT, f))
             for f in os.listdir(twin_look.OUT) if f.endswith(".npz")]
    return max(times) if times else None


@st.cache_data(ttl=300, show_spinner=False)
def cached_twin_today(start_iso, end_iso, campus):
    """Each 3D place's hours in use today, and the AC ledger's rows for
    today (the same cached ledger every other page reads), kept five
    minutes. 3 Dec: the 3D re-read the day's events and worked out every
    room's AC on each open -- about 6 s every time."""
    import twin_rooms as trm
    start, end = pd.Timestamp(start_iso), pd.Timestamp(end_iso)
    try:
        events = load_events_between(start, end)
    except psycopg2.Error:
        return {}, {}
    occ = {}
    for spec in trm.campus_rooms(campus):
        names = spec.get("members") or [spec["name"]]
        occ[spec["name"]] = max([trm.occupied_hours(events, m, start, end)
                                 for m in names] or [0.0])
    try:
        ac = {r["room"]: r for r in cached_ledger(start_iso, end_iso, campus)}
    except psycopg2.Error:
        ac = {}
    return occ, ac


def twin_rooms_data(df, now, campus_="140-H"):
    """The detailed rooms' data (twin_rooms.scene): each room's people and
    AC now (the latest pass), the hours it was in use today and its AC's
    own reckoning for today (the day's AC ledger, cached_twin_today)."""
    import twin_rooms as trm
    a = load_assumptions()
    tariff = float(a.get("tariff_rs_per_kwh", 67) or 67)
    midnight = now.tz_convert(PKT).normalize().tz_convert("UTC")
    end = _to_5min(now)
    occ, ac_today = cached_twin_today(midnight.isoformat(), end.isoformat(),
                                      campus_)
    live = {}

    def people_of(row):
        status, people = row.get("status"), row.get("people")
        return (int(people) if status == "occupied" and pd.notna(people)
                else 0 if status == "empty" else None)
    for spec in trm.campus_rooms(campus_):
        name = spec["name"]
        if spec.get("members"):
            # an area of several of the loop's rooms (the entrance): their
            # people summed, in use while any of them was
            rows = df[df["room"].isin(spec["members"])] \
                if df is not None and len(df) else []
            got = [people_of(r) for _, r in rows.iterrows()] if len(rows) \
                else []
            known = [p for p in got if p is not None]
            live[name] = {"people": sum(known) if known else None,
                          "status": "occupied" if any(known) else
                          ("empty" if known else "unknown"), "ac": "none"}
            continue
        rows = df[df["room"] == name] if df is not None and len(df) else []
        if not len(rows):
            continue
        row = rows.iloc[0]
        live[name] = {
            "status": row.get("status"), "people": people_of(row),
            "ac": row.get("ac_state") if row.get("ac_state") in ("on", "off")
            else "unknown"}
    local = now.tz_convert(PKT)
    now_h = (local - local.normalize()).total_seconds() / 3600.0
    return trm.scene(live, ac_today, occ, now_h, tariff, campus=campus_)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cached_room_history(day_iso, campus):
    """[(date, {room: 1440 minutes})] over the last working days, for every
    loop room the campus's 3D places are made of (floor_intel). Cached six
    hours, keyed by the day: the past working days do not move inside it
    (3 Dec: half an hour made every other 3D open a 10 s one)."""
    import day_story as ds
    import floor_intel as fi
    import twin_rooms as trm
    names = sorted({n for p in trm.campus_rooms(campus)
                    for n in fi.members(p)})
    month = load_history(days=21)
    if month.empty or not names:
        return []
    starts = past_workdays(pd.Timestamp(day_iso).date(), month)
    if not starts:
        return []
    seen = load_beats(starts[0] - pd.Timedelta(minutes=15),
                      starts[-1] + pd.Timedelta(days=1, minutes=15))
    mine = month[month["room"].isin(names)]
    by_room = {n: r.sort_values("timestamp") for n, r in mine.groupby("room")}
    none = month.iloc[0:0]
    return [(s0.date(), {n: ds.by_minute(ds.spells(
        by_room.get(n, none), s0, s0 + pd.Timedelta(days=1), seen), s0)
        for n in names}) for s0 in starts]


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cached_profiles(day_iso, campus):
    """floor_intel.profiles over the history: every room's and floor's
    usual day (the slow part of the 3D's intelligence), kept six hours."""
    import floor_intel as fi
    import seating
    import twin_rooms as trm
    return fi.profiles(trm.campus_rooms(campus),
                       cached_room_history(day_iso, campus),
                       fi.seats_by_room(seating.load()["spaces"]),
                       work_hours())


@st.cache_data(ttl=600, show_spinner=False)
def cached_replay(day_iso, campus):
    """The recorded state of the campus's places through one day, every 15
    minutes (floor_intel.replay): Building Replay. Gaps stay gaps."""
    import day_story as ds
    import floor_intel as fi
    import twin_rooms as trm
    start = pd.Timestamp(day_iso).tz_localize(PKT)
    a, b = start.tz_convert("UTC"), (start + pd.Timedelta(days=1)) \
        .tz_convert("UTC")
    events = load_events_between(a, b)
    beats = load_beats(a - pd.Timedelta(minutes=15),
                       b + pd.Timedelta(minutes=15))
    return fi.replay(trm.campus_rooms(campus), events, beats, start, ds)


def twin_intel(df, now, campus_):
    """floor_intel.build for the 3D: live (the latest pass), the history,
    HR's seats, the AC ledger's week, the desks the cameras find (this
    laptop) -- or None if any part fails (the 3D still draws)."""
    import campus_view
    import floor_intel as fi
    import seating
    import twin_rooms as trm
    local = now.tz_convert(PKT)
    live = {}
    for _, r in (df.iterrows() if df is not None and len(df) else []):
        p = r.get("people")
        live[r["room"]] = {
            "status": r.get("status"),
            "people": int(p) if p is not None and pd.notna(p) else None,
            "ac": r.get("ac_state") if r.get("ac_state") in ("on", "off")
            else None,
            "units_on": int(r.get("ac_units_on"))
            if pd.notna(r.get("ac_units_on", None)) else None}
    read = campus_view.calibrated_counts()
    units = {}
    for _, r in load_rooms_config().iterrows():
        if r.get("has_unit"):
            units[r["room"]] = (int(r.get("ac_count") or 1),
                                int(read.get(r["room"], 0)))
    desks = people_at = None
    if not str(campus_).startswith("141"):
        try:
            stamp = os.path.getmtime("twin_cameras.yaml") \
                if os.path.exists("twin_cameras.yaml") else None
            desks = twin_desks_at(local.strftime("%Y-%m-%d"), stamp) \
                if twin_cloud_stamp() else None
            people_at = twin_people_at(now) if desks else None
        except Exception:                                   # noqa: BLE001
            desks = people_at = None
    spaces = seating.load()["spaces"]
    out = fi.build(trm.campus_rooms(campus_), live, None,
                   fi.seats_by_room(spaces),
                   week_ledgers(local, campus_), work_hours(),
                   campus=campus_, desks=desks, people_at=people_at,
                   units=units, now=local.strftime("%Y-%m-%d %H:%M"),
                   sheet=fi.sheet_by_floor(spaces, campus_),
                   # the loop silent: no figure is shown as live
                   stale_min=None if healthy else beat_age,
                   prof=cached_profiles(local.date().isoformat(), campus_))
    out["last_pass_min"] = beat_age
    # the office staff who came in over the last weeks (attendance machines):
    # the What-if's "new employees" are counted at the busiest moment as
    # today's staff are
    try:
        dw = cached_dept_hours(local.strftime("%Y-%m-%d %H"), "weekdays") \
            .get(campus_)
        out["headcount"] = (dw or {}).get("campus", {}).get("people")
    except Exception:                                       # noqa: BLE001
        out["headcount"] = None
    return out


def twin_ops(df, now, campus_):
    """The 3D control centre's operations layer (3 Dec, the master prompt's
    Phase 3): for each 3D place, the AI Facility Manager's open issues about
    it, its AC's attention score with the factors, and -- on the office
    laptop only, where the register is -- its maintenance history from the
    facilities WhatsApp groups. A place made of several loop rooms (the
    entrance) gathers its members'. JSON-safe (the 3D embeds it)."""
    import facility_manager as fm
    import issue_register as ir
    import progress_data
    import twin_rooms as trm
    owner = {}
    for p in trm.campus_rooms(campus_):
        for m in (p.get("members") or [p["name"]]):
            owner.setdefault(m, p["name"])
    out = {}

    def slot(room):
        place = owner.get(room)
        return out.setdefault(place, {"issues": [], "asset": None,
                                      "history": []}) if place else None
    hosted = not os.path.exists(progress_data.CONFIG)
    issues = fm_issues(df, now)[0]
    states = {}
    if not hosted:
        reg = ir.load()
        day = now.tz_convert(PKT).strftime("%Y-%m-%d")
        states = {i["key"]: ir.view(reg, i["key"], day) or {} for i in issues}
    for i in fm.rank(issues):
        status = (states.get(i["key"]) or {}).get("status", "open")
        room = (i.get("where") or {}).get("room")
        s = slot(room) if room and status in fm.OPEN else None
        if s is not None:
            s["issues"].append({"sev": i["severity"], "title": i["title"],
                                "why": i["why"], "action": i["action"],
                                "owner": i["owner"],
                                "conf": i["confidence"][0], "status": status})
    for p in asset_profiles(df, now):
        s = slot(p["room"])
        if s is not None:
            s["asset"] = {"score": p["score"], "band": p["band"],
                          "no_score": p["no_score"], "units": p["units"],
                          "read": p["read"],
                          "factors": [[n, pts, shown] for n, pts, shown, _w
                                      in p["factors"]]}
    d = None if hosted else wa_derived()
    if d:
        import wa_ops
        cfg = load_rooms_config()
        hist = wa_ops.room_history(d, cfg[["room", "campus", "floor"]]
                                   .to_dict("records"))
        for room, es in hist.items():
            s = slot(room)
            if s is not None:
                s["history"] = [{"day": e["ts"].strftime("%d %b %Y"),
                                 "kind": e["kind"], "cid": e.get("cid"),
                                 "category": e.get("category"),
                                 "text": str(e["text"])[:140],
                                 "status": e.get("status")}
                                for e in es[:6]]
    return {k: v for k, v in out.items()
            if v["issues"] or v["asset"] or v["history"]}


def twin_asset_history(df, now, campus_):
    """{3D asset ID: its history card} for 140-H's genset and ACs
    (asset_history; 9 Dec, Shamroze: "genset p click krun or history ajae
    uski sb"): the service plan and what is due, the FM team's records
    (service_log.csv, this laptop), the camera's run day by day and -- on
    this laptop only -- the facilities WhatsApp groups' entries."""
    import asset_history as ah
    import progress_data
    import twin_rooms as trm
    if str(campus_).startswith("141"):
        return {}
    local = now.tz_convert(PKT)
    today = local.date()
    plan, log = ah.load_plan(), ah.load_log()
    try:
        days = week_ledgers(local, campus_)
    except psycopg2.Error:
        days = []
    profiles = {p["room"]: p for p in asset_profiles(df, now, days)}
    runs = {}
    for d, rows, so_far in days:
        for r in rows or []:
            runs.setdefault(r.get("room"), []).append(
                (d, float(r.get("on_h") or 0.0),
                 float(r.get("empty_on_h") or 0.0), bool(so_far)))
    hosted = not os.path.exists(progress_data.CONFIG)
    d = None if hosted else wa_derived()
    room_hist = {}
    if d:
        import wa_ops
        cfg = load_rooms_config()
        room_hist = wa_ops.room_history(d, cfg[["room", "campus", "floor"]]
                                        .to_dict("records"))
    out = {}
    for place in trm.campus_rooms(campus_):
        members = place.get("members") or [place["name"]]
        for key, _n, _c, _w, basis in trm.assets_of(place):
            aid = trm.asset_id(place, key)
            if basis == "ac":
                room = next((m for m in members if m in profiles),
                            members[0])
                out[aid] = ah.ac_card(
                    aid, profiles.get(room), runs.get(room, []),
                    ah.for_asset(log, aid), plan, today,
                    None if d is None else room_hist.get(room, []))
            elif key == ah.GENSET:
                out[aid] = twin_genset_card(aid, campus_, log, plan, today,
                                            d)
    return out


def twin_genset_card(aid, campus_, log, plan, today, d):
    """The campus's genset card (gensets.yaml; the WhatsApp groups'
    generator complaints, jobs, runs and diesel that name only this
    campus)."""
    import asset_history as ah
    gy = ah.load_gensets()
    gen = next((g for g in gy.get("gensets") or []
                if g.get("site") == campus_), {})
    wa = None
    if d:
        def only(e):
            return list(e.get("campuses") or []) == [campus_]
        wa = {"complaints": [c for c in d["complaints"]
                             if c.get("category") == "Generator" and only(c)],
              "maintenance": [m for m in d["maintenance"]
                              if m.get("category") == "Generator"
                              and only(m)],
              "generator": [g for g in d["generator"]
                            if g.get("campus") == campus_],
              "fuel": [f for f in d["fuel"] if f.get("campus") == campus_]}
    import progress_data
    # the nameplate's serial numbers: this laptop only
    serials = None if not os.path.exists(progress_data.CONFIG) else \
        ah.load_local().get(campus_)
    return ah.genset_card(aid, gen, gy.get("fuel_rs_per_litre"),
                          str(gy.get("fuel_rate_date") or ""),
                          ah.for_asset(log, aid), plan, today, wa, serials)


# 7 Dec (Shamroze: "3d shayad live nai h use live to kro ... jese x room e 2
# banday dekhara 3d me zero thay"): the 3D was drawn once from the latest
# pass and never refreshed (not a live view: a rerun rebuilt the scene). Now
# a small fragment beside it sends every place's state every TWIN_LIVE_S
# seconds -- the loop's quick look at the 3D's cameras (twin_watch.py) where
# it is fresh, else the latest pass -- and the 3D moves only what changed.
TWIN_LIVE_S = 20


@st.cache_data(ttl=15, show_spinner=False)
def twin_live_rows(hosted):
    """({loop room: (status, people, ac_state)} of the latest pass, the time
    of its newest row, and on the hosted page the quick look's row with its
    age on the database's clock -- (payload, seconds) or None). Kept 15 s,
    shared by every open 3D."""
    import json as _json
    conn = psycopg2.connect(DATABASE_URL, sslmode=DB_SSLMODE,
                            connect_timeout=10)
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT ON (room) room, status, people, ac_state,"
                    " timestamp FROM room_events ORDER BY room, timestamp DESC")
        got = cur.fetchall()
        quick = None
        if hosted:
            cur.execute("SELECT payload, extract(epoch FROM now() - updated_at)"
                        " FROM progress_days WHERE code = '_twin_live'"
                        " ORDER BY day DESC LIMIT 1")
            one = cur.fetchone()
            if one:
                p = one[0] if isinstance(one[0], dict) else _json.loads(one[0])
                quick = (p, float(one[1]))
        cur.close()
    finally:
        conn.close()
    def age(ts):
        # 9 Dec: each row's age, so the 3D shows whichever of the pass and
        # the quick look is newer (twin_watch.live_view)
        if ts is None:
            return None
        t = pd.Timestamp(ts)
        t = t.tz_localize("UTC") if t.tzinfo is None else t
        return max(0.0, time.time() - t.timestamp())
    rows = {r[0]: (r[1], None if r[2] is None else int(r[2]), r[3], age(r[4]))
            for r in got}
    newest = max((r[4] for r in got if r[4] is not None), default=None)
    return rows, newest, quick


def twin_live(campus_):
    """What the 3D's live layer gets now: {v, at, pass_at, rooms: {place:
    {p, st, ac, src, age, pts}}} (twin_watch.live_view)."""
    import progress_data
    import twin_rooms as trm
    import twin_watch
    hosted = not os.path.exists(progress_data.CONFIG)
    try:
        rows, newest, quick = twin_live_rows(hosted)
    except Exception:                                       # noqa: BLE001
        rows, newest, quick = {}, None, None
    if str(campus_).startswith("141"):
        quick = None                       # the quick look is 140-H's
    elif hosted:
        quick = twin_watch.ages(*quick) if quick else None
    else:
        quick = twin_watch.read()          # this laptop: the loop's own file
    pass_at = None
    if newest is not None:
        pass_at = pd.Timestamp(newest)
        pass_at = (pass_at.tz_localize("UTC") if pass_at.tzinfo is None
                   else pass_at).tz_convert(PKT).strftime("%H:%M")
    out = {"v": round(time.time(), 2),
           "at": datetime.now(PKT).strftime("%H:%M:%S"), "pass_at": pass_at,
           "rooms": twin_watch.live_view(trm.campus_rooms(campus_), rows,
                                         quick)}
    if twin_photos_allowed(campus_):
        # the Camera view's newest pictures (this laptop only)
        out["photos"] = twin_watch.live_photos()
    return out


def twin_photos_allowed(campus_):
    """The 3D's Camera view shows camera pictures: on this laptop only
    (never the hosted page, never the energy edition), 140-H's."""
    import progress_data
    return (not ENERGY_ONLY and not str(campus_).startswith("141")
            and os.path.exists(progress_data.CONFIG))


def twin_photos(campus_):
    """{room: its 3D photo (twin_look: grid, eye, picture)} for the Camera
    view's rooms (twin_watch.PHOTO_ROOMS); {} where not allowed or none."""
    import twin_watch
    if not twin_photos_allowed(campus_):
        return {}
    try:
        stamp = twin_cloud_stamp()
        cl = twin_clouds(stamp) if stamp else {}
    except Exception:                                       # noqa: BLE001
        return {}
    return {room: {k: c[k] for k in ("cam", "gw", "gh", "g", "eye", "photo")}
            for room, c in cl.items()
            if room in twin_watch.PHOTO_ROOMS and c.get("photo")}


@st.fragment(run_every=TWIN_LIVE_S)
def twin_live_fragment(campus_):
    """Every TWIN_LIVE_S s, only this reruns (not the page, not the 3D): a
    frame with no height that puts twin_live() on the page's window, where
    the 3D's frame reads it (twin_rooms.js, applyLive)."""
    import json as _json
    import streamlit.components.v1 as components
    try:
        data = twin_live(campus_)
    except Exception:                                       # noqa: BLE001
        return
    js = _json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    components.html("<script>try{window.parent.__twinLive=%s}catch(e){}"
                    "</script>" % js, height=0)


def show_twin(df=None, now=None, campus_="140-H"):
    """The "3D" tab: 140-H floor by floor, live -- or, since 30 Nov
    (Shamroze's FM-Twin of 141-C: "ye hai asal 3D ... nakli nahi, asli
    cheezen"), its Reception and Board Room drawn as their cameras show
    them, every asset with its ID and what it cost today (twin_rooms)."""
    import streamlit.components.v1 as components
    now = now if now is not None else pd.Timestamp.now(tz="UTC")
    # 3 Dec (Shamroze: "The whole building ... pora campus cartoon bnjata
    # hy"): one 3D. The plan-based building (twin_plan_view) was the older,
    # plainer drawing; twin_rooms has every place and its own "Whole
    # building" button, with the real materials and shadows. The old one is
    # still there on the laptop as ?twin=plan.
    pick = "The whole building" if st.query_params.get("twin") == "plan" \
        and not str(campus_).startswith("141") else "Rooms"
    if pick != "The whole building":
        import twin_real
        import twin_rooms as trm
        try:
            ua = st.context.headers.get("User-Agent", "")
        except Exception:                                   # noqa: BLE001
            ua = ""
        phone = twin_real.is_phone(ua)
        # 10 Dec audit: the building took 10-40 s to work out and the tab
        # sat blank with only Replay's date box; now a skeleton of the 3D
        # holds its place until it is drawn
        skeleton = st.empty()
        skeleton.markdown(skeleton_html(
            980 if phone else 640, "Building the 3D: rooms, people and "
            "air conditioners ..."), unsafe_allow_html=True)
        data = twin_rooms_data(df, now, campus_)
        # 3 Dec: the 3D's intelligence views (floor_intel) and Building
        # Replay's day, picked here
        local = now.tz_convert(PKT)
        try:
            # the first open after six hours reads two weeks of history
            # (about 10 s); every other open is under a second
            with st.spinner("Reading the floors' last two weeks ..."):
                data["intel"] = twin_intel(df, now, campus_)
        except Exception as e:                              # noqa: BLE001
            data["intel"] = None
            st.caption("Floor intelligence could not be worked out (%s)."
                       % type(e).__name__)
        # 3 Dec (Phase 3): each place's open issues, AC attention and
        # maintenance history -- the "Issues & assets" view and room cards
        try:
            data["ops"] = twin_ops(df, now, campus_)
        except Exception as e:                              # noqa: BLE001
            data["ops"] = None
            st.caption("The issues and assets layer could not be worked "
                       "out (%s)." % type(e).__name__)
        # 9 Dec: a click on the genset or an AC opens its history
        try:
            data["hist"] = twin_asset_history(df, now, campus_)
        except Exception as e:                              # noqa: BLE001
            data["hist"] = {}
            st.caption("The assets' history could not be worked out (%s)."
                       % type(e).__name__)
        # the 3D first and Replay's day under it (3 Dec: on a phone the date
        # box above pushed the building half a screen down)
        holder = st.container()
        try:
            day = st.date_input(
                "Replay day (for the 3D's Replay view)", value=local.date(),
                max_value=local.date(),
                min_value=local.date() - pd.Timedelta(days=20),
                key="replay_day")
            data["replay"] = dict(cached_replay(day.isoformat(), campus_),
                                  day=day.isoformat())
        except Exception:                                   # noqa: BLE001
            data["replay"] = None
        h = 980 if phone else 640
        # (the live layer takes only what was sent after this was drawn)
        data["built_v"] = round(time.time(), 2)
        data["photos"] = twin_photos(campus_)      # the Camera view (laptop)
        skeleton.empty()
        with holder:
            components.html(trm.page(data, h, 400), height=h + 8)
            twin_live_fragment(campus_)
        return
    show_twin_building()


def show_twin_building():
    """The "3D" tab: 140-H floor by floor, live.

    30 Nov (Shamroze: "140-H ka pora naksha bnado shru se end tk ... 3d tab
    me"): the plan, twin_plan.yaml -- every room at a size, with an ID that
    never changes -- drawn from the cameras until his videos and the
    fire-exit plans measure it (twin_plan_view). Without the plan, the old
    sketch (building.yaml, twin_view), which the Progress tab still uses."""
    import streamlit.components.v1 as components
    import twin_plan
    import twin_plan_view
    import twin_real
    mode = LINK_BASE.get("theme") or "dark"
    plan = twin_plan.load()
    if not plan:
        st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                    '<span class="t">140-H in 3D, live</span><span class="c">'
                    'a sketch of the building from the cameras (building.yaml)'
                    ', not yet the floor plan</span></div></div>',
                    unsafe_allow_html=True)
        twin(mode, height=680)
        return
    try:
        latest = load_state()[0].to_dict("records")
    except Exception:                                       # noqa: BLE001
        latest = []
    links = {r.get("name"): overview.link(LINK_BASE, room=r.get("name"))
             for r in plan.get("rooms") or []}
    stamp = twin_cloud_stamp()
    now = pd.Timestamp.now(tz="UTC")
    # where the people and desks are, from the cameras (laptop only);
    # ?twin_age=<minutes> looks further back than the last half hour
    try:
        age = max(5, min(1440, int(st.query_params.get("twin_age") or 30)))
    except (TypeError, ValueError):
        age = 30
    try:
        people_at = twin_people_at(now, age)
        desks_at = twin_desks_at(
            now.tz_convert(PKT).strftime("%Y-%m-%d"),
            os.path.getmtime("twin_cameras.yaml")
            if os.path.exists("twin_cameras.yaml") else None) \
            if stamp else {}
    except Exception:                                       # noqa: BLE001
        people_at, desks_at = {}, {}
    data = twin_plan_view.scene_data(plan, latest, twin_ac_kinds(), links,
                                     clouds=twin_clouds(stamp) if stamp
                                     else None, desks=twin_desks(),
                                     people_at=people_at, desks_at=desks_at)
    n = twin_plan.counts(data)
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">140-H in 3D, live</span><span class="c">'
                '%d rooms on %d floors &middot; people in %d, %d counted '
                '&middot; AC on in %d%s &middot; drawn from the cameras, not '
                'yet measured: each room keeps its ID while its size is '
                'corrected from the videos and the fire-exit plans</span></div>'
                '</div>' % (n["rooms"], len(data["floors"]), n["occupied"],
                            n["people"], n["ac_on"],
                            ", %d with nobody in" % n["waste"] if n["waste"]
                            else ""), unsafe_allow_html=True)
    # 30 Nov (Shamroze, his 141-C viewer as the bar: "is se b zada real
    # ... lag b na kre"): the building drawn to look real (twin_real) from
    # the same data as the plain plan view (twin_plan_view)
    try:
        ua = st.context.headers.get("User-Agent", "")
    except Exception:                                       # noqa: BLE001
        ua = ""
    h = twin_real.height_for(ua)
    components.html(twin_real.page(data, h), height=h + 8)


@st.cache_data(ttl=300, show_spinner=False)
def cached_desks(stamp):
    """progress/desks.csv (desks_data.py) and the names known for its
    desks. `stamp` (the files' times) only keys the cache."""
    import desks_data
    import progress_data
    df = desks_data.load()
    people = (progress_data.load() or {}).get("people") or []
    desks = [{"code": c, "recorder": g["recorder"].iloc[0],
              "channel": int(g["channel"].iloc[0]),
              "seat": [float(g["x"].iloc[0]), float(g["y"].iloc[0])]}
             for c, g in df.groupby("code")] if len(df) else []
    return df, desks_data.names_for(desks, people,
                                    desks_data.load_seats_named(),
                                    reviews=desks_data.load_reviews(),
                                    by_gate=desks_data.load_by_gate(),
                                    named=desks_data.load_desk_names())


def show_rooms_desks(mode, desks):
    """Every desk at 140-H, room by room, as the laptop sent it (the hosted
    page): rooms and numbers only, never a name."""
    if not desks or not desks.get("rooms"):
        return
    rooms = desks["rooms"]
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">Every desk at 140-H, room by room</span>'
                '<span class="c">%s &middot; %d desks in %d rooms &middot; '
                'the usual over the last seven working days</span></div>'
                '</div>' % (desks.get("day", ""), sum(r["desks"] for r in
                                                       rooms), len(rooms)),
                unsafe_allow_html=True)
    stretch(st.dataframe, pd.DataFrame([{
        "Room": r["room"], "Desks": r["desks"],
        "Sat at today": r["sat_today"], "At a desk, h a day": r["desk_h"],
        "Desk %": r["desk_pct"], "Focus, h a day": r["focus_h"]}
        for r in rooms]), hide_index=True)
    with_h = [r for r in rooms if r.get("hourly")]
    if with_h:
        import plotly.graph_objects as go
        ink = "#c3c2b7" if mode == "dark" else "#52514e"
        fig = go.Figure(go.Heatmap(
            z=[[round(100 * v) for v in r["hourly"]] for r in with_h],
            x=["%02d" % h for h in range(8, 23)],
            y=[r["room"] for r in with_h], zmin=0, zmax=100,
            colorscale=[[0, "#e9e8e3" if mode != "dark" else "#262624"],
                        [0.5, "#3987e5"],
                        [1, "#184f95" if mode != "dark" else "#b7d3f6"]],
            hovertemplate="%{y} at %{x}:00 -- %{z}% of its desks sat at"
                          "<extra></extra>", colorbar=dict(title="%")))
        fig.update_layout(height=40 + 28 * len(with_h),
                          margin=dict(l=0, r=0, t=10, b=0),
                          paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", font=dict(color=ink))
        st.plotly_chart(fig, use_container_width=True, theme=None,
                        config={"displaylogo": False, "scrollZoom": False})


NAMING_ALL = "All rooms"            # desks_data.ALL_ROOMS
NAMING_TODO = "Not named yet"
NAMING_EVERY = "Every desk"


@st.cache_data(ttl=600, show_spinner=False)
def cached_attendance(stamp, campus="140-H"):
    """attendance.summary() and the export's days at a campus's machines
    (`campus`: their place prefix, "140-H" or "141"), worked out again when
    a file under people/attendance/ changes (`stamp`)."""
    import attendance
    # the same summary the front door and Today keep (one 7-9 s read a
    # campus per export, not one per page)
    return cached_summary(stamp, campus), attendance.days(campus)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_photo_icons(stamp, ids):
    """{employee code: directory-photo icon} -- small, for the Productivity
    table (the laptop; the hosted page gets them in the payload)."""
    import progress_data
    out = {}
    for eid in ids:
        icon = progress_data.photo_icon(eid, size=64)
        if icon:
            out[str(eid).lstrip("0") or "0"] = icon
    return out


def show_profile(mode, e, emps, key, now=None, hours=(10.0, 20.0),
                 last_day=None):
    """One employee's report card (Shamroze, 25 Nov night: when they come
    and go, productivity today so far and on average, against their team
    -- strong and weak points -- and the early signs; small and graphic).
    The desk camera's day and the building map a click further."""
    import employee_report as er
    import progress_view
    crew = e.get("staff") == "workforce"
    st.markdown(er.head_html(e, emps, now, hours, last_day, crew),
                unsafe_allow_html=True)
    # 26 Nov night (Shamroze): the overview first -- where a day went, and
    # against a colleague of the same department ("X, Y se kyun behtar");
    # the detail behind a switch
    days = er.day_options(e, now)
    mates = sorted([x for x in emps if x["dept"] == e["dept"]
                    and x["eid"] != e["eid"]
                    and x["productivity"] is not None],
                   key=lambda x: -x["productivity"])
    names = ["%s's usual" % e["dept"]] + [
        "%s  ·  %s" % (x["name"], x["productivity"]) for x in mates]
    c1, c2 = st.columns([1, 1.6])
    day = c1.selectbox("Day", days, format_func=er._day_label,
                       index=er.default_day(e, days),
                       key="pf_day_%s_%s" % (key, e["eid"])) if days else None
    pick = c2.selectbox("Compare with", list(range(len(names))),
                        format_func=lambda i: names[i],
                        index=1 if mates else 0,
                        key="pf_vs_%s_%s" % (key, e["eid"]))
    if day:
        st.markdown('<div class="ec pr">%s</div>' % er.overview_html(e, day),
                    unsafe_allow_html=True)
        # 27 Nov (Shamroze: "main aaya to pehle kahan gaya, desk ya cafe,
        # kitna time"): the day stop by stop
        st.markdown('<div class="ec pr">%s</div>' % er.journey_html(e, day),
                    unsafe_allow_html=True)
        if crew:                       # 1 Dec: a janitor's, an office boy's
            st.markdown(er.crew_card_work_html(e, day),
                        unsafe_allow_html=True)
    other = mates[pick - 1] if pick else er.team_usual(e, emps)
    st.markdown('<div class="ec pr">%s</div>' % er.pair_html(e, other),
                unsafe_allow_html=True)
    st.markdown(er.points_html(e, emps), unsafe_allow_html=True)
    # 27 Nov: Microsoft Viva's ways of working -- focus, meetings, after
    # hours -- beside the team, never part of the score
    st.markdown(er.ways_html(e, emps, hours), unsafe_allow_html=True)
    if not st.toggle("Details: factor by factor, every day, today, "
                     "colleagues", key="pf_det_%s_%s" % (key, e["eid"])):
        return
    st.markdown(er.details_html(e, emps, now, hours, last_day),
                unsafe_allow_html=True)
    p = e.get("board")
    if p and p.get("focus") and st.toggle(
            "The desk camera's day, ten minutes at a time, and the building "
            "map", key="pf_cam_%s_%s" % (key, e["eid"])):
        try:
            st.markdown(progress_view.report(p, progress_view.colours(mode),
                                             progress_view.REPORT_VIEWS[0]),
                        unsafe_allow_html=True)
        except Exception:                                   # noqa: BLE001
            pass
        show_building(mode, [p])


FIND_HINT = "Find an employee..."
CREW = "Workforce staff"       # their own section (26 Nov), not a department


def _nav(dept=None, emp=None):
    """Where the Productivity page stands: a department open, and in it an
    employee's report card. The page is brought back to the section's top
    (21 Dec: a card low on the page opened a short department above the
    screen, and it looked as if nothing had come)."""
    st.session_state["prod_open"] = dept
    st.session_state["prod_emp"] = emp
    st.session_state["prod_jump"] = True


def _found():
    """"Find an employee": straight to their report card, and the box
    ready for the next name."""
    pick = st.session_state.get("prod_find")
    eid, dept = (st.session_state.get("prod_find_to") or {}).get(
        pick, (None, None))
    if eid:
        _nav(dept, eid)
    st.session_state["prod_find"] = FIND_HINT


def _productivity_part(*args, **kwargs):
    """The section as a fragment (21 Dec, Shamroze: "open button dabao to
    kuch nahi araha"): a click on Open, Report card or a back button
    reruns only this section, not the whole page -- the whole page took
    8-12 s here and longer on the host, with the old cards left standing
    all that while. Guarded on its own: a fragment's rerun runs outside
    the page's guarded()."""
    guarded("Presence", _productivity_section, *args, **kwargs)


def _productivity_section(mode, emps, days, made, visitors=0, now=None,
                          hours=(10.0, 20.0), campus="140-H", other="141-D"):
    """Progress (Shamroze and the CEO, 25 Nov: "CEO dekhe to usko acha lage
    ... 100% employees"; that night: one way in, not three tabs -- "ek naya
    banda bhi samajh jaaye"): the campus in four figures and a card per
    department (how many employees, its productivity); a department opened
    -- its figures and its people as cards (theirs beside the department's
    productivity, the hours they usually spend); a person opened -- their
    report card. Find an employee goes straight to one. A CSV of all."""
    import employee_report
    import productivity_view
    if not emps:
        return
    # the desks' staff and the workforce (janitorial, office boys, gate,
    # valet, technicians) apart: each compared only with its own kind
    office = employee_report.prepare(
        [e for e in emps if e.get("staff") != "workforce"])
    crew = employee_report.prepare(
        [e for e in emps if e.get("staff") == "workforce"],
        cut=office[0].get("_cut") if office else None)
    last_day = days[-1] if days else None
    st.markdown('<div id="prod-top"></div>', unsafe_allow_html=True)
    if st.session_state.pop("prod_jump", False):
        import streamlit.components.v1 as components
        # a fresh script each time (the time in it), so it runs again
        components.html(
            "<script>/*%f*/(function(){var d=window.parent.document;"
            "function go(){var a=d.getElementById('prod-top');if(a)"
            "a.scrollIntoView({block:'start'});}setTimeout(go,60);"
            "setTimeout(go,400);})();</script>" % time.time(), height=0)
    st.markdown(employee_report.styles(mode), unsafe_allow_html=True)
    # 21 Dec (Shamroze: "abhi page dekho to weird lagta hai"): the front in
    # plain units over the days the cameras watched -- presence_page
    import presence_page as pp
    st.markdown(pp.style(mode), unsafe_allow_html=True)
    today = now.strftime("%Y-%m-%d") if now is not None else \
        datetime.now().strftime("%Y-%m-%d")
    known, seen_on = pp.stats(office, today)
    known.update({e["eid"]: pp.stat(e, seen_on) for e in crew})
    bus = sorted({e["bu"] for e in office})
    all_bu = "All business units (%d)" % len(bus)
    emp_id = st.session_state.get("prod_emp")
    person = next((e for e in office + crew if e["eid"] == emp_id), None) \
        if emp_id else None
    open_ = st.session_state.get("prod_open")
    front = person is None and not open_

    def picks():
        """Find an employee, and the business unit: under the figures on
        the front, at the top elsewhere."""
        c1, c2 = st.columns([1.4, 1])
        bu = c2.selectbox("Business unit", [all_bu] + bus, key="prod_bu")
        pool = office if bu == all_bu else [e for e in office
                                            if e["bu"] == bu]
        people = sorted(pool + crew, key=lambda e: e["name"])
        labels = ["%s  \u00b7  %s" % (e["name"], e.get("home_dept")
                                      or e["dept"]) for e in people]
        st.session_state["prod_find_to"] = {
            lab: (e["eid"], CREW if e.get("staff") == "workforce"
                  else e["dept"]) for lab, e in zip(labels, people)}
        c1.selectbox("Find an employee", [FIND_HINT] + labels,
                     key="prod_find", on_change=_found)
        return bu, pool
    # the business unit chosen before this run: the figures stand above it
    was = st.session_state.get("prod_bu")
    pool = office if was not in bus else [e for e in office
                                          if e["bu"] == was]
    if front:
        guarded("Presence, the campus", lambda: st.markdown(
            pp.top_html(mode, pool, known, seen_on, today, campus, made,
                        len(crew), visitors, other), unsafe_allow_html=True))
    bu, pool = picks()
    cards = productivity_view.dept_cards(pool)
    chosen = next(((n, es) for n, es, _ in cards if n == open_), None)

    def tap_list(items, wide=2):
        """Lines to tap: the drawn line, and a button of its size over it
        (presence_page.CSS), `items` [(key, label, html, args)]."""
        for i in range(0, len(items), wide):
            cols = st.columns(wide)
            for col, (key, label, html_, args) in zip(cols,
                                                      items[i:i + wide]):
                with col, st.container(key="ppc_%s" % key):
                    st.markdown(html_, unsafe_allow_html=True)
                    st.button(label, key=key, on_click=_nav, args=args,
                              width="stretch")

    def people_cards(es, where):
        tap_list([("prod_emp_%s" % e["eid"], "Report card, %s" % e["name"],
                   pp.person_row(mode, e, known[e["eid"]]),
                   (where, e["eid"])) for e in pp.order(es, known)])
    if person is not None:
        is_crew = person.get("staff") == "workforce"
        b1, b2, _ = st.columns([1, 1.3, 2.5])
        b1.button("← All departments", key="prod_home", on_click=_nav,
                  width="stretch")
        up = CREW if is_crew else person["dept"]
        b2.button("← %s" % up, key="prod_up", on_click=_nav,
                  args=(up, None), width="stretch")
        guarded("This report card", show_profile, mode, person,
                crew if is_crew else office, "card", now, hours, last_day)
    elif open_ == CREW and crew:
        st.button("← All departments", key="prod_back", on_click=_nav)
        st.markdown(employee_report.crew_head(mode, crew),
                    unsafe_allow_html=True)
        st.markdown('<div class="%s">%s</div>' % (
            pp._cls(mode), pp.key_html(seen_on)), unsafe_allow_html=True)
        for group in sorted({e["dept"] for e in crew}):
            es = [e for e in crew if e["dept"] == group]
            st.markdown('<div class="ec pr"><div class="ec-h" style="margin-'
                        'top:6px"><span class="t">%s</span><span class="c">%d'
                        '</span></div></div>' % (html.escape(group), len(es)),
                        unsafe_allow_html=True)
            # 1 Dec (Shamroze: "office boy, janitorial ... check their
            # movement"): the group's work as the cameras saw it
            if group in employee_report.CREW_WORK:
                guarded("%s, work seen" % group, lambda es=es, g=group:
                        st.markdown(employee_report.crew_work_html(
                            mode, es, g), unsafe_allow_html=True))
            people_cards(es, CREW)
    elif chosen is not None:
        name, es = chosen
        st.button("← All departments", key="prod_back", on_click=_nav)
        st.markdown(pp.head_html(mode, name, es, known, seen_on),
                    unsafe_allow_html=True)
        people_cards(es, name)
        with st.expander("Hours by the attendance machines, to %s"
                         % (days[-1] if days else "their last day")):
            st.markdown(employee_report.dept_head(mode, name, es, office),
                        unsafe_allow_html=True)
    else:
        whole = [e for e in pp.order(pool, known)
                 if known[e["eid"]]["level"] == "full"]
        if whole:
            # 21 Dec: "jin ki ho gayi unke achay andaaz mein pesh karni hai"
            st.markdown(
                pp.heading(mode, "Whole day known", "%d people &middot; tap "
                           "one for the report card" % len(whole))
                + '<div class="%s">%s</div>' % (pp._cls(mode),
                                                pp.key_html(seen_on)),
                unsafe_allow_html=True)
            rows_ = [("prod_full_%s" % e["eid"], "Report card, %s" % e["name"],
                      pp.person_row(mode, e, known[e["eid"]]),
                      (e["dept"], e["eid"])) for e in whole]
            tap_list(rows_[:6])
            if len(rows_) > 6:
                with st.expander("The other %d" % (len(rows_) - 6)):
                    tap_list(rows_[6:])
        st.markdown(pp.heading(mode, "Departments", "%d &middot; tap one for "
                               "its people" % len(cards)),
                    unsafe_allow_html=True)
        lines = [("prod_card_%d" % i, "Open %s" % n,
                  pp.dept_row(mode, n, es, known), (n, None))
                 for i, (n, es, _) in enumerate(cards)]
        if crew:
            lines.append(("prod_card_crew", "Open support staff",
                          pp.crew_row(mode, crew, known), (CREW, None)))
        tap_list(lines)
        # 22 Dec: the day each team is in together (teams only, no person)
        guarded("Teams together", lambda: (
            lambda rows: rows and (st.markdown(pp.heading(
                mode, "When each team is in", "busiest weekday ringed"),
                unsafe_allow_html=True), st.markdown(
                    pp.together_html(mode, rows), unsafe_allow_html=True)))(
            pp.together(pool, today)))
        left = pp.waiting(pool, known)
        if left:
            with st.expander("Not fully known yet: %d people, and what each "
                             "waits for" % sum(len(n) for _, n in left)):
                st.markdown(pp.waiting_html(mode, left),
                            unsafe_allow_html=True)
        # 1 Dec (Shamroze: "as a CEO tum kuch faisle nahi le paoge"): the
        # week by the attendance machines -- teams only. Their export ends
        # 2 Dec, so since 21 Dec it stands under the cameras' days
        with st.expander("By the attendance machines, to %s"
                         % (days[-1] if days else "their last day")):
            guarded("This week in short", lambda: st.markdown(
                employee_report.ceo_brief_html(
                    mode, employee_report.ceo_brief(pool, days), campus),
                unsafe_allow_html=True))
            st.markdown(employee_report.workload_html(pool),
                        unsafe_allow_html=True)
        # 1 Dec (Shamroze: "something out of the box for productivity
        # visibility ... 140H"): everybody's day in one picture
        with st.expander("The campus day: everyone's day in one picture",
                         expanded=False):
            guarded("The campus day", lambda: st.markdown(
                employee_report.campus_day_html(
                    mode, pool + (crew if bu == all_bu else [])),
                unsafe_allow_html=True))
    rows = [{"Employee": e["name"], "Employee ID": e["id"],
             "Designation": e["role"],
             "Department": e.get("home_dept") or e["dept"],
             "Staff": "workforce (%s)" % e["dept"]
             if e.get("staff") == "workforce" else "office",
             "Business unit": e["bu"],
             "Presence": e["productivity"], "Attendance": e["attendance"],
             "Desk": e["desk"], "Activity": e["activity"],
             "On the computer, % of desk time": round(e["act"]["computer"])
             if e["act"] else None,
             "Phone + talking, % of desk time": round(e["act"]["talk_phone"])
             if e["act"] else None,
             "Desk days": e["desk_days"] or None, "Days in": e["days_in"],
             "Working days": e["of"],
             "Usual in": productivity_view._hhmm(e["usual_in"]).replace(
                 "&ndash;", ""),
             "Usual out": productivity_view._hhmm(e["usual_out"]).replace(
                 "&ndash;", ""),
             "Hours in the building, a day": round(e["hours"], 1)
             if e["hours"] is not None else None,
             "Measured by": e["measured"]}
            for e in sorted(emps, key=lambda e: (e["dept"],
                                                 -(e["productivity"] or 0)))]
    st.download_button(
        "Download every employee's presence (CSV)",
        pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
        file_name="%s_productivity_%s_to_%s.csv" % (
            campus.replace("/", ""), days[0], days[-1])
        if days else "%s_productivity.csv" % campus.replace("/", ""),
        mime="text/csv", key="productivity_csv")


productivity_section = (st.fragment(_productivity_part)
                        if hasattr(st, "fragment") else _productivity_part)


def show_productivity(mode, people, hours, now, campus="140-H"):
    """The laptop's Productivity: HR's export, the board's desks, the
    directory photos. `campus` one of PROGRESS_CAMPUSES (27 Nov: 141-C/D,
    whose desks no camera names yet -- the machines alone)."""
    import glob as _glob
    import attendance
    import desks_data
    import productivity_view
    prefix, other = PROGRESS_CAMPUSES.get(campus, (campus, ""))
    files = sorted(_glob.glob(os.path.join(attendance.FOLDER, "*.csv")))
    if not files:
        return
    stamp = tuple((f, os.path.getmtime(f)) for f in files)
    with st.spinner("Scoring every employee..."):
        rows, days = cached_attendance(stamp, prefix)
        roster = {attendance.code(r["employee_id"]): r
                  for r in desks_data.load_roster()}
        rows = [r for r in rows if r["eid"] in roster]
        ids = tuple(sorted(roster[r["eid"]]["employee_id"] for r in rows))
        photos = cached_photo_icons(
            os.path.getmtime(desks_data.ROSTER)
            if os.path.exists(desks_data.ROSTER) else 0, ids)
        import progress_data
        # 7 Dec: the days after the machines' export, as the faces saw them
        after = [d.strftime("%Y-%m-%d") for d in pd.date_range(
            pd.Timestamp(days[-1]) + pd.Timedelta(days=1),
            pd.Timestamp(now.strftime("%Y-%m-%d")))][-14:] if days else []
        emps = productivity_view.employees(
            rows, roster, people, hours, now, photos, campus=campus,
            nodesk=progress_data.latest_nodesk(
                now.strftime("%Y-%m-%d"), progress_data.nodesk_path(prefix)),
            # 16 Dec: with when -- the camera-only day (first / last face)
            faces=productivity_view.face_marks(after))
        try:
            visitors = attendance.visitors(prefix)
        except Exception:                                   # noqa: BLE001
            visitors = 0
    productivity_section(mode, emps, days, now.strftime("%d %b %H:%M"),
                         visitors, now, hours, campus, other)


def show_productivity_sent(mode, sent, people, hours, now, campus="140-H"):
    """The hosted page's Productivity: the rows the office laptop sent
    (names, IDs, directory-photo icons under cloud_names; never a camera
    picture) and the board's people."""
    import productivity_view
    if not sent or not sent.get("rows"):
        return
    rows = sent["rows"]
    roster = {r["eid"]: {"name": r.get("name", ""),
                         "employee_id": r.get("employee_id", ""),
                         "designation": r.get("designation", ""),
                         "department": r.get("department", ""),
                         "project": r.get("project", ""),
                         "photo": r.get("photo", "")}
              for r in rows + list(sent.get("board_people") or [])}
    emps = productivity_view.employees(rows, roster, people, hours, now,
                                       campus=campus,
                                       nodesk=sent.get("nodesk"),
                                       faces=sent.get("faces"))
    productivity_section(mode, emps, sent.get("days") or [],
                         now.strftime("%d %b %H:%M"),
                         int(sent.get("visitors") or 0), now, hours, campus,
                         PROGRESS_CAMPUSES.get(campus, ("", ""))[1])


def desk_scores(people, hours, now=None):
    """{employee code (no leading zeros): progress_view.period_score} for
    the board's people with an employee ID -- the desk score beside every
    employee's attendance (Shamroze, 25 Nov: a score for everybody)."""
    import progress_view
    out = {}
    for p in people or []:
        eid = str(p.get("employee_id") or "").strip()
        if not eid:
            continue
        try:
            s = progress_view.period_score(p, float(hours[0]),
                                           float(hours[1]), now)
        except Exception:                                   # noqa: BLE001
            s = None
        if s:
            out[eid.lstrip("0") or "0"] = s
    return out


def show_attendance(mode, hours, desk=None):
    """Every employee through 140-H's attendance machines (Shamroze, 25 Nov:
    HR's export, "sab daldo"): the usual over every working day, or one
    day's list -- one at a time. On this laptop only: it names everybody,
    and the export never leaves people/attendance/."""
    import glob as _glob
    import attendance
    import attendance_view
    import desks_data
    files = sorted(_glob.glob(os.path.join(attendance.FOLDER, "*.csv")))
    if not files:
        return
    stamp = tuple((f, os.path.getmtime(f)) for f in files)
    with st.spinner("Reading the attendance machines..."):
        rows, days = cached_attendance(stamp)
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    # Only the directory's people: a code it does not have is somebody
    # left out of it on purpose (Shamroze, 24 Nov) or not on the staff.
    left = sum(1 for r in rows if r["eid"] not in roster)
    rows = [r for r in rows if r["eid"] in roster]
    attendance_section(mode, rows, roster, days, hours, left, desk=desk)


def attendance_section(mode, rows, roster, days, hours, left=0,
                       where="this laptop only", desk=None):
    """The Attendance section, on the laptop or the hosted page: the usual
    or one day, one at a time; the usual with every employee's overall
    score (attendance, and the desk where a camera sees it) and a CSV of
    it to hand in."""
    import attendance_view
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h" '
                'style="margin-top:22px"><span class="t">Attendance, 140-H'
                '</span><span class="c">every employee through the machines '
                '&middot; %s to %s &middot; %s</span></div>'
                '</div>' % (days[0], days[-1], where) if days else "",
                unsafe_allow_html=True)
    usual_word = "Usual (every working day)"
    pick = st.selectbox("Attendance", [usual_word] + list(reversed(days)),
                        key="attendance_view", label_visibility="collapsed")
    if pick == usual_word:
        html = attendance_view.usual(mode, rows, roster, float(hours[0]),
                                     desk=desk)
    else:
        html = attendance_view.one_day(mode, rows, roster, pick,
                                       float(hours[0]))
    st.markdown(html, unsafe_allow_html=True)
    if pick == usual_word and rows:
        table = attendance_view.table(rows, roster, desk, float(hours[0]))
        st.download_button(
            "Download every employee's scores (CSV)",
            pd.DataFrame(table).to_csv(index=False).encode("utf-8-sig"),
            file_name="140-H_scores_%s_to_%s.csv" % (days[0], days[-1])
            if days else "140-H_scores.csv",
            mime="text/csv", key="attendance_csv")
    if left:
        st.caption("%d employee code(s) in the export that the directory does "
                   "not have are left out." % left)


def show_attendance_sent(mode, sent, hours, desk=None):
    """The hosted page's Attendance: what the office laptop sent (names
    and numbers, never a picture -- progress_data.attendance_payload)."""
    if not sent or not sent.get("rows"):
        return
    rows = sent["rows"]
    roster = {r["eid"]: {"name": r.get("name", ""),
                         "employee_id": r.get("employee_id", ""),
                         "designation": r.get("designation", ""),
                         "department": r.get("department", "")}
              for r in rows}
    attendance_section(mode, rows, roster, sent.get("days") or [], hours,
                       int(sent.get("left_out") or 0),
                       where="sent by the office laptop", desk=desk)


def show_desk_naming(mode, day):
    """Name the desks by hand (Shamroze, 24 Nov: "tum picture lete raho,
    Progress mein daalo, aage naam aur employee ID main daal dunga -- 100%
    match, phir track karte rehna"). One desk at a time -- the first try
    was a grid, where each picker sat under one picture and over the next
    ("konsi image ka konsa arha smjh nai araha"): the desk's pictures, big,
    the person sitting there in a yellow box (desk_watch.mark_seat), and
    beside them the directory, with the chosen person's directory photo to
    compare. A name given here stands above every guess, and the desk's
    days are that person's. The pictures are every day's, not only `day`'s.
    """
    import desks_data
    import progress_data
    path = desks_data.OUT
    if not os.path.exists(path):
        return
    stamp = tuple(os.path.getmtime(p) if os.path.exists(p) else 0
                  for p in (path, desks_data.SEATS_NAMED,
                            desks_data.SEAT_REVIEWS, desks_data.BY_GATE,
                            desks_data.DESK_NAMES))
    df, names = cached_desks(stamp)
    roster = desks_data.load_roster()
    if df.empty or not roster:
        return
    hand = desks_data.load_desk_names()
    first = df.drop_duplicates("code")
    rooms_of = dict(zip(first["code"], first["room"]))
    pictures = desks_data.all_desk_pictures()
    no_pic = sum(1 for c in rooms_of if not pictures.get(c))
    done = sum(1 for c in hand if c in rooms_of)
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">Name the desks</span><span class="c">'
                '%d of %d desks named &middot; one desk at a time: its '
                'pictures, the person sitting there in the yellow box, and '
                'who it is from the directory &middot; %d desk%s with no '
                'picture yet will come once somebody sits there'
                '</span></div></div>'
                % (done, len(rooms_of), no_pic, "" if no_pic == 1 else "s"),
                unsafe_allow_html=True)
    st.progress(min(1.0, done / float(max(1, len(rooms_of)))))
    rooms = sorted(set(rooms_of.values()))
    a, b = st.columns([3, 2])
    with a:
        room = st.selectbox("Room", [NAMING_ALL] + rooms, key="dn_room")
    with b:
        show = st.radio("Show", [NAMING_TODO, NAMING_EVERY], key="dn_show",
                        horizontal=True)
    todo_only = show == NAMING_TODO
    codes = desks_data.naming_list(rooms_of, pictures, hand, room, todo_only)
    scope = "%s|%s" % (room, show)
    if st.session_state.get("dn_scope") != scope:
        st.session_state["dn_scope"] = scope
        st.session_state["dn_at"] = 0
    options = [""] + ["%s · %s · %s" % (r["employee_id"], r["name"],
                                         r["designation"]) for r in roster]
    by_id = {o.split(" · ")[0]: o for o in options[1:]}
    person = {r["employee_id"]: r for r in roster}

    def move(step):
        st.session_state["dn_at"] = st.session_state.get("dn_at", 0) + step

    def save(code, advance):
        pick = st.session_state.get("dn_" + code) or ""
        if not pick:
            return
        eid, name = pick.split(" · ")[:2]
        desks_data.save_desk_name(code, eid, name)
        cached_desks.clear()
        if advance:              # "not named yet": the desk leaves the list
            move(1)

    def go_to(code):
        where = rooms_of[code]
        st.session_state["dn_room"] = where
        st.session_state["dn_show"] = NAMING_EVERY
        st.session_state["dn_scope"] = "%s|%s" % (where, NAMING_EVERY)
        every = desks_data.naming_list(rooms_of, pictures, {}, where, False)
        st.session_state["dn_at"] = every.index(code) if code in every else 0

    if not codes:
        st.success("Every desk with a picture%s is named. More come as "
                   "people sit at the others."
                   % ("" if room == NAMING_ALL else " in %s" % room))
    else:
        i = st.session_state.get("dn_at", 0) % len(codes)
        st.session_state["dn_at"] = i
        code = codes[i]
        now = hand.get(code)
        key = "dn_" + code
        if key not in st.session_state:
            st.session_state[key] = by_id.get(now[0], "") if now else ""
        pics = pictures[code]
        with st.container(border=True):
            top, back, skip = st.columns([6, 1, 1])
            with top:
                st.markdown("**Desk %d of %d** &nbsp;·&nbsp; %s &nbsp;·&nbsp; "
                            "`%s`%s" % (i + 1, len(codes), rooms_of[code], code,
                                        " &nbsp;·&nbsp; named **%s** (%s)"
                                        % (now[1], now[0]) if now else ""))
            with back:
                stretch(st.button, "◀ Back", key="dn_back", on_click=move,
                        args=(-1,))
            with skip:
                stretch(st.button, "Skip ▶", key="dn_skip", on_click=move,
                        args=(1,))
            left, right = st.columns([3, 2], gap="large")
            with left:
                stretch(st.image, pics[0],
                        caption=desks_data.picture_when(pics[0]))
                more = pics[1:4]
                if more:
                    for col, p in zip(st.columns(3), more):
                        with col:
                            stretch(st.image, p,
                                    caption=desks_data.picture_when(p))
            with right:
                st.markdown("**Who sits here?**  \nThe person in the yellow "
                            "box (older pictures: at the yellow ring). The "
                            "small pictures are the same desk at other hours "
                            "-- name the one who is there most. Type a name "
                            "or an employee ID.")
                guess = names.get(code, ("", "", ""))
                if guess[0] and not now:
                    st.caption("A guess (%s): %s -- pick them only if it is "
                               "them" % (guess[2], guess[0]))
                st.selectbox("Who sits here", options, key=key,
                             label_visibility="collapsed",
                             format_func=lambda o: o or
                             "Choose from the directory")
                pick = st.session_state.get(key) or ""
                if pick:
                    eid = pick.split(" · ")[0]
                    r = person.get(eid) or {}
                    icon = progress_data.photo_icon(eid, size=200)
                    ph, tx = st.columns([1, 2])
                    with ph:
                        if icon:
                            st.markdown('<img src="' + icon + '" alt="" '
                                        'style="width:100%;max-width:170px;'
                                        'border-radius:12px">',
                                        unsafe_allow_html=True)
                            st.caption("directory photo")
                    with tx:
                        st.markdown("**%s**  \nID %s  \n%s  \n%s"
                                    % (r.get("name", ""), eid,
                                       r.get("designation", ""),
                                       r.get("department", "")))
                stretch(st.button, "✓ Save, next desk", key="dn_save",
                        type="primary", disabled=not pick, on_click=save,
                        args=(code, not todo_only))
    named_here = sorted((c for c in hand
                         if c in rooms_of and room in (NAMING_ALL,
                                                       rooms_of[c])),
                        key=lambda c: (rooms_of[c], desks_data.desk_key(c)))
    if named_here:
        with st.expander("Named so far: %d%s -- open to change one"
                         % (len(named_here), "" if room == NAMING_ALL
                            else " in %s" % room)):
            for c in named_here:
                eid, nm = hand[c]
                x, y = st.columns([5, 1])
                with x:
                    st.markdown("`%s` · %s · **%s** · %s"
                                % (c, rooms_of[c], nm, eid))
                with y:
                    st.button("Change", key="dn_go_" + c, on_click=go_to,
                              args=(c,))


def show_seat_review(mode):
    """Who sits where, by face (seat_faces.py): each seat named today
    beside the directory photo of the person it was matched to, for a yes
    or a no -- the double check before a name counts (Shamroze, 24 Nov).
    Pictures from this laptop only."""
    import desks_data
    named = [r for r in desks_data.load_seats_named()
             if r.get("status") == "named"]
    if not named:
        return
    reviews = desks_data.load_reviews()
    try:
        import building
        rooms = building.cameras()
    except Exception:                                       # noqa: BLE001
        rooms = {}
    todo = [r for r in named
            if not reviews.get((r["recorder"], str(r["channel"]), str(r["x"]),
                                str(r["y"]), r["employee_id"]))]
    done = len(named) - len(todo)
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">Who sits where, by face</span><span class="c">'
                '%d seats named by their sitters&rsquo; faces against the '
                'directory &middot; %d checked &middot; a name counts once you '
                'say yes; seats seen from above stay unnamed</span></div></div>'
                % (len(named), done), unsafe_allow_html=True)

    def decide(r, verdict):
        desks_data.save_review(r["recorder"], r["channel"], r["x"], r["y"],
                               r["employee_id"], verdict)
        cached_desks.clear()
    for i in range(0, len(todo), 3):
        cols = st.columns(3)
        for col, r in zip(cols, todo[i:i + 3]):
            with col:
                a, b = st.columns(2)
                seat_pic = desks_data.seat_picture(r["recorder"],
                                                   r["channel"], r["x"],
                                                   r["y"])
                photo = os.path.join(desks_data.PHOTOS,
                                     "%s.jpg" % r["employee_id"])
                with a:
                    if seat_pic:
                        stretch(st.image, seat_pic, caption="at the seat")
                with b:
                    if os.path.exists(photo):
                        stretch(st.image, photo, caption="directory")
                room = rooms.get((r["recorder"], int(r["channel"])), "")
                st.caption("**%s** · %s · %s · %s ch%s · %s (by %s) · %s faces"
                           % (r["name"], r["employee_id"],
                              r.get("designation", ""), r["recorder"],
                              r["channel"], room and room or "", r["score"],
                              r["margin"], r["samples"]))
                k = "%s_%s_%s_%s_%s" % (r["recorder"], r["channel"], r["x"],
                                        r["y"], r["employee_id"])
                y, n = st.columns(2)
                with y:
                    stretch(st.button, "Yes, that is them", key="sfy_" + k,
                            on_click=decide, args=(r, "yes"))
                with n:
                    stretch(st.button, "No", key="sfn_" + k,
                            on_click=decide, args=(r, "no"))


def show_desks(mode, day):
    """Every desk at 140-H (Shamroze, 24 Nov: "140 ke sab employees ka --
    jo desk par baithte hain -- kaun kitni der baitha"): the chosen day,
    desk by desk, and each desk's usual week. On this laptop only: the
    names come from progress.yaml and the seats named by face."""
    import desks_data
    path = desks_data.OUT
    if not os.path.exists(path):
        return
    stamp = tuple(os.path.getmtime(p) if os.path.exists(p) else 0
                  for p in (path, desks_data.SEATS_NAMED,
                            desks_data.SEAT_REVIEWS, desks_data.BY_GATE,
                            desks_data.DESK_NAMES))
    df, names = cached_desks(stamp)
    if df.empty:
        return
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">Every desk at 140-H</span><span class="c">'
                '%d desks in %d rooms &middot; each regular seat of an office '
                'camera, by the same rules as the five &middot; a name only '
                'where it is known (the five; seats named by face, to '
                'confirm) &middot; two cameras of one room can show a desk '
                'twice</span></div></div>'
                % (df["code"].nunique(), df["room"].nunique()),
                unsafe_allow_html=True)
    rooms = ["All rooms"] + sorted(df["room"].unique())
    room = st.selectbox("Room", rooms, key="desks_room")
    one, usual = st.tabs(["That day", "The usual week"])
    with one:
        d = df[df["day"] == day]
        if room != "All rooms":
            d = d[d["room"] == room]
        if d.empty:
            st.caption("No desk watched on %s." % day)
        else:
            def col(name, k=1.0, nd=0):
                if name not in d.columns:
                    return None
                return (pd.to_numeric(d[name], errors="coerce") * k).round(nd)
            t = pd.DataFrame({
                "Room": d["room"], "Desk": d["code"],
                "Who": [names.get(c, ("", "", ""))[0] for c in d["code"]],
                "Employee ID": [names.get(c, ("", "", ""))[1]
                                for c in d["code"]],
                "First in": d["first"].dt.strftime("%H:%M"),
                "Last out": d["last"].dt.strftime("%H:%M"),
                "At the desk, h": col("desk_min", 1 / 60.0, 1),
                "Desk %": col("desk_pct", 100),
                "Computer %": col("computer_pct", 100),
                "Phone, min": col("phone_min"),
                "Talking, min": col("talking_min"),
                "Focus, h": col("focus_min", 1 / 60.0, 1),
                "Core hours %": col("core_pct", 100),
                "After hours, min": col("after_min"),
                "Breaks": d["breaks"],
                "Longest break, min": col("longest_break"),
                "Part of the day": d["part"]})
            t = t[t["First in"].notna()]
            st.caption("%d desks with somebody at them on %s -- computer and "
                       "phone only from 24 Nov, when every desk's activity "
                       "began to be read" % (len(t), day))
            stretch(st.dataframe, t.sort_values(["Room", "Desk"]),
                    hide_index=True)
            hours_cols = ["h%02d" % h for h in range(8, 23)]
            if all(c in d.columns for c in hours_cols):
                import plotly.graph_objects as go
                g = d.groupby("room")[hours_cols].sum()
                n = d.groupby("room")["code"].nunique()
                share = (g.div(n, axis=0) / 60.0).clip(0, 1)
                ink = "#c3c2b7" if mode == "dark" else "#52514e"
                fig = go.Figure(go.Heatmap(
                    z=(100 * share).round().values,
                    x=["%02d" % h for h in range(8, 23)],
                    y=list(share.index), zmin=0, zmax=100,
                    colorscale=[[0, "#e9e8e3" if mode != "dark" else
                                 "#262624"], [0.5, "#3987e5"],
                                [1, "#184f95" if mode != "dark" else
                                 "#b7d3f6"]],
                    hovertemplate="%{y} at %{x}:00 -- %{z}% of its desks "
                                  "occupied<extra></extra>",
                    colorbar=dict(title="% at desk")))
                fig.update_layout(height=40 + 28 * len(share),
                                  margin=dict(l=0, r=0, t=10, b=0),
                                  paper_bgcolor="rgba(0,0,0,0)",
                                  plot_bgcolor="rgba(0,0,0,0)",
                                  font=dict(color=ink))
                st.caption("Each room, hour by hour: the share of its desks "
                           "with somebody at them")
                st.plotly_chart(fig, use_container_width=True, theme=None,
                                config={"displaylogo": False,
                                        "scrollZoom": False})
    with usual:
        s = desks_data.summary(df, 7, names)
        if room != "All rooms":
            s = s[s["Room"] == room]
        stretch(st.dataframe, s, hide_index=True)


def pick_progress_day(days):
    """A row of the days kept (newest first), to look at any one of them
    (Shamroze, 23 Nov: "kal dekhna chahun, parson dekhna chahun").
    Returns the day chosen, YYYY-MM-DD, or None with no days."""
    if not days:
        return None
    import datetime as _dt

    def label(d):
        day = _dt.date.fromisoformat(d)
        today = _dt.datetime.now(PKT).date()
        if day == today:
            return "Today"
        if day == today - _dt.timedelta(days=1):
            return "Yesterday"
        return day.strftime("%a %d %b")
    return st.selectbox("Day", days, index=0, format_func=label,
                        key="progress_day")


def show_building(mode, people):
    """The building in 3D (Shamroze, 23 Nov: "pura 3D banao, kaun kahan
    ja raha hai"): the floors one above another, each employee where they
    are now and the way they went today -- building.yaml's schematic map,
    drawn from the numbers alone (codes and room names), so the hosted
    page can show it too."""
    import building
    import building_view
    b = building.load()
    if not b or not people:
        return
    # The twin with the five in it, where each is now.
    order = [p.get("code") for p in people]
    here = []
    for p in people:
        place, how = building_view.where_now(p)
        if place:
            # the first name on the laptop, the code on the hosted page
            here.append({"code": (p.get("name") or "").split(" ")[0]
                         or p.get("code", "?"), "place": place,
                         "how": how, "colour": building_view.colour(
                             p.get("code"), mode, order)})
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">The building now, with the five in it</span>'
                '<span class="c">a ball over each one&rsquo;s place: solid at '
                'the desk or seen there, faint &ldquo;?&rdquo; possibly; '
                'nobody drawn who is out or not seen since leaving the desk'
                '</span></div></div>', unsafe_allow_html=True)
    twin(mode, here, height=560)
    st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                '<span class="t">Where they are, and the way they went today'
                '</span><span class="c">the building floor by floor &middot; '
                'a filled dot is at the desk or seen there (by face, or '
                'confirmed); a ring is &ldquo;possibly&rdquo; &middot; the '
                'map is a sketch from the cameras, not a floor plan &middot; '
                'drag to turn it</span></div></div>', unsafe_allow_html=True)
    # scrollZoom off: the page must scroll past it, not zoom into it
    st.plotly_chart(building_view.figure(b, people, mode),
                    use_container_width=True, theme=None,
                    config={"displaylogo": False, "scrollZoom": False})
    for code, now_at, way in building_view.way_lines(people):
        st.caption("**%s** · %s · %s" % (code, now_at, way))


@st.cache_data(ttl=300, show_spinner=False)
def cached_desk_card(code, day, bucket, hours):
    """One desk nobody has named yet, worked out like an employee's card
    (progress_data.build for that desk alone): its day and its days, by
    place, and what desk_watch read there. `bucket` only keys the cache."""
    import desks_data
    import progress_data
    df = desks_data.load()
    g = df[df["code"] == code] if len(df) else df
    if not len(g):
        return None
    person = {"code": code, "name": "", "department": str(g["room"].iloc[0]),
              "recorder": str(g["recorder"].iloc[0]),
              "channel": int(g["channel"].iloc[0]),
              "seat": [float(g["x"].iloc[0]), float(g["y"].iloc[0])],
              "since": progress_data.DESK_SINCE,
              "activity": progress_data.DESK_ACTIVITY,
              "why": "desk %s, its sitter not named yet" % code}
    got = progress_data.build({"people": [person], "auto_desks": False}, day,
                              hours)
    return got[0] if got else None


def show_report_card(mode, people, hours, now, day=None):
    """One employee's report card (Shamroze, 24 Nov: "ek employee ka ...
    report card uski aaj ke din ki", the day from-to, "average ka option
    bhi"): who, and today or a usual day -- one at a time, the way he
    follows best -- drawn by progress_view.report(). On the office laptop
    every desk of 140-H is in the list too (Shamroze, 24 Nov: "sare
    employees ki productivity"), its sitter's name once it is known."""
    import progress_view
    if not people:
        return
    named = sorted(people, key=lambda p: (not p.get("name"),
                                          progress_view.who(p)))
    codes = [p.get("code", "?") for p in named]
    label = {p.get("code", "?"): "%s%s" % (
        progress_view.who(p), (" · %s" % p["department"])
        if p.get("department") else "") for p in named}
    if day:
        import desks_data
        df = desks_data.load()
        seen = set(codes)

        def seats_of(p):
            # the employee's desk on every camera that sees it (also:) --
            # 25 Nov: P13's main camera became ch 25, and her ch 23 desk
            # came back as a desk of its own, her twice in the list
            out = [(p.get("recorder"), int(p.get("channel") or 0),
                    p.get("seat"))] if p.get("seat") else []
            for a in p.get("also") or []:
                try:
                    out.append((a[0], int(a[1]), (a[2], a[3])))
                except (IndexError, TypeError, ValueError):
                    pass
            return out

        def theirs(g):
            # a listed employee's own desk is theirs, not a desk unnamed
            rec, ch = str(g["recorder"].iloc[0]), int(g["channel"].iloc[0])
            x, y = float(g["x"].iloc[0]), float(g["y"].iloc[0])
            return any((r, c) == (rec, ch)
                       and (float(s[0]) - x) ** 2 + (float(s[1]) - y) ** 2
                       <= 60.0 ** 2
                       for p in named for r, c, s in seats_of(p))
        for code, g in (sorted(df.groupby("code"),
                               key=lambda kv: (str(kv[1]["room"].iloc[0]),
                                               desks_data.desk_key(kv[0])))
                        if len(df) else []):
            if code not in seen and not theirs(g):
                codes.append(code)
                label[code] = "Desk %s · %s (name not known yet)" % (
                    code, g["room"].iloc[0])
    left, right = st.columns([3, 2])
    pick = left.selectbox("Report card (%d)" % len(codes), codes,
                          key="progress_report_who",
                          format_func=lambda c: label.get(c, c))
    view = right.radio("Show", progress_view.REPORT_VIEWS, horizontal=True,
                       key="progress_report_view")
    p = next((x for x in named if x.get("code") == pick), None)
    if p is None:
        with st.spinner("Working out desk %s..." % pick):
            p = cached_desk_card(pick, day, _to_5min(now).isoformat(),
                                 tuple(hours))
        if p is None:
            st.info("No days kept for desk %s yet." % pick)
            return
    local = now.tz_convert(PKT).tz_localize(None)
    st.markdown(progress_view.report_block(mode, p, view, float(hours[0]),
                                           local, float(hours[1]),
                                           named), unsafe_allow_html=True)


PROGRESS_MORE = "Behind the scores: desk cameras, every desk, attendance"
PROGRESS_TOOLS = "Naming tools and videos (this laptop)"


def show_monitor(df, now):
    """Monitor (27 Nov): one campus on one screen, as monitor_view draws
    it, from what the other pages already work out -- the AC ledger, the
    cameras' AC now, the campus's people, the meters' days."""
    import analysis_view as av
    import campus_view
    import energy_rooms as er
    import energy_view as ev
    import live_ac
    import monitor_view
    mode = LINK_BASE.get("theme") or "dark"
    local = now.tz_convert(PKT)
    midnight = local.normalize()

    def _iso(t):
        return pd.Timestamp(t).tz_convert("UTC").isoformat()
    try:
        today_rows = cached_ledger(_iso(midnight), _iso(_to_5min(local)),
                                   campus)
        yday_rows = cached_ledger_past(_iso(midnight - pd.Timedelta(days=1)),
                                       _iso(midnight), campus)
    except psycopg2.Error:
        today_rows, yday_rows = [], []
    t, y = er.totals(today_rows), er.totals(yday_rows)
    win = av.peak_window(assumptions)
    hour = local.hour + local.minute / 60.0
    rate = float(assumptions.get("peak_rs_per_kwh" if win[0] <= hour < win[1]
                                 else "tariff_rs_per_kwh", 67) or 67)
    read = campus_view.calibrated_counts()
    items = live_ac.rows(df, read)
    running = [r for r in items if r["state"] == "on"]
    figures = front_figures(campus)
    # the meters' days, as the Energy page counts them
    days = []
    try:
        meters, readings, _ = load_meters()
        codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
        mine = meters[meters["code"].isin(codes)] if len(meters) else meters
        if len(mine):
            ds = ev.day_series(readings[readings["meter"].isin(codes)], mine,
                               load_solar())
            for _, r in ds.tail(10).iterrows():
                g = [r.get(c) for c in mine["code"]]
                whole = all(v is not None and pd.notna(v) for v in g) and \
                    not any(bool(r.get(c + "_part")) for c in mine["code"])
                sol = r.get("solar")
                days.append((pd.Timestamp(r["day"]).strftime("%a %d"),
                             sum(float(v) for v in g) if whole else None,
                             float(sol) if sol is not None and pd.notna(sol)
                             else None))
    except psycopg2.Error:
        pass
    whole_days = [d for d in days if d[1] is not None]
    silent = figures.get("silent") or []
    all_units = int(df.loc[df["has_unit"], "ac_count"].sum())
    read_n = sum(n for room_name, n in read.items()
                 if room_name in set(df["room"]))
    m = {
        "campus": campus, "when": when, "live": healthy,
        "live_text": live_text,
        "ac_kw": sum(r["kw"] for r in running),
        "units_on": sum(r["counted"] for r in running),
        "units_readable": sum(r["seen"] for r in items), "rate": rate,
        "people_now": figures.get("inside_now"),
        "people_curve": figures.get("curve_in"),
        "peak": figures.get("peak"),
        "rooms_busy": figures.get("rooms_busy"),
        "rooms_total": figures.get("rooms_total"),
        "ac_today_rs": t["rs"], "ac_today_waste": t["waste_rs"],
        "ac_yday_rs": y["rs"], "hourly": er.hourly(today_rows),
        "hourly_yday": er.hourly(yday_rows) if yday_rows else None,
        "now_hour": local.hour,
        "days": whole_days[-8:],
        "status": [
            (healthy, "The loop", live_text),
            # 3 Dec (Q2): a silent loop is never "every room answering"
            (healthy and not silent, "Cameras",
             "not reporting: %s" % live_text if not healthy else
             "every watched room answering" if not silent
             else "%d room%s silent: %s" % (
                 len(silent), "" if len(silent) == 1 else "s",
                 html.escape(", ".join(e["name"] for e in silent[:3])))),
            (None if not all_units else True, "AC units read by a camera",
             "%d of %d; the rest estimated from people" % (read_n,
                                                          all_units)),
            (bool(whole_days) if days else None, "Meter readings",
             ("last whole day %s" % whole_days[-1][0]) if whole_days else
             "none for this campus yet"),
        ],
    }
    st.markdown(monitor_view.page(mode, m, ev.SERIES[mode]),
                unsafe_allow_html=True)


def show_today(df, now):
    """Today (1 Dec, Shamroze with ChatGPT's brief as the benchmark: "as a
    CEO tum kuch faisle nahi le paoge"): one screen -- people in, empty rooms
    whose AC wants checking, people sitting with it off, cameras down, and
    whether the data is fresh -- and a short "Do now". today_view draws it
    from the Overview's own grades, so the pages never disagree."""
    import analysis_view as av
    import campus_view
    import energy_view as ev
    import live_ac
    import today_view
    local = now.tz_convert(PKT)
    win = av.peak_window(assumptions)
    hour = local.hour + local.minute / 60.0
    rate = float(assumptions.get("peak_rs_per_kwh" if win[0] <= hour < win[1]
                                 else "tariff_rs_per_kwh", 67) or 67)
    # 3 Dec: at the ledger's own rate -- rated kW x ac_duty (the compressor
    # cycles) -- so "about Rs X an hour" is the AC ledger's rupees, not twice
    duty = float(assumptions.get("ac_duty", 1) or 1)
    kw_on = {r["room"]: r["kw"] * duty for r in live_ac.rows(
        df, campus_view.calibrated_counts()) if r["state"] == "on"}
    figures = front_figures(campus)
    meters_today = None
    try:
        meters, readings, _ = load_meters()
        codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
        mine = [c for c in meters["code"] if c in codes] if len(meters) else []
        if mine:
            lasts = [ev.last_reading(readings, c) for c in mine]
            meters_today = all(
                v is not None and v[1].tz_convert(PKT).date() == local.date()
                for v in lasts)
    except psycopg2.Error:
        pass
    attendance_h = None
    try:
        got = cached_presence(local.strftime("%Y-%m-%d %H:")
                              + "%02d" % (local.minute // 5 * 5),
                              local.strftime("%Y-%m-%d")).get(campus)
        if got and got.get("as_of") is not None:
            t = pd.Timestamp(got["as_of"])
            t = t.tz_localize(PKT) if t.tzinfo is None else t
            attendance_h = max(0.0, (now - t).total_seconds() / 3600.0)
    except Exception:                                       # noqa: BLE001
        pass
    # what changed since yesterday (the brief's D1.3): the AC ledger today
    # so far against yesterday up to the same clock
    changed = []
    try:
        import energy_rooms as er
        midnight = local.normalize()
        to = _to_5min(local)

        def _iso(t):
            return pd.Timestamp(t).tz_convert("UTC").isoformat()
        changed = today_view.since_yesterday(
            er.totals(cached_ledger(_iso(midnight), _iso(to), campus)),
            er.totals(cached_ledger(_iso(midnight - pd.Timedelta(days=1)),
                                    _iso(to - pd.Timedelta(days=1)), campus)))
    except Exception:                                       # noqa: BLE001
        pass
    # the night's own work (night_jobs.py), on the laptop only
    night = None
    try:
        import json as _json
        with open(os.path.join("people", "night_jobs_last.json"),
                  encoding="utf-8") as fh:
            night = _json.load(fh)
    except (OSError, ValueError):
        pass
    s = today_view.summary(
        df.to_dict("records"), rate, kw_on=kw_on,
        people_now=figures.get("inside_now"), last_pass_min=beat_age,
        meters_today=meters_today, attendance_h=attendance_h, night=night,
        changed=changed)
    st.markdown(today_view.page(mode, s, campus, when, views=ac_views()),
                unsafe_allow_html=True)
    guarded("When rooms empty", lambda: show_emptying(mode, df, now))
    # 1 Dec (Shamroze: "in 2 floors ne itni bijli chalai ... expected units,
    # previous, 2024 aur 25"): the meters in one small table
    def _power():
        p = today_power(df, now)
        if p:
            st.markdown(today_view.power_html(mode, p, campus),
                        unsafe_allow_html=True)
    guarded("Electricity", _power)
    # 9 Dec: the water tank's board (water_tank.py; tank/latest.json, this
    # laptop only until its table is made)
    def _tank():
        import water_tank
        if str(campus).startswith(water_tank.CAMPUS):
            st.markdown(today_view.tank_html(mode, water_tank.card(
                local.tz_localize(None).to_pydatetime())),
                unsafe_allow_html=True)
    guarded("Water tank", _tank)
    # The doors to the detail, one tap each.
    cols = st.columns(3)
    for col, (label, target) in zip(cols, (("Rooms now", "Overview"),
                                           ("Energy & meters", "Energy"),
                                           ("Camera health", "Camera health"))):
        stretch(col.button, label, key="today_" + target, on_click=_go,
                args=(target,))
    # 1 Dec (Shamroze: "creative dept me employee itne bje ata ... maintenance
    # ka kaam krna h to idea hojaega"): each team's usual hours, and the
    # quiet window round them
    dh = cached_dept_hours(local.strftime("%Y-%m-%d %H")).get(campus)
    if dh:
        st.markdown(today_view.hours_html(mode, dh, campus),
                    unsafe_allow_html=True)
    # 3 Dec: for an emergency, the people on each floor now (counts only)
    try:
        import floors_view
        # 9 Dec (audit): only the building's rooms -- the car park, gate
        # and street went under "Not placed on a floor yet", so this said
        # 114 people while the card above said 91. Outside is said apart.
        rows = df.to_dict("records")
        out = [r for r in rows if r.get("zone") in overview.OUTSIDE_ZONES]
        counts = today_view.headcount(
            [r for r in rows if r.get("zone") not in overview.OUTSIDE_ZONES],
            floors_view.floor_of, floors_view.ORDER)
        outside = sum(c[1] for c in today_view.headcount(
            out, lambda r: "Outside", None))
        with st.expander("Emergency: people on each floor now"):
            st.markdown(today_view.headcount_html(mode, counts, beat_age,
                                                  outside=outside),
                        unsafe_allow_html=True)
    except Exception:                                       # noqa: BLE001
        pass


FM_VIEW = "AI Facility Manager"


@st.cache_data(ttl=600, show_spinner=False)
def show_facility_manager(df, now):
    """AI Facility Manager (3 Dec, the product master prompt's Phase 1):
    the campus's issues ranked, each with its evidence, source, confidence
    and whose job it is; the costs; the building's health by dimension;
    what changed since yesterday. On the office laptop each issue's history
    and status live in issues/register.json (issue_register): management
    marks it reviewed, assigned, resolved or dismissed behind the
    management password. The hosted page reads only: it shows every issue
    and says where the statuses are kept."""
    import facility_manager as fm
    import issue_register as ir
    import progress_data
    local = now.tz_convert(PKT)
    day = local.strftime("%Y-%m-%d")
    with st.spinner("Looking through the campus ..."):
        issues, health, waste, fresh = fm_issues(df, now)
    hosted = not os.path.exists(progress_data.CONFIG)
    states, cmp_ = None, {}
    if not hosted:
        try:
            reg = ir.load()
            # today's issues recorded; resolved ones the rules have not
            # found again for VERIFY_DAYS checked days verified (Phase 4)
            changed = ir.observe(reg, issues, day)
            if ir.verify(reg, day) or changed:
                ir.save(reg)
            states = {i["key"]: ir.view(reg, i["key"], day) for i in issues}
            cmp_ = ir.compare(reg, [i["key"] for i in issues], day) or {}
        except OSError:
            states = None
    cmp_ = dict(cmp_ or {}, **waste)
    b = fm.build(issues, states=states, compare=cmp_, health_=health,
                 freshness=fresh)
    st.markdown(fm.page(mode, b, campus, when, hosted=hosted),
                unsafe_allow_html=True)
    if hosted or not issues:
        return
    # the Facility Action Centre (Phase 4): the stages, work orders and
    # their due dates; the open work orders as a file Odoo could import
    try:
        reg = ir.load()
        board = ir.action_centre(reg, day)
        st.markdown(fm.action_html(mode, board, day), unsafe_allow_html=True)
        rows = ir.odoo_rows(reg)
        if rows:
            import csv as _csv
            import io
            buf = io.StringIO()
            w = _csv.DictWriter(buf, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
            st.download_button("Work orders for Odoo (CSV, not sent)",
                               buf.getvalue().encode("utf-8"),
                               file_name="work_orders_%s.csv" % day,
                               mime="text/csv")
    except OSError:
        pass
    # the facility agent (fm_agent_view, 10 Dec): drafts only, a person
    # approves; guarded -- it can never break the tab
    try:
        import fm_agent
        import fm_agent_view
        fm_agent_view.section(
            st, issues, df, now, unlocked=bool(
                st.session_state.get("mgmt_in")
                or st.session_state.get("progress_in")),
            model=fm_agent.pick_model())
    except Exception as err:                                # noqa: BLE001
        st.caption("Facility agent unavailable: %s" % type(err).__name__)
    # management's decision on one issue at a time, saved only on the
    # button (Shamroze, 24 Nov: one item at a time, never a grid)
    with st.expander("Update an issue (management)"):
        wanted = _setting("MANAGEMENT_PASSWORD") or \
            _setting("PROGRESS_PASSWORD")
        if not wanted:
            st.caption("No management password is set: statuses are locked.")
            return
        if not (st.session_state.get("mgmt_in")
                or st.session_state.get("progress_in")):
            if password_door(mode, "fm_door", "Update an issue",
                             "Management marks an issue reviewed, assigned, "
                             "resolved or dismissed. The management "
                             "password.", wanted, button="Open"):
                st.session_state["mgmt_in"] = True
                st.rerun()
            return
        titles = {i["key"]: "%s  [%s]" % (i["title"], i["state"]["status"])
                  for i in b["issues"]}
        key = st.selectbox("Issue", list(titles), format_func=titles.get,
                           key="fm_issue")
        reg = ir.load()
        e = ir.view(reg, key, day) or {}
        st.caption("Approval level: %s%s%s" % (
            e.get("level", "-"),
            " -- needs 'approved' before a work order"
            if e.get("level") in ("Critical", "High-cost") and
            not e.get("approved") else "",
            (" · work order %s, due %s%s" % (e["wo"], e.get("due"),
                                             " (overdue)" if e.get("overdue")
                                             else "")) if e.get("wo") else ""))
        with st.form("fm_status", border=False, enter_to_submit=False):
            status = st.radio("Status", ir.STATUSES, horizontal=True,
                              index=ir.STATUSES.index(e.get("status", "open")),
                              key="fm_status_pick")
            assignee = st.text_input("Assigned to (for 'assigned': makes "
                                     "the work order)",
                                     value=e.get("assignee", ""),
                                     key="fm_assignee")
            note = st.text_area("Note", value="", key="fm_note",
                                placeholder="What was done or decided")
            by = st.text_input("Your name, for the record", value="",
                               key="fm_by")
            saved = st.form_submit_button("Save", type="primary")
        if saved:
            if status == "assigned" and not assignee.strip():
                st.error("Say who it is assigned to.")
            else:
                reg = ir.load()
                if key in reg.get("issues", {}):
                    try:
                        ir.set_status(reg, key, status, note=note,
                                      assignee=assignee, by=by,
                                      at=local.strftime("%Y-%m-%d %H:%M"))
                    except ValueError as err:
                        st.error(str(err).capitalize() + ".")
                    else:
                        ir.save(reg)
                        st.success("Saved: %s." % status)
                        st.rerun()
        log = e.get("log") or []
        if log:
            st.caption("This issue's record (newest first)")
            stretch(st.dataframe, pd.DataFrame(list(reversed(log)))[
                ["at", "by", "from", "to", "assignee", "note"]],
                hide_index=True)


ASSETS_VIEW = "Assets"
# The WhatsApp operations register (3 Dec night): the groups' exports read
# into whatsapp/ops.sqlite on the office laptop -- names in it, so never on
# the hosted page, and the tab is only where the file is.
WA_VIEW = "WhatsApp Ops"
WA_DB = os.path.join("whatsapp", "ops.sqlite")


@st.cache_data(ttl=600, show_spinner=False)
def cached_wa(stamp):
    """The register worked out (wa_store.derive), once per change of the
    database file (stamp: its time of change)."""
    import wa_store as ws
    con = ws.connect(WA_DB)
    try:
        return ws.derive(con)
    finally:
        con.close()


def wa_derived():
    if not os.path.exists(WA_DB):
        return None
    try:
        return cached_wa(os.path.getmtime(WA_DB))
    except Exception:                                       # noqa: BLE001
        return None


def show_wa_ops(df, now):
    """WhatsApp Ops (3 Dec night, the local operations bot's first phase):
    the facilities groups' complaints, jobs done, generator, diesel and
    readings as a register -- read from their exports, understood on this
    laptop, nothing sent. A person settles what the rules could not, one
    message at a time, behind the management password."""
    import wa_chat as wc
    import wa_ops
    import wa_outbox as wo
    import wa_store as ws
    d = wa_derived()
    if d is None:
        st.info("The WhatsApp operations register lives on the office "
                "laptop.")
        return
    cfg = wa_ops.load_config()
    con = ws.connect(WA_DB)
    try:
        newest = con.execute("SELECT max(ts) FROM messages").fetchone()[0]
        box = con.execute("SELECT status, count(*) FROM outbox GROUP BY "
                          "status").fetchall()
    finally:
        con.close()
    health = {"newest": newest[:16] if newest else None,
              "mode": cfg.get("mode"), "paused": wo.paused(cfg),
              "groups": cfg.get("groups"),
              "model": "%s, %s" % (wc.MODEL, "answering" if
                                   wc.llm_available(timeout=1)
                                   else "not answering"),
              "outbox": ", ".join("%s %d" % tuple(r) for r in box)}
    st.markdown(wa_ops.page(mode, d, health, campus, when),
                unsafe_allow_html=True)
    import io
    buf = io.BytesIO()
    wa_ops.report(d, buf, cfg.get("groups"))
    st.download_button("Download the Excel register", buf.getvalue(),
                       file_name="FM_register_%s.xlsx"
                       % now.tz_convert(PKT).strftime("%Y-%m-%d"),
                       mime="application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet")
    if not d["review"]:
        return
    with st.expander("For a person: %d message%s the rules could not "
                     "settle" % (len(d["review"]), "" if len(d["review"]) == 1
                                 else "s")):
        wanted = _setting("MANAGEMENT_PASSWORD") or \
            _setting("PROGRESS_PASSWORD")
        if not wanted:
            st.caption("No management password is set: decisions are "
                       "locked.")
            return
        if not (st.session_state.get("mgmt_in")
                or st.session_state.get("progress_in")):
            if password_door(mode, "wa_door", "Settle a message",
                             "A person decides what a message is when the "
                             "rules cannot. The management password.",
                             wanted, button="Open"):
                st.session_state["mgmt_in"] = True
                st.rerun()
            return
        r = d["review"][0]
        st.markdown("**%s** &middot; %s &middot; %s" % (
            r["ts"].strftime("%d %b %H:%M"), html.escape(r["grp"] or ""),
            html.escape(r["sender"] or "")))
        st.markdown("> %s" % html.escape(r["text"]).replace("\n", "  \n> "))
        st.caption("Why it waits: %s" % r["reason"])
        options = ["It closes %s" % c for c in r["candidates"]] + [
            "A new complaint", "Not operational", "Ignore"]
        with st.form("wa_decide", border=False, enter_to_submit=False):
            pick = st.radio("What is it?", options, key="wa_pick")
            by = st.text_input("Your name, for the record", key="wa_by")
            saved = st.form_submit_button("Save", type="primary")
        if saved:
            con = ws.connect(WA_DB)
            try:
                if pick.startswith("It closes "):
                    ws.decide(con, r["msg_id"], "resolution",
                              pick.replace("It closes ", ""), by)
                elif pick == "A new complaint":
                    ws.decide(con, r["msg_id"], "complaint", None, by)
                elif pick == "Not operational":
                    ws.decide(con, r["msg_id"], "general", None, by)
                else:
                    ws.decide(con, r["msg_id"], "ignore", None, by)
            finally:
                con.close()
            st.success("Saved.")
            st.rerun()


@st.cache_data(ttl=600, show_spinner=False)
def cached_unit_book(path="ac_units.yaml"):
    """ac_units.yaml's units by room (asset_intel.unit_book), read as YAML
    -- not through ac_detect, which brings in OpenCV (not on the hosted
    page)."""
    import asset_intel as ai
    try:
        data = (yaml.safe_load(open(path, encoding="utf-8")) or {}).get(
            "rooms") or {}
    except OSError:
        data = {}
    return ai.unit_book(data)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_asset_register(campus_):
    """The 3D's asset register for a campus (maintenance.register): its
    rows, and {room: [AC asset IDs]}."""
    import maintenance
    rows = maintenance.register(campus_)
    ids = {}
    for r in rows:
        if r.get("asset_type") == "Air conditioner":
            ids.setdefault(r["room"], []).append(r["asset_id"])
    return rows, ids


def asset_profiles(df, now, days=None):
    """Every AC room of this campus as an asset profile with its attention
    score (asset_intel.ac_profiles) -- from rooms.yaml, ac_units.yaml, the
    ledger's last whole days and the latest pass."""
    import asset_intel as ai
    local = now.tz_convert(PKT)
    if days is None:
        try:
            days = week_ledgers(local, campus)
        except psycopg2.Error:
            days = []
    cfg = load_rooms_config()
    rooms_ = cfg[cfg["campus"] == campus].to_dict("records")
    live = {}
    for _, r in df.iterrows():
        u = r.get("ac_units_on", None)
        live[r["room"]] = {
            "ac_state": r.get("ac_state") if r.get("ac_state") in ("on", "off")
            else None,
            "units_on": int(u) if u is not None and pd.notna(u) else None}
    try:
        _, ids = cached_asset_register(campus)
    except Exception:                                       # noqa: BLE001
        ids = {}
    profiles = ai.ac_profiles(
        rooms_, cached_unit_book(), days,
        float(assumptions.get("ac_duty", 1) or 1),
        float(assumptions.get("tariff_rs_per_kwh", 67) or 67), live, ids)
    # the AC's maintenance history, as the facilities groups reported it
    # (WhatsApp Ops, laptop only: never on the hosted page)
    d = wa_derived()
    if d:
        import wa_ops
        hist = wa_ops.room_history(d, cfg[["room", "campus", "floor"]]
                                   .to_dict("records"))
        for p in profiles:
            p["history"] = [e for e in hist.get(p["room"], [])
                            if e["category"] in ("HVAC", None)]
    return profiles


def energy_assets(df):
    """The solar array (rooms.yaml's assumptions) and this campus's meters
    (label, what they cover, sanctioned load; never an account number), with
    each meter's usual day from its readings."""
    out = []
    if campus == "140-H" and assumptions.get("solar_kw"):
        out.append({"name": "Solar array", "value": "%g kW" % float(
            assumptions["solar_kw"]), "note": "since %s, in full from %s; "
            "behind the ground floor + basement meter" % (
                assumptions.get("solar_since", "?"),
                assumptions.get("solar_full_from", "?"))})
    try:
        meters, readings, _ = load_meters()
    except psycopg2.Error:
        return out
    codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
    import meters_view
    daily = meters_view.daily_units(readings) if len(readings) else None
    for _, m in meters.iterrows():
        if m["code"] not in codes:
            continue
        usual = None
        if daily is not None and len(daily):
            d = daily[(daily["meter"] == m["code"]) & (daily["hours"] >= 12)]
            if len(d):
                usual = float((d["units"] / d["hours"] * 24.0).tail(14)
                              .median())
        bits = [str(m.get("covers") or "")]
        if pd.notna(m.get("sanctioned_kw")):
            bits.append("sanctioned %g kW" % float(m["sanctioned_kw"]))
        if bool(m.get("behind_solar")):
            bits.append("behind the solar array")
        out.append({"name": "Meter: %s" % m.get("label", m["code"]),
                    "note": "; ".join(b for b in bits if b),
                    "value": ("about %s units a day" % format(
                        int(round(usual)), ",")) if usual else "no usual yet"})
    return out


def show_assets(df, now):
    """Assets (3 Dec, the product master prompt's Phase 2): every AC room as
    an asset -- its units, what a camera reads of them, its measured use and
    an attention score with its factors -- the energy assets, and the 3D's
    full register with the maintenance fields Odoo will fill (never made
    up)."""
    import asset_intel as ai
    with st.spinner("Reading the air conditioners' last days ..."):
        profiles = asset_profiles(df, now)
    try:
        reg_rows, _ = cached_asset_register(campus)
    except Exception:                                       # noqa: BLE001
        reg_rows = []
    s = ai.summary(profiles, reg_rows)
    st.markdown(ai.page(mode, profiles, s, campus, when, energy_assets(df)),
                unsafe_allow_html=True)
    if not reg_rows:
        return
    st.markdown("#### The register: every asset in the 3D")
    st.caption("Its IDs are the 3D's. The maintenance fields stay empty "
               "until Odoo is connected: nothing here is made up.")
    frame = pd.DataFrame(reg_rows)
    kinds = ["All"] + sorted(frame["asset_type"].unique())
    pick = st.selectbox("Type", kinds, key="asset_type_pick")
    if pick != "All":
        frame = frame[frame["asset_type"] == pick]
    shown = frame[["asset_id", "asset", "asset_type", "count", "room",
                   "floor", "source", "maintenance_source"]].rename(columns={
                       "asset_id": "Asset ID", "asset": "Asset",
                       "asset_type": "Type", "count": "Count", "room": "Room",
                       "floor": "Floor", "source": "Listed from",
                       "maintenance_source": "Maintenance"})
    stretch(st.dataframe, shown, hide_index=True)
    st.download_button("Download the register (CSV)",
                       frame.to_csv(index=False).encode("utf-8"),
                       file_name="assets_%s.csv" % str(campus).replace(
                           "/", "-"), mime="text/csv")


SIM_VIEW = "Simulator"


@st.cache_data(ttl=600, show_spinner=False)
def cached_episodes(campus_, bucket):
    """Every stretch of the history (28 days) in which a room of the campus
    was empty with its unit SEEN running (proof.episodes; units a camera
    reads, alerts on), and the days the history covers. bucket: ten
    minutes."""
    import campus_view
    import empty_view as evw
    import proof
    now = pd.Timestamp.now(tz="UTC")
    month = load_history()
    if month.empty:
        return [], 0.0
    cfg = load_rooms_config()
    cfg = cfg[cfg["campus"] == campus_]
    read = campus_view.calibrated_counts()
    names = [r["room"] for _, r in cfg.iterrows()
             if read.get(r["room"]) and r.get("alerts", True)]
    first = month["timestamp"].min()
    alive = evw.watched(load_beats(first, now), first, now)
    eps = proof.episodes(month, names, now, alive)
    days = max(1.0, (now - first).total_seconds() / 86400.0)
    return [{"room": e["room"], "minutes": float(e["minutes"])}
            for e in eps], days


def show_simulator(df, now):
    """Scenario Simulator (3 Dec night, the master prompt's Phase 5): an AC
    policy, a tariff change and workforce growth, each against what was
    recorded -- always labelled a simulation, never written anywhere."""
    import simulator as sim
    local = now.tz_convert(PKT)
    st.markdown("#### Scenario simulator")
    st.caption("What would happen if ... -- worked out from this campus's "
               "own recorded figures. Nothing here is a reading, and nothing "
               "is saved.")
    c1, c2, c3 = st.columns(3)
    off_after = c1.number_input("AC off within (minutes) of a room going "
                                "empty", 5, 240, 15, step=5, key="sim_off")
    tariff_pct = c2.number_input("Tariff change (%)", -50, 100, 10, step=5,
                                 key="sim_tariff")
    add = c3.number_input("New employees", 0, 1000, 20, step=5,
                          key="sim_add")
    with st.spinner("Reading the last weeks ..."):
        notes = []
        try:
            eps, days = cached_episodes(campus, _to_5min(now).strftime(
                "%Y-%m-%d %H:") + str(local.minute // 10))
        except psycopg2.Error as e:
            eps, days = [], 0.0
            notes.append("The AC policy needs the last weeks' history, which "
                         "the database did not give just now (%s); reload in "
                         "a minute." % type(e).__name__)
        cfg = load_rooms_config()
        duty = float(assumptions.get("ac_duty", 1) or 1)
        kw = {r["room"]: float(r.get("unit_kw") or 1.2) * duty
              for _, r in cfg.iterrows()}
        rate = float(assumptions.get("tariff_rs_per_kwh", 67) or 67)
        ac = sim.ac_policy(eps, off_after, kw, rate, days)
        tf = None
        try:
            meters, _readings, bills = load_meters()
            codes = set(df["meter"].dropna()) if "meter" in df.columns \
                else set()
            label = dict(zip(meters["code"], meters["label"])) \
                if len(meters) else {}
            latest = []
            if len(bills):
                for code, b in bills[bills["meter"].isin(codes)].groupby(
                        "meter"):
                    b = b.sort_values("period_end").iloc[-1]
                    latest.append({"meter": label.get(code, code),
                                   "period": str(b.get("month") or
                                                 b["period_end"])[:10],
                                   "units": b.get("units"),
                                   "amount_rs": b.get("amount_rs")})
            tf = sim.tariff(latest, tariff_pct)
            if tf is None:
                notes.append("Tariff change: no electricity bill is typed "
                             "in for this campus's meters.")
        except psycopg2.Error:
            tf = None
        wf = None
        try:
            intel = twin_intel(df, now, campus)
            wf = sim.workforce((intel or {}).get("floors") or {}, add,
                               (intel or {}).get("headcount"))
        except Exception:                                   # noqa: BLE001
            wf = None
        if wf is None:
            notes.append("Workforce growth: today's headcount (the "
                         "attendance machines) is not known here, so no "
                         "scaling is guessed.")
    st.markdown(sim.page(mode, ac, tf, wf, {"off_after": off_after,
                                            "tariff": tariff_pct, "add": add},
                         notes), unsafe_allow_html=True)


REPORTS_VIEW = "Reports"


def report_data(df, now, start, end):
    """One period's figures for reports.build: the meters' units and bills,
    the AC ledger (periods up to a month), the closed-loop alerts and -- on
    the office laptop -- the issue register and the WhatsApp register.
    Each part is tried on its own; one that fails is left out and said."""
    import csv as _csv
    import issue_register as ir
    import meters_view
    import progress_data
    import reports
    out, notes = {"days": reports.days_of(start, end)}, []
    try:
        meters, readings, bills = load_meters(days=200)
        codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
        label = dict(zip(meters["code"], meters["label"])) if len(meters) \
            else {}
        mine = readings[readings["meter"].isin(codes)] if len(readings) \
            else readings
        daily = meters_view.daily_units(mine).to_dict("records")
        for d in daily:
            d["to"] = pd.Timestamp(d["to"]).tz_convert(PKT)
        units, mdays = reports.meter_units(daily, start, end)
        out["meters"] = {label.get(k, k): v for k, v in units.items()}
        out["meter_days"] = {label.get(k, k): v for k, v in mdays.items()}
        got = []
        if len(bills):
            for _, b in bills[bills["meter"].isin(codes)].iterrows():
                pe = pd.Timestamp(b["period_end"]).date()
                if start < pe <= end:
                    got.append({"meter": label.get(b["meter"], b["meter"]),
                                "period": str(b.get("month") or pe),
                                "units": b.get("units"),
                                "amount_rs": float(b["amount_rs"] or 0)})
        out["bills"] = got
    except psycopg2.Error as e:
        notes.append("Meters not read just now (%s)." % type(e).__name__)
    n = reports.days_of(start, end)
    today = now.tz_convert(PKT).normalize().date()
    whole = min(n, (today - start).days)
    if n <= reports.LEDGER_MAX_DAYS and whole > 0:
        try:
            first = pd.Timestamp(start).tz_localize(PKT)
            out["ledger"] = reports.ledger_sums(cached_past_days(
                first.isoformat(), whole, campus, LEDGER_VERSION))
        except psycopg2.Error as e:
            notes.append("The AC ledger was not read just now (%s); reload "
                         "in a minute." % type(e).__name__)
    if os.path.exists("alerts_log.csv"):
        try:
            with open("alerts_log.csv", encoding="utf-8", newline="") as fh:
                out["alerts"] = reports.alerts_activity(
                    list(_csv.DictReader(fh)), start, end)
        except OSError:
            pass
    if os.path.exists(progress_data.CONFIG):           # the office laptop
        if os.path.exists(ir.PATH):
            out["register"] = reports.register_activity(ir.load(), start,
                                                        end)
        out["whatsapp"] = reports.whatsapp_activity(wa_derived(), start, end)
    return out, notes


def show_reports(df, now):
    """Reports (3 Dec night, the master prompt's Phase 6): a day, a week, a
    month or a quarter against the period before, as a page, an Excel
    workbook and a PDF -- every figure with its source."""
    import io
    import asset_intel as ai
    import reports
    local = now.tz_convert(PKT)
    kinds = dict(reports.KINDS)
    kind = st.selectbox("Period", list(kinds), index=1,
                        format_func=kinds.get, key="report_kind")
    start, end, label, ps, pe = reports.period(kind, local.date())
    with st.spinner("Putting the %s together ..." % kinds[kind].lower()):
        cur, notes = report_data(df, now, start, end)
        prev, _n = report_data(df, now, ps, pe)
        try:
            cur["assets"] = ai.summary(asset_profiles(df, now))
            cur["health"] = fm_issues(df, now)[1]
        except Exception:                                   # noqa: BLE001
            notes.append("Assets and health could not be worked out now.")
    rep = reports.build(kind, label, cur, prev, campus, notes)
    st.markdown(reports.html(mode, rep), unsafe_allow_html=True)
    stem = "Disrupt_%s_%s" % (str(campus).replace("/", "-"),
                              label.replace(" ", "_"))
    c1, c2 = st.columns(2)
    xb = io.BytesIO()
    reports.xlsx(rep, xb)
    c1.download_button("Excel", xb.getvalue(), file_name=stem + ".xlsx",
                       mime="application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet", key="rep_xlsx")
    try:
        pb = io.BytesIO()
        reports.pdf(rep, pb)
        c2.download_button("PDF", pb.getvalue(), file_name=stem + ".pdf",
                           mime="application/pdf", key="rep_pdf")
    except ImportError:
        c2.caption("PDF needs reportlab on this machine.")


MANAGEMENT_VIEW = "Management Preview"


def _board_people(now):
    """The desk cameras' board: this laptop's own, or what it sent to the
    hosted page -- [] where neither is there."""
    import progress_data
    if not os.path.exists(progress_data.CONFIG):
        stamp = _to_5min(now).isoformat()
        sent = cached_progress_cloud_days(stamp)
        got = cached_progress_cloud(stamp, sent[0] if sent else None)
        return list(got[1]) if got and got[1] else []
    local = now.tz_convert(PKT)
    today = local.strftime("%Y-%m-%d")
    review = os.path.join(progress_data.ACTIVITY, "review_%s.csv" % today)
    _, people = cached_progress(
        today, (os.path.getmtime(progress_data.CONFIG),
                os.path.getmtime(review) if os.path.exists(review) else 0),
        _to_5min(now).isoformat(), tuple(float(h) for h in work_hours()))
    return list(people or [])


def show_management(df, now):
    """Management Preview (27 Nov night, Shamroze, with ChatGPT's "Office
    Intelligence" brief and its three mock-ups: "Management Preview ka
    column pehle add karo ... exact aisa dashboard chahiye"): the campus on
    one dark screen, management_view drawing it from what the other views
    already work out. Behind the Progress password (MANAGEMENT_PASSWORD
    where one is set): it carries the work patterns too."""
    import streamlit.components.v1 as components
    import yaml
    import analysis_view as av
    import campus_view
    import energy_rooms as er
    import floors_view
    import live_ac
    import management_view as mv
    import progress_view
    mode = "dark"                  # this view is always drawn dark (above)
    wanted = _setting("MANAGEMENT_PASSWORD") or _setting("PROGRESS_PASSWORD")
    if not wanted:
        st.markdown(progress_view.locked(mode, "unset"),
                    unsafe_allow_html=True)
        return
    if not (st.session_state.get("mgmt_in")
            or st.session_state.get("progress_in")):
        if password_door(mode, "mgmt_door", MANAGEMENT_VIEW,
                         "For management: the campus at a glance -- energy, "
                         "AC, rooms and the teams' work patterns. The "
                         "Progress password.", wanted):
            st.session_state["mgmt_in"] = True
            st.rerun()
        return
    local = now.tz_convert(PKT)
    midnight = local.normalize()

    def _iso(t):
        return pd.Timestamp(t).tz_convert("UTC").isoformat()

    def room_url(name):
        return overview.link(LINK_BASE, room=name) if name else ""

    def view_url(target, **extra):
        return overview.link(dict(LINK_BASE, **extra), view=target)
    try:
        today_rows = cached_ledger(_iso(midnight), _iso(_to_5min(local)),
                                   campus)
        yday_rows = cached_ledger_past(_iso(midnight - pd.Timedelta(days=1)),
                                       _iso(midnight), campus)
        week_rows = cached_ledger_past(_iso(midnight - pd.Timedelta(days=8)),
                                       _iso(midnight - pd.Timedelta(days=7)),
                                       campus)
    except psycopg2.Error:
        today_rows, yday_rows, week_rows = [], [], []
    win = av.peak_window(assumptions)
    hour = local.hour + local.minute / 60.0
    rate = float(assumptions.get("peak_rs_per_kwh" if win[0] <= hour < win[1]
                                 else "tariff_rs_per_kwh", 67) or 67)
    read = campus_view.calibrated_counts()
    items = live_ac.rows(df, read)
    running = [r for r in items if r["state"] == "on"]
    figures = front_figures(campus)
    try:
        spaces = (yaml.safe_load(open("seating.yaml", encoding="utf-8"))
                  or {}).get("spaces") or []
    except OSError:
        spaces = []
    desks = mv.desks_by_room(spaces, campus)
    waste_rooms = {r["room"] for r in items if r["waste"]}
    rooms = []
    for _, r in df.iterrows():
        people = r.get("people")
        state = r.get("ac_state")
        head = str(r.get("headline") or "")
        rooms.append({
            "name": r["room"], "short": overview.short(r["room"]),
            "floor": floors_view.floor_of(r), "zone": r.get("zone"),
            "status": r.get("status"),
            "people": int(people) if people is not None and pd.notna(people)
            else 0,
            "waste": r["room"] in waste_rooms,
            "ac_state": state if state in ("on", "off") else None,
            "units": int(r.get("ac_count") or 1) if r.get("has_unit") else 0,
            "private": bool(r.get("private_now")),
            "desks": desks.get(r["room"], 0), "q": room_url(r["room"]),
            "since": head[:34] if r["room"] in waste_rooms else ""})
    for it in items:
        it["since"] = next((x["since"] for x in rooms
                            if x["name"] == it["room"]), "")
    # ---- the KPI cards
    curve = [v for v in (figures.get("curve_in") or [])]
    now_q = min(len(curve) - 1, int(hour * 4)) if curve else 0
    seen = [v for v in curve[:now_q + 1] if v is not None]
    people_now = figures.get("inside_now") or 0
    hour_ago = next((curve[i] for i in range(max(now_q - 4, 0), -1, -1)
                     if curve[i] is not None), None) if curve else None

    def delta(now_v, before, good_up=True):
        if before in (None, 0) or now_v is None:
            return "", "flat"
        d = 100.0 * (now_v - before) / before
        arrow = "&uarr;" if d > 0 else "&darr;" if d < 0 else ""
        better = (d > 0) == good_up
        return ("%s%d%%" % (arrow, abs(round(d))),
                "flat" if round(d) == 0 else ("up" if better else "down"))
    occ, desk_n = mv.desk_occupancy(rooms)
    hourly_t, hourly_y = er.hourly(today_rows), er.hourly(yday_rows)
    h_now = local.hour
    today_rs = [round(h[0]) if i <= h_now else None
                for i, h in enumerate(hourly_t)]
    yday_rs = [round(h[0]) for h in hourly_y]
    # 3 Dec: like for like. Yesterday up to the same clock (it was its whole
    # current hour against today's minutes -- "92% less" on two equal days
    # at 10:05), and an hour's cost of the units a camera reads on both
    # sides, at the ledger's rated kW x ac_duty.
    duty = float(assumptions.get("ac_duty", 1) or 1)
    try:
        y_part = er.totals(cached_ledger(
            _iso(midnight - pd.Timedelta(days=1)),
            _iso(_to_5min(local) - pd.Timedelta(days=1)), campus))
    except Exception:                                       # noqa: BLE001
        y_part = None
    money = mv.money_compare(er.totals(today_rows), y_part, yday_rows,
                             [r["kw"] * duty for r in running], rate, h_now)
    so_far_t, so_far_y = money["so_far_t"], money["so_far_y"]
    units_on = sum(r["counted"] for r in running)
    readable = sum(r["seen"] for r in items)
    all_units = int(df.loc[df["has_unit"], "ac_count"].fillna(1).sum()) \
        if "ac_count" in df.columns else 0
    kw = sum(r["kw"] for r in running) * duty
    floor_mark = "&ge;" if any(not r["exact"] for r in running) else ""
    d_people = delta(people_now, hour_ago)
    # Rs an hour now against what the same units cost in this hour yesterday
    d_cost = delta(money["cost_now"], money["cost_yday"], good_up=False)
    kpis = [
        {"icon": "people", "colour": "#60a5fa", "bg": "rgba(96,165,250,.12)",
         "label": "Total People in Office", "value": _n(people_now),
         "delta": d_people[0], "dir": d_people[1], "spark": seen,
         "note": "the cameras' count now &middot; vs an hour ago"},
        {"icon": "desk", "colour": "#34d399", "bg": "rgba(52,211,153,.12)",
         "label": "Desk Occupancy",
         "value": "%d%%" % round(occ) if occ is not None else "&ndash;",
         "spark": seen,
         "note": "people in desk rooms over HR's %d desks" % desk_n
         if desk_n else "no desk count for this campus"},
        {"icon": "snow", "colour": "#38bdf8", "bg": "rgba(56,189,248,.12)",
         "label": "ACs Running",
         "value": "%s%d / %d" % (floor_mark, units_on, readable),
         "spark": [h[0] for h in hourly_t[:h_now + 1]],
         "note": "units a camera reads (%d of %d)" % (readable, all_units)},
        {"icon": "bolt", "colour": "#fbbf24", "bg": "rgba(251,191,36,.12)",
         "label": "AC Load Now", "value": "%s%s" % (floor_mark,
                                                    ("%.1f" % kw).rstrip("0")
                                                    .rstrip(".")),
         "unit": "kW", "spark": [h[0] / rate for h in hourly_t[:h_now + 1]],
         "note": "estimated: running units &times; their rating &times; "
                 "%d%% duty" % round(100 * duty)},
        {"icon": "coins", "colour": "#c084fc", "bg": "rgba(192,132,252,.12)",
         "label": "Estimated Cost / Hr", "value": "Rs %s" % _n(kw * rate),
         "delta": d_cost[0], "dir": d_cost[1],
         "spark": [h[0] for h in hourly_t[:h_now + 1]],
         "note": "units a camera reads, at Rs %.0f a unit%s &middot; vs the "
                 "same units this hour yesterday" % (
                     rate, " (peak)" if win[0] <= hour < win[1] else "")},
    ]
    # ---- the work pattern and the teams (the board's people, this campus)
    try:
        board = _board_people(now)
    except Exception:                                       # noqa: BLE001
        board = []
    depts = _dept_lookup(now)
    mine = [dict(p, dept=depts.get(_code(p.get("employee_id"))))
            for p in board
            if (str(p.get("recorder") or "") in desks_data_campus_141())
            == (campus != PROGRESS_CAMPUS)]
    work = mv.work_payload(mine)
    if work:
        span = curve[32:88] if len(curve) >= 88 else curve
        work.update(
            day_label=pd.Timestamp(work["day"]).strftime("%a %d %b"),
            curve=[v if v is not None else None for v in span],
            curve_labels=[(4, "9am"), (16, "12pm"), (28, "3pm"), (40, "6pm"),
                          (52, "9pm")],
            note="%d employees whose own desk a camera sees, %s: shares of "
                 "their time in the building. The line: people in the "
                 "building today. Team-level -- no one is ranked; phone or "
                 "talking is not called wasted." % (
                     work["people"], pd.Timestamp(work["day"])
                     .strftime("%d %b")))
    # ---- the AC panel and the money
    t, y, w7 = er.totals(today_rows), er.totals(yday_rows), \
        er.totals(week_rows)
    eff = 100.0 * (t["rs"] - t["waste_rs"]) / t["rs"] if t["rs"] else None
    y_so_far_waste = money["waste_y"] or 0.0
    silent = [e["name"] for e in (figures.get("silent") or [])]
    p = {
        "campus": campus, "live": healthy, "live_text": live_text,
        "when": "%s\n%s" % (local.strftime("%a, %b %d, %Y"),
                            local.strftime("%I:%M %p").lstrip("0")),
        "campuses": [{"name": c, "on": c == campus,
                      "url": overview.link(dict(LINK_BASE, campus=c),
                                           view=MANAGEMENT_VIEW)}
                     for c in campuses],
        "nav": [
            {"label": "Dashboard", "icon": "home", "on": True, "url": "#"},
            {"label": "Energy & AC", "icon": "bolt", "on": False,
             "url": view_url("Energy")},
            {"label": "Presence", "icon": "chart", "on": False,
             "url": view_url("Progress")},
            {"label": "Digital Twin", "icon": "cube", "on": False,
             "url": "#mp-twin"},
            {"label": "Insights", "icon": "spark", "on": False,
             "url": "#mp-insights"},
            {"label": "Reports", "icon": "doc", "on": False,
             "url": view_url("Savings & peak")},
            {"label": "Settings", "icon": "gear", "on": False,
             "url": view_url("Camera health")}],
        "kpis": kpis,
        "twin": mv.twin_payload(rooms),
        "work": work, "teams": mv.team_rows(mine),
        "patterns": cached_dept_hours(local.strftime("%Y-%m-%d %H"),
                                      "weekdays").get(campus),
        "energy": {
            "today": today_rs, "yday": yday_rs, "now_hour": h_now,
            "vs_yday": money["vs_yday"],
            "diff_rs": (so_far_t - so_far_y) if so_far_y else 0.0,
            "note": "Estimated: the hours each unit ran (read by a camera, or"
                    " assumed while people were in where no camera reads it)"
                    " &times; its rating &times; %d%% duty &times; the "
                    "tariff; yesterday up to the same clock. Meters are on "
                    "the Energy page." % round(100 * duty)},
        "ac": {"efficient": eff, "on": "%s%d" % (floor_mark, units_on),
               "readable": readable, "all_units": all_units,
               "waste_rooms": len(waste_rooms),
               "note": "Ring: today's AC rupees spent in rooms with people "
                       "in (Rs %s of Rs %s)." % (_n(t["rs"] - t["waste_rs"]),
                                                 _n(t["rs"]))},
        "discoveries": mv.discover(items, today_rows, hourly_t, silent, rate,
                                   room_url, read),
        "rooms_table": mv.room_rows(rooms, room_url),
        "savings": {
            "pairs": [("Today so far vs yesterday", y_so_far_waste,
                       t["waste_rs"]),
                      ("Yesterday vs a week before", w7["waste_rs"],
                       y["waste_rs"])],
            "note": "Rupees of ACs a camera saw cooling rooms with nobody in"
                    " (yesterday up to the same clock). Lower is better; this"
                    " is not a verified saving until a test confirms it."},
        "trust": [
            (healthy, "The loop", esc_html(live_text)),
            (healthy and not silent, "Cameras",
             "not reporting" if not healthy else
             "every watched room answering"
             if not silent else "%d room%s silent" % (
                 len(silent), "" if len(silent) == 1 else "s")),
            (None if readable < all_units else True,
             "AC units read by a camera", "%d of %d" % (readable,
                                                        all_units)),
            (None, "Room temperature", "not measured"),
            (bool(work), "Desks read",
             "%d employees, %s" % (work["people"], work["day_label"])
             if work else "none yet")],
        "actions": [
            {"label": "View AC Alerts", "icon": "alert", "colour": "#f87171",
             "url": overview.link(LINK_BASE, only="walk")},
            {"label": "Check Room Status", "icon": "camera",
             "colour": "#60a5fa", "url": view_url("Rooms")},
            {"label": "Download Report", "icon": "download",
             "colour": "#34d399", "url": view_url("Savings & peak")},
            {"label": "AC Timings", "icon": "calendar", "colour": "#c084fc",
             "url": overview.link(dict(LINK_BASE, campus=None),
                                  only="actimes")},
            {"label": "Run Analysis", "icon": "chart", "colour": "#38bdf8",
             "url": view_url("Energy")}],
        "silent": silent,
        "health_text": "all services running smoothly" if healthy and not
        silent else ("%d camera room%s silent" % (
            len(silent), "" if len(silent) == 1 else "s") if healthy
            else live_text),
    }
    # The Experiment Lab: each room discovery's pilot, its baseline from
    # the last seven days' ledgers (finished days: cached six hours)
    history = {}
    for back in range(1, 8):
        start = midnight - pd.Timedelta(days=back)
        try:
            rows_d = cached_ledger_past(_iso(start),
                                        _iso(start + pd.Timedelta(days=1)),
                                        campus)
        except psycopg2.Error:
            rows_d = []
        for r in rows_d:
            history.setdefault(r.get("room"), []).append(
                float(r.get("waste_rs") or 0.0))
    nxt = local + pd.Timedelta(days=1)
    if nxt.weekday() == 6:                    # not a Sunday
        nxt += pd.Timedelta(days=1)
    p["plans"] = mv.experiment_plans(
        p["discoveries"], history,
        {r["room"]: r.get("zone") for _, r in df.iterrows()},
        nxt.strftime("%a %d %b"))
    solar = _solar_month(local) if campus == PROGRESS_CAMPUS else None
    if solar:
        p["green"] = {"label": "Solar This Month",
                      "value": "%s kWh" % _n(solar),
                      "note": "&asymp; %s kg CO&#8322; avoided (at 0.45 kg a "
                              "grid kWh, assumed)" % _n(solar * 0.45)}
    st.markdown(mv.css(), unsafe_allow_html=True)
    st.markdown(mv.header(p, pills=False), unsafe_allow_html=True)
    # The campus switch as a control, not a link: a link reloads the page
    # and the session (with the door's "in") goes with it.
    labels = ["Campus %s" % c for c in campuses]
    if st.session_state.get("mgmt_campus") not in labels or \
            st.session_state.get("mgmt_campus_was") != campus:
        st.session_state["mgmt_campus"] = "Campus %s" % campus
    st.session_state["mgmt_campus_was"] = campus

    def _switch():
        picked = st.session_state.get("mgmt_campus")
        if picked:
            st.query_params["campus"] = picked.replace("Campus ", "", 1)
    if hasattr(st, "segmented_control"):
        st.segmented_control("Campus", labels, key="mgmt_campus",
                             on_change=_switch, label_visibility="collapsed")
    else:
        st.radio("Campus", labels, key="mgmt_campus", on_change=_switch,
                 horizontal=True, label_visibility="collapsed")
    left, main = st.columns([1, 5.2], gap="small")
    with left:
        st.markdown('<div class="mp-hide-sm">%s</div>' % mv.nav(p),
                    unsafe_allow_html=True)
    with main:
        st.markdown(mv.kpis(p), unsafe_allow_html=True)
        c1, c2 = st.columns([2.05, 1], gap="small")
        with c1:
            st.markdown('<a id="mp-twin"></a>' + mv.twin_head(p),
                        unsafe_allow_html=True)
            components.html(mv.twin_doc(p, 500), height=506)
        with c2:
            st.markdown(mv.work(p), unsafe_allow_html=True)
        a, b, c, d = st.columns(4, gap="small")
        a.markdown(mv.energy(p), unsafe_allow_html=True)
        b.markdown(mv.ac_panel(p), unsafe_allow_html=True)
        c.markdown('<a id="mp-insights"></a>' + mv.discoveries(p),
                   unsafe_allow_html=True)
        d.markdown(mv.teams(p), unsafe_allow_html=True)
        e, f, g = st.columns([1.25, 1, 1], gap="small")
        e.markdown(mv.rooms_table(p), unsafe_allow_html=True)
        f.markdown(mv.savings(p), unsafe_allow_html=True)
        g.markdown(mv.trust(p), unsafe_allow_html=True)
        if p.get("patterns"):
            st.markdown(mv.patterns(p), unsafe_allow_html=True)
        st.markdown(mv.lab(p), unsafe_allow_html=True)
        st.markdown(mv.actions(p), unsafe_allow_html=True)
    if st.button("Lock Management Preview", key="mgmt_lock"):
        st.session_state["mgmt_in"] = False
        st.session_state["progress_in"] = False
        st.rerun()


def _n(v):
    return format(int(round(v or 0)), ",")


def _code(eid):
    return str(eid or "").strip().lstrip("0") or "0"


def _dept_lookup(now):
    """{employee code: department}: the roster on this laptop, else the
    attendance rows it sent to the hosted page (the board's own
    "department" is the room)."""
    try:
        import desks_data
        out = {_code(r.get("employee_id")): r.get("department")
               for r in desks_data.load_roster()}
        if out:
            return out
        stamp = _to_5min(now).isoformat()
        sent = cached_progress_cloud_days(stamp)
        got = cached_progress_cloud(stamp, sent[0] if sent else None)
        cfg = (got[0] if got else None) or {}
        out = {}
        for key, val in cfg.items():
            if str(key).startswith("attendance") and isinstance(val, dict):
                for r in val.get("rows") or []:
                    out[_code(r.get("eid") or r.get("employee_id"))] = \
                        r.get("department")
        return out
    except Exception:                                       # noqa: BLE001
        return {}


def esc_html(s):
    return html.escape(str(s or ""))


def desks_data_campus_141():
    import desks_data
    return desks_data.CAMPUS_141


def _solar_month(local):
    """kWh the panels made this month (solar_daily), or None."""
    try:
        sol = load_solar(45)
    except Exception:                                       # noqa: BLE001
        return None
    if sol is None or not len(sol):
        return None
    taken = pd.to_datetime(sol["taken"], utc=True).dt.tz_convert(PKT)
    month = sol[(taken.dt.year == local.year) &
                (taken.dt.month == local.month)]
    kwh = pd.to_numeric(month["kwh"], errors="coerce").dropna()
    return float(kwh.sum()) if len(kwh) else None


def not_141(people):
    """The board's people but those whose desk is on 141-C/D's cameras
    (they are on 141-C/D's page, 27 Nov)."""
    import desks_data
    return [p for p in people or []
            if str(p.get("recorder") or "") not in desks_data.CAMPUS_141]


def show_campus_progress(mode, here, hosted, now):
    """Another campus's Progress (27 Nov: 141-C/D): its employees by the
    attendance machines, department by department, a report card each --
    140-H's page without its desk cameras, which name nobody here yet.
    Hosted: the rows the office laptop sent ("_attendance_141")."""
    import desks_data
    import progress_data
    local = now.tz_convert(PKT)
    prefix = PROGRESS_CAMPUSES[here][0]

    def ours(people):
        # the board's people whose desk is on this campus's cameras (27
        # Nov: 141-C/D's desks are found and read too, named one by one)
        return [p for p in people or []
                if str(p.get("recorder") or "") in desks_data.CAMPUS_141]
    if not hosted:
        hours = tuple(float(h) for h in work_hours())
        today = local.strftime("%Y-%m-%d")
        review = os.path.join(progress_data.ACTIVITY, "review_%s.csv" % today)
        with st.spinner("Adding up the desks..."):
            _, board = cached_progress(
                today, (os.path.getmtime(progress_data.CONFIG),
                        os.path.getmtime(review) if os.path.exists(review)
                        else 0), _to_5min(now).isoformat(), hours)
        show_productivity(mode, ours(board), hours, local, here)
        return
    stamp = _to_5min(now).isoformat()
    sent = cached_progress_cloud_days(stamp)
    got = cached_progress_cloud(stamp, sent[0] if sent else None)
    att = ((got[0] or {}).get("attendance_by") or {}).get(prefix) \
        if got else None
    if not att:
        st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-card '
                    'ec-calm">%s\'s employees come up with the office '
                    'laptop\'s next send (every five minutes).</div></div>'
                    % html.escape(here), unsafe_allow_html=True)
        return
    show_productivity_sent(mode, att, ours(got[1]), got[3], local, here)


def show_progress(now):
    """Progress (Shamroze, 23 Nov): the employee-productivity project --
    its stages, and time at the desk for the desks HR approved watching.

    A door of its own: PROGRESS_PASSWORD (in .env on the laptop, in the
    app's secrets where hosted), not the dashboard's own word, so only he
    and his boss open it. Unset means locked, never open. And it reads
    only this machine's files (progress.yaml, seats/), so on the hosted
    page it says it runs on the office laptop and shows nothing."""
    import progress_data
    import progress_view
    mode = LINK_BASE.get("theme") or "dark"
    wanted = _setting("PROGRESS_PASSWORD")
    if not wanted:
        st.markdown(progress_view.locked(mode, "unset"),
                    unsafe_allow_html=True)
        return
    if not st.session_state.get("progress_in"):
        # Its own door, drawn like the front one (25 Nov: an Unlock button,
        # and Enter still works); compare_digest inside, as there.
        if password_door(mode, "progress_door", "Progress",
                         "Private: the employees' time at their desks. "
                         "Its own password, not the dashboard's.", wanted):
            st.session_state["progress_in"] = True
            st.rerun()
        return
    hosted = not os.path.exists(progress_data.CONFIG)
    here = LINK_BASE.get("campus") or PROGRESS_CAMPUS
    # A campus switch opens the other campus at its departments: no 140-H
    # department or person left open on 141-C/D's page.
    if st.session_state.get("prod_campus") != here:
        for k in [k for k in st.session_state if str(k).startswith("prod_")]:
            del st.session_state[k]
        st.session_state["prod_campus"] = here
    if here != PROGRESS_CAMPUS:
        guarded("Presence", show_campus_progress, mode, here, hosted, now)
        if st.button("Lock Progress", key="progress_lock"):
            st.session_state["progress_in"] = False
            st.rerun()
        return
    # 25 Nov night (Shamroze: "productivity alag, desk alag, attendance
    # alag -- aisa kyun? naya banda samjhega nahi"): one way in --
    # departments, their people, a report card each, with the attendance
    # and the desk camera inside it. The rest (the cameras' board and map,
    # every desk, the attendance lists; on the laptop the naming tools and
    # videos) behind a switch at the bottom, worked out only when opened.
    if hosted:
        # The hosted page: the numbers the office laptop sent, nothing else
        # (Shamroze, 23 Nov: "sab data is computer pe rahe, bas dashboard ke
        # zariye progress aa jaye").
        stamp = _to_5min(now).isoformat()
        sent = cached_progress_cloud_days(stamp)
        got = cached_progress_cloud(stamp, sent[0] if sent else None)
        if not got or not got[1]:
            st.markdown(progress_view.locked(mode, "none"),
                        unsafe_allow_html=True)
            return
        cfg, people, made, hours_sent = got
        # each part on its own: one that fails says so and the rest stands
        guarded("Presence", show_productivity_sent, mode,
                cfg.get("attendance"), not_141(people), hours_sent,
                now.tz_convert(PKT))
        if st.toggle(PROGRESS_MORE, key="progress_more"):
            chosen = pick_progress_day(sent)
            if sent and chosen != sent[0]:
                other = cached_progress_cloud(stamp, chosen)
                if other and other[1]:
                    cfg, people, made, hours_sent = other
            guarded("The desk cameras' board", lambda: st.markdown(
                progress_view.page(mode, cfg, people, made, hours_sent,
                                   part="top"), unsafe_allow_html=True))
            guarded("The report card", show_report_card, mode, people,
                    hours_sent, now)
            guarded("The desk cameras' days", lambda: st.markdown(
                progress_view.page(mode, cfg, people, made, hours_sent,
                                   part="rest"), unsafe_allow_html=True))
            guarded("The building map", show_building, mode, people)
            guarded("Every desk", show_rooms_desks, mode, cfg.get("desks"))
            guarded("The attendance lists", lambda: show_attendance_sent(
                mode, cfg.get("attendance"), hours_sent,
                desk_scores(people, hours_sent, now.tz_convert(PKT))))
        st.caption("Sent by the office laptop at %s (every five minutes). The "
                   "pictures, the day's videos and the sightings to check "
                   "stay on that laptop." % made)
        if st.button("Lock Progress", key="progress_lock"):
            st.session_state["progress_in"] = False
            st.rerun()
        return
    local = now.tz_convert(PKT)
    hours = tuple(float(h) for h in work_hours())
    today = local.strftime("%Y-%m-%d")
    kept = sorted(set(progress_data.working_days(today, 30))
                  | {today}, reverse=True)

    def board_for(day_key):
        review_file = os.path.join(progress_data.ACTIVITY,
                                   "review_%s.csv" % day_key)
        with st.spinner("Adding up the desks..."):
            return cached_progress(
                day_key,
                (os.path.getmtime(progress_data.CONFIG),
                 os.path.getmtime(review_file) if os.path.exists(review_file)
                 else 0),
                _to_5min(now).isoformat(), hours)
    day_key = kept[0]
    cfg, people = board_for(day_key)
    guarded("Presence", show_productivity, mode, not_141(people), hours,
            local)
    more = st.toggle(PROGRESS_MORE, key="progress_more")
    tools = st.toggle(PROGRESS_TOOLS, key="progress_tools")
    if more or tools:
        day_key = pick_progress_day(kept) or today
        if day_key != kept[0]:
            cfg, people = board_for(day_key)
    made_ = local.strftime("%d %b %H:%M")
    if more:
        guarded("The desk cameras' board", lambda: st.markdown(
            progress_view.page(mode, cfg, people, made_, hours, part="top"),
            unsafe_allow_html=True))
        guarded("The report card", show_report_card, mode, people, hours,
                now, day_key)
        guarded("The desk cameras' days", lambda: st.markdown(
            progress_view.page(mode, cfg, people, made_, hours, part="rest"),
            unsafe_allow_html=True))
        guarded("The building map", show_building, mode, people)
        guarded("Every desk", show_desks, mode, day_key)
        guarded("The attendance lists", lambda: show_attendance(
            mode, hours, desk_scores(people, hours, local)))
    if tools:
        guarded("Who sits where", show_seat_review, mode)
        guarded("Name the desks", show_desk_naming, mode, day_key)
        guarded("Sightings to check", show_sightings, mode, people)
    # Each employee's day as a video (progress_video.py): pictures of the
    # desk, so -- like everything here -- only on this laptop. Made in a
    # process of its own: it needs OpenCV, which the hosted page has not.
    focus = next((p["focus"]["day"] for p in people if p.get("focus")), None)
    if focus and tools:
        st.markdown(overview.css(mode) + '<div class="ec"><div class="ec-h">'
                    '<span class="t">The day, as a video</span><span class="c">'
                    '%s &middot; the desk every pass, what they were doing, '
                    'the hours so far</span></div></div>' % focus,
                    unsafe_allow_html=True)
        if st.button("Make the videos for %s" % focus, key="progress_videos"):
            import subprocess
            import sys
            with st.spinner("Making the videos..."):
                subprocess.run([sys.executable, "progress_video.py", "--day",
                                focus], capture_output=True, timeout=600)
        shown = [(p, os.path.join(progress_data.CROPS, focus,
                                  "%s_day.webm" % p["code"]))
                 for p in people]
        shown = [(p, v) for p, v in shown if os.path.exists(v)]
        if shown:
            cols = st.columns(min(3, len(shown)))
            for i, (p, video) in enumerate(shown):
                with cols[i % len(cols)]:
                    st.caption("%s · %s" % (progress_view.who(p),
                                            p["department"]))
                    st.video(video, format="video/webm")
        else:
            st.caption("No video for %s yet." % focus)
    if st.button("Lock Progress", key="progress_lock"):
        st.session_state["progress_in"] = False
        st.rerun()


# ---- the views -------------------------------------------------------------
#
# Five in a row across the top -- the ones people open -- and the rest behind
# "More". A click on a room anywhere is a link carrying its name, and lands on
# One room.
# "Desks" (13 Nov): the seating sheet against the cameras, Envoy-style.
# "Savings & peak" (18 Nov): the scoreboard, and every room's peak hours.
# "Progress" (23 Nov): the productivity project, behind its own password --
# in the top row on the campus it watches (Shamroze: "140-H campus me
# Progress ka tab"; tucked under More it was not found), nowhere else.
PROGRESS_CAMPUS = "140-H"
# 27 Nov (Shamroze: "141c/d me bh bnana shru krdo ... 140H ki tarah dept
# wise"): 141-C/D has a Progress of its own -- its employees by the
# attendance machines, department by department, behind the same door.
# campus -> (the machines' place prefix, where its visitors mostly punch)
PROGRESS_CAMPUSES = {"140-H": ("140-H", "141-D"), "141-C/D": ("141", "140-H")}
# "3D" (23 Nov night, Shamroze: "140-H ke andar ek 3D ka column pehle add
# kar do"): the building as a twin, first in 140-H's row -- the page still
# opens on Overview.
# "Monitor" (27 Nov, Shamroze's picture of a plant-monitoring dashboard):
# the campus on one screen -- live cards, the AC by the hour, the meters'
# days, the people through the day, the system's status.
# "Management Preview" (27 Nov night, Shamroze: "Management Preview ka
# column pehle add karo, password wahi"): first in the row on both
# campuses -- the page still opens on Overview.
# "Today" (1 Dec, Shamroze with ChatGPT's brief as the benchmark: "as a CEO
# tum kuch faisle nahi le paoge ... aasan"): what needs somebody now, on one
# screen -- the first tab, and the tab a campus opens on.
# "AI Facility Manager" (3 Dec, the product master prompt's Phase 1): the
# campus's issues ranked, with their evidence, history and status -- second,
# beside Today (which says what to do now; this says what to fix and why).
# "Assets" (3 Dec, Phase 2): each AC room as an asset with an attention
# score of shown factors, the energy assets and the 3D's register -- after
# Savings & peak, with the energy pages.
PRIMARY = ["Today", FM_VIEW] + (
    ["Management Preview"] if campus in PROGRESS_CAMPUSES else []) + (
    ["3D"] if campus in PROGRESS_CAMPUSES else []) + [
    "Monitor", "Overview", "Who comes when", "Rooms", "Office use", "Desks",
    "Empty time",
    "Energy", "Savings & peak", ASSETS_VIEW, SIM_VIEW, REPORTS_VIEW] + (
        [WA_VIEW] if os.path.exists(WA_DB) else []) + (
        ["Progress"] if campus in PROGRESS_CAMPUSES else [])
SECONDARY = ["One room", "Camera health", "Look at the rooms",
             "Numbers & history"]
if ENERGY_ONLY:
    PRIMARY = [v for v in PRIMARY if v not in PEOPLE_VIEWS]
    SECONDARY = [v for v in SECONDARY if v not in PEOPLE_VIEWS]
VIEWS = PRIMARY + SECONDARY
# Meters and Analysis became one tab on 12 Nov; a session still on either
# opens on it rather than falling back to the front page.
if st.session_state.get("view") in ("Meters", "Analysis"):
    st.session_state["view"] = "Energy"
if st.session_state.get("view") not in VIEWS:
    st.session_state["view"] = "Today"
clicked = st.query_params.get("room")
if clicked and st.session_state.get("_came_from") != clicked:
    st.session_state["_came_from"] = clicked
    st.session_state["view"] = "One room"
# A door from the front page straight to a tab (18 Nov: "Savings & peak"):
# ?view=..., taken once and then let go, so the tabs work as before.
wanted_view = st.query_params.get("view")
if wanted_view in VIEWS:
    st.session_state["view"] = wanted_view
    try:
        del st.query_params["view"]
    except Exception:                                       # noqa: BLE001
        pass


def _leave_walk_list():
    # A tab clicked from "worth a look" opens that tab, not the list again.
    try:
        if "only" in st.query_params:
            del st.query_params["only"]
    except Exception:                                       # noqa: BLE001
        pass


def _go(target):
    st.session_state["view"] = target
    _leave_walk_list()


# 9 Dec (Shamroze: "bohat saare tabs ... messy", "international level"):
# the views as six sections (nav_sections.py) -- a tray along the top, an
# app's tab bar along the bottom on a phone -- and the open section's views
# as chips under it. Views keep their names, so ?view= links still work.
SECTIONS = nav_sections.sections(VIEWS)


def _picked_section():
    # a section opens on the view last open in it, else its first
    picked = st.session_state.get("nav_section")
    if picked:
        last = st.session_state.get("_nav_last", {}).get(picked)
        subs = nav_sections.views_of(picked, SECTIONS)
        st.session_state["view"] = last if last in subs else subs[0]
    _leave_walk_list()


def _picked_sub():
    picked = st.session_state.get("nav_sub")
    if picked:
        st.session_state["view"] = picked
    _leave_walk_list()


current = st.session_state["view"]
here = nav_sections.section_of(current, SECTIONS)
st.session_state.setdefault("_nav_last", {})[here] = current
st.session_state["nav_section"] = here
_section_names = [s[0] for s in SECTIONS]
if hasattr(st, "segmented_control"):
    st.segmented_control(
        "Section", _section_names, key="nav_section",
        format_func=lambda n: nav_sections.section_label(n, SECTIONS),
        on_change=_picked_section, label_visibility="collapsed")
else:
    st.radio("Section", _section_names, key="nav_section", horizontal=True,
             on_change=_picked_section, label_visibility="collapsed")
_subs = nav_sections.views_of(here, SECTIONS)
if len(_subs) > 1:
    st.session_state["nav_sub"] = current
    _chips = getattr(st, "pills", None) or getattr(st, "segmented_control",
                                                   None)
    if _chips is not None:
        _chips("Part", _subs, key="nav_sub",
               format_func=nav_sections.label, on_change=_picked_sub,
               label_visibility="collapsed")
    else:
        st.radio("Part", _subs, key="nav_sub", horizontal=True,
                 format_func=lambda v: nav_sections.label(v, icon=False),
                 on_change=_picked_sub, label_visibility="collapsed")
    # On a phone the chips are one row that scrolls (nav_sections.css): a
    # view opened by a link (?view=Savings & peak) is brought into view.
    with st.container(key="nav_scroll"):
        import streamlit.components.v1 as components
        components.html(
            "<script>(function(){var d=window.parent.document;function go(){"
            "var g=d.querySelector('.st-key-nav_sub [role=radiogroup],"
            ".st-key-nav_sub [role=group]');if(!g||g.scrollWidth<="
            "g.clientWidth)return;var b=g.querySelector('button[aria-checked"
            "=true],button[kind*=Active]');if(!b)return;g.scrollLeft="
            "Math.max(0,b.offsetLeft-(g.clientWidth-b.offsetWidth)/2);}"
            "setTimeout(go,60);setTimeout(go,500);})();</script>", height=0)
# A left sidebar of every section, Envoy's way (17 Nov); on a phone it folds
# away and the tab bar is the way round. The same six sections (9 Dec).
with st.sidebar:
    st.markdown("**Disrupt Workplace**")
    st.caption("Campus")
    st.markdown("".join(
        '<a href="%s" target="_self" style="display:block;padding:8px 10px;'
        'border-radius:8px;text-decoration:none;font-weight:%s;%s">%s</a>'
        % (overview.link(dict(LINK_BASE, campus=name), **KEEP_VIEW),
           700 if name == campus else 500,
           "background:rgba(229,56,59,0.10)" if name == campus else "",
           html.escape(name)) for name in campuses),
        unsafe_allow_html=True)
    for _name, _icon, _views in SECTIONS:
        st.caption(_name)
        for target in _views:
            stretch(st.button, nav_sections.label(target), key="side_" + target,
                    on_click=_go, args=(target,),
                    type="primary" if target == current else "secondary")
    st.caption("Counts are what the cameras see. No camera picture leaves "
               "the building unblurred.")






def _chat():
    import chatbot
    try:
        nudge = chat_nudge()
    except Exception:                                       # noqa: BLE001
        nudge = None
    try:
        snap = chat_snapshot(df)
    except Exception:                                       # noqa: BLE001
        snap = None
    chatbot.render(lambda: chat_context(df, now), hours_ok=not ENERGY_ONLY,
                   nudge=nudge, snap=snap)



def _meter_corner():
    """20 Dec (Shamroze: "meter reading to kone me honi chayye ... energy me
    dhundna parta"): a small meter button above the chat, on every tab of a
    campus with meters, opening the very form the Energy tab has. Not drawn
    where that form is already on the page (one form, one set of keys)."""
    if st.session_state.get("view") == "Energy" and \
            st.session_state.get("energy_part", "Meters & bill") \
            == "Meters & bill":
        return
    codes = set(df["meter"].dropna()) if "meter" in df.columns else set()
    if not codes:
        return
    try:
        meters, readings, _bills = load_meters()
    except psycopg2.Error:
        return
    mine = meters[meters["code"].isin(codes)] if len(meters) else meters
    if not len(mine):
        return
    lasts = [r for r in (
        __import__("energy_view").last_reading(readings, c)
        for c in mine["code"]) if r is not None]
    local_day = pd.Timestamp.now(tz=PKT).date()
    done = sum(1 for r in lasts if r[1].tz_convert(PKT).date() == local_day)
    due = done < len(mine)
    st.markdown(
        "<style>.st-key-meter_corner{position:fixed;right:22px;bottom:96px;"
        "z-index:9989;width:auto !important;}"
        "@media (max-width:900px){.st-key-meter_corner{bottom:162px;"
        "right:18px;}}"
        "div.st-key-meter_corner div[data-testid='stPopover'] button{"
        "width:50px;height:50px;min-height:50px;padding:0 !important;"
        "border-radius:50%% !important;"
        "background:url(\"data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org"
        "/2000/svg' viewBox='0 0 24 24'%%3E%%3Cpath fill='white' d='M13 2 4 "
        "14h6l-1 8 9-12h-6z'/%%3E%%3C/svg%%3E\") center/24px no-repeat,%s"
        " !important;border:3px solid #fff !important;"
        "box-shadow:0 8px 20px rgba(20,30,60,.28);}"
        "div.st-key-meter_corner div[data-testid='stPopover'] button *"
        "{display:none !important;}"
        "div[data-testid='stPopoverBody']:has(.ec-meter-pop){width:min(560px,"
        "94vw) !important;max-width:94vw !important;}</style>"
        % ("linear-gradient(160deg,#ffb547,#f08a24)" if due else
           "linear-gradient(160deg,#4f8cff,#2563eb)"),
        unsafe_allow_html=True)
    with st.popover("\u26a1", help="Today's meter readings"
                    + (" (not read yet)" if due else " (read today)"),
                    key="meter_corner"):
        st.markdown('<span class="ec-meter-pop"></span>',
                    unsafe_allow_html=True)
        reading_form(now, mine, readings, load_solar())


# 7 Dec (Shamroze: K-Electric's corner chat): a button at the corner, on
# every tab of a campus page; behind the page's own password like the form
guarded("The chat", _chat)
guarded("The meter button", _meter_corner)
view = st.session_state["view"]

if view == "Overview":
    import analysis_view as av
    import campus_view
    import live_ac

    # What the air conditioners are doing this minute comes first: it is the
    # one thing on the page somebody can act on before they scroll.
    win = av.peak_window(assumptions)
    local = now.tz_convert(PKT)
    hour = local.hour + local.minute / 60.0
    at_peak = win[0] <= hour < win[1]
    rate_now = float(assumptions.get(
        "peak_rs_per_kwh" if at_peak else "tariff_rs_per_kwh", 67) or 67)
    unseen_units, _ = load_unwatched().get(campus, (0, 0.0))
    import floors_view
    live_items = live_ac.rows(df, campus_view.calibrated_counts())
    figures = front_figures(campus)
    walk = overview.walk_items(
        figures, [r for r in live_items if r["waste"]],
        {r["room"]: floors_view.floor_of(r) for _, r in df.iterrows()})
    # 12 Nov, Shamroze: one click to only the rooms worth a look, not a
    # hunt through every floor for them.
    if st.query_params.get("only") == "walk":
        st.markdown(overview.walk_page(mode, walk, LINK_BASE),
                    unsafe_allow_html=True)
        _BOOT.empty()
        st.stop()
    # Today at a glance, and one tip (17 Nov, Envoy's look).
    try:
        import energy_rooms as er_g
        midnight = local.normalize()

        def _iso(t):
            return pd.Timestamp(t).tz_convert("UTC").isoformat()

        today_rows = cached_ledger(_iso(midnight), _iso(_to_5min(local)),
                                   campus)
        yday_rows = cached_ledger_past(
            _iso(midnight - pd.Timedelta(days=1)), _iso(midnight), campus)
        read_by_room = campus_view.calibrated_counts()
        read_n = sum(n for room_name, n in read_by_room.items()
                     if room_name in set(df["room"]))
        all_n = int(df.loc[df["has_unit"], "ac_count"].sum()) + unseen_units
        # In camera, read or not: rooms.yaml's in_view, never less than
        # what is already read (19 Nov, the follow-up Shamroze asked for).
        view_n = sum(max(int(r.get("in_view") or 0),
                         int(read_by_room.get(r["room"], 0)))
                     for _, r in df[df["has_unit"]].iterrows()) \
            if "in_view" in df.columns else None
        st.markdown(er_g.glance(mode, today_rows, yday_rows, read_n, all_n,
                                in_view=view_n),
                    unsafe_allow_html=True)
    except psycopg2.Error:
        pass
    st.markdown(overview.walk_button(mode, len(walk), LINK_BASE),
                unsafe_allow_html=True)
    # 3 Dec (UI pass): the page is four long parts -- 13,000 px on a phone,
    # the people at the very bottom. A row of chips goes straight to each.
    st.markdown(jump_chips(mode, [("ov-ac", "AC right now"),
                                  ("ov-week", "Every room, every day"),
                                  ("ov-floors", "Floor by floor"),
                                  ("ov-people", "In the office now")]),
                unsafe_allow_html=True)
    st.markdown(anchor("ov-ac"), unsafe_allow_html=True)
    st.markdown(live_ac.page(
        mode, live_items, rate_now,
        at_peak, int(df.loc[df["has_unit"], "ac_count"].sum()) + unseen_units,
        LINK_BASE, float(assumptions.get("unit_kw", 1.2) or 1.2),
        views=ac_views()),
        unsafe_allow_html=True)
    # Every room, every day: yesterday, the day before, a usual day, and
    # what could have been saved (Shamroze, 17 Nov).
    try:
        import energy_rooms as er_w
        week_l = week_ledgers(local, campus)
        st.markdown(anchor("ov-week"), unsafe_allow_html=True)
        st.markdown(er_w.rooms_week(mode, week_l, LINK_BASE),
                    unsafe_allow_html=True)
        # And where more units ran than the people in needed (17 Nov).
        st.markdown(er_w.too_many(mode, week_l[-1][1]),
                    unsafe_allow_html=True)
    except psycopg2.Error:
        pass
    # Then the building itself: every floor, every room drawn with its
    # people and its AC, and the hours it usually keeps.
    usual, days_used = load_usual(tuple(sorted(df["room"])),
                                  local.normalize().strftime("%Y-%m-%d"))
    st.markdown(anchor("ov-floors"), unsafe_allow_html=True)
    # Each card says when the cameras last read it (the loop's last pass),
    # faded once the loop has gone quiet (Shamroze, 16 Dec).
    seen = None
    if last_beat is not None and not pd.isna(last_beat):
        seen = {"at": last_beat.tz_convert(PKT).strftime("%H:%M"),
                "old": not healthy}
    st.markdown(floors_view.page(mode, floors_view.tiles(df, usual, now),
                                 LINK_BASE, days_used, seen=seen),
                unsafe_allow_html=True)
    st.markdown(anchor("ov-people"), unsafe_allow_html=True)
    st.markdown(overview.campus_body(figures, mode, LINK_BASE, tariff=win),
                unsafe_allow_html=True)
    _done()

if view == "Today":
    guarded("Today", show_today, df, now)
    _done()

if view == FM_VIEW:
    guarded("The AI Facility Manager", show_facility_manager, df, now)
    _done()

if view == ASSETS_VIEW:
    guarded("The assets", show_assets, df, now)
    _done()

if view == WA_VIEW:
    guarded("WhatsApp Ops", show_wa_ops, df, now)
    _done()

if view == SIM_VIEW:
    guarded("The simulator", show_simulator, df, now)
    _done()

if view == REPORTS_VIEW:
    guarded("The reports", show_reports, df, now)
    _done()

if view == "Desks":
    show_seating(mode, now.tz_convert(PKT).date(), campus)
    try:
        show_meeting_rooms(mode, now.tz_convert(PKT).date(), campus)
    except Exception as e:                                  # noqa: BLE001
        st.caption("Meeting rooms could not be drawn (%s)." % type(e).__name__)
    _done()

if view == "Monitor":
    guarded("The monitor", show_monitor, df, now)
    _done()

if view == "Management Preview":
    guarded("The management preview", show_management, df, now)
    _done()

cooled = df[df["has_unit"]]
acting = df[df["level"].isin(["Red", "Amber"])]

if view == "Rooms":
    hunt = st.text_input("Find a room", placeholder="name or part of one")
    if hunt:
        found = df[df["room"].str.contains(hunt, case=False, na=False)]
        if found.empty:
            st.info("No room here matches %r." % hunt)
        else:
            st.markdown(
                '<div style="font-size:.8rem;color:%s;margin-bottom:6px;">'
                '%d room%s matching “%s”</div>%s'
                % (MUTED, len(found), "" if len(found) == 1 else "s",
                   html.escape(hunt),
                   "".join(linked(status_row(row), row["room"])
                           for _, row in found.iterrows())),
                unsafe_allow_html=True)
        st.divider()
    st.markdown(
        # Wraps rather than squeezing: on a phone the line goes under the
        # heading instead of breaking "Every room" over two lines.
        '<div style="display:flex;flex-wrap:wrap;align-items:baseline;'
        'column-gap:10px;row-gap:2px;margin:0 0 6px;">'
        '<span style="font-size:1.1rem;font-weight:720;white-space:nowrap;">'
        'Every room</span><span style="font-size:.72rem;color:%s;">'
        '%d rooms &middot; who is in it, what its unit is doing, and its last'
        ' %d hours</span></div>%s' % (MUTED, len(df), STRIP_HOURS,
                                       rooms_key(df)),
        unsafe_allow_html=True)
    zones = [z for z in ZONE_ORDER if z in set(df["zone"])] + \
        sorted(set(df["zone"]) - set(ZONE_ORDER))
    halves = st.columns(2)

    # Zones go to whichever column is shorter, counted in rooms rather than in
    # zones. Alternating them left-right looks even and is not: here it put
    # Offices, Cafe and Outside on one side and Basement and Server rooms on
    # the other -- twenty-six rows against four, with half the page empty. It
    # gets worse with each campus added, because a campus is more zones of
    # wildly different sizes.
    filled = [0, 0]
    for zone in zones:
        here = df[df["zone"] == zone]
        index = 0 if filled[0] <= filled[1] else 1
        filled[index] += len(here)
        note = ""
        if zone == "Server rooms":
            note = (' <span style="letter-spacing:0;text-transform:none;">'
                    '&middot; cooled on purpose, never flagged</span>')
        halves[index % 2].markdown(
            '<div style="font-size:.63rem;letter-spacing:.14em;color:%s;'
            'margin:11px 0 4px;">%s &middot; %d%s</div>%s'
            % (MUTED, zone.upper(), len(here), note,
               "".join(linked(status_row(row), row["room"])
                       for _, row in here.iterrows())),
            unsafe_allow_html=True)
    # Counted, not asserted. This line used to say flatly that no unit had
    # been calibrated, which stayed on the page after the first one was --
    # so the page was telling the reader to disregard the very badge it had
    # just started filling in.
    # 19 Nov: it said "2 of 21 units are calibrated" -- 2 rooms reading on
    # or off at that moment, of 21 rooms with a unit, while 7 units were
    # calibrated. Units read and rooms showing a state are said apart.
    import campus_view
    read = campus_view.calibrated_counts()
    units_all = int(cooled["ac_count"].fillna(1).sum()) if len(cooled) else 0
    units_read = int(sum(min(int(read.get(r, 0)), int(c or 1)) for r, c in
                         zip(cooled["room"], cooled["ac_count"].fillna(1))))
    known = int(cooled["ac_state"].notna().sum()) if len(cooled) else 0
    if units_read == 0:
        units = ("Every AC badge reads “?” because no unit has been"
                 " calibrated yet — that is unknown, not off.")
    elif known < len(cooled):
        units = ("A camera reads %d of the %d units in these rooms; %d"
                 " room%s show%s on or off right now, the rest “?”, which is"
                 " unknown, not off."
                 % (units_read, units_all, known, "" if known == 1 else "s",
                    "s" if known == 1 else ""))
    else:
        units = "Every room shows on or off, so each badge is a reading."
    st.caption("The bar on each row is the last %d hours: blue where people"
               " were seen, grey where the room was empty, pale where nothing"
               " was recorded. %s Rooms with no unit show a dash, because"
               " there is nothing in them to be off." % (STRIP_HOURS, units))

elif view == "One room":
    names = list(df["room"])
    picked = clicked if clicked in names else (
        list(acting["room"])[0] if not acting.empty else names[0])
    chosen = st.selectbox("Room", names, index=names.index(picked))
    if chosen != clicked:
        st.query_params["room"] = chosen
    show_room_day(df, recent, chosen, now)

elif view == "Office use":
    guarded("Office use", show_office_use, mode, df, now)

elif view == "Who comes when":
    show_arrivals(df, now)

elif view == "Empty time":
    show_empty(df, now)

elif view == "Energy":
    show_energy(df, recent, now)

elif view == "Savings & peak":
    show_savings(now)

elif view == "Camera health":
    show_cameras(df, now)

elif view == "Look at the rooms":
    show_stills(cooled, now)

elif view == "Progress":
    show_progress(now)

elif view == "3D":
    show_twin(df, now, campus)

else:
    show_numbers(df, cooled, recent, now)

# The page is built: its signature, the curtain lifted.
_done()
