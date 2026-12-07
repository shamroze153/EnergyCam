"""The corner chat (7 Dec, Shamroze: "K-Electric jaisa chat ... meter
reading dalni? bills dekhne? ac stats dekhne? kab se kab tak employees
hote") -- a small button at the page's corner opens it; it greets, offers
four choices as buttons and answers from the app's own figures.

Rule-based only: typed words are matched to the choices by keywords
(English and Roman Urdu); nothing is sent to any outside AI service. It
never shows a camera picture, a person's name, or a meter's account or
serial number -- only what the pages already show: the meters by their
label, rooms, and teams' hours (counts and clock times).

A reading goes in through the page's own save (rooms_dashboard.
write_reading, the readings form's), after the form's own checks
(`check_reading`): a number lower than the reading before, or higher than
one after, is never saved; far more than the meter could use asks again.
The chat sits inside the page, so the page's password (DASHBOARD_PASSWORD)
is the chat's too -- as for the form.

Pure functions first (`intent`, `parse_*`, `step` and the answers), then a
thin Streamlit part (`render`) that rooms_dashboard draws in guarded().
"""

import html
import re
from datetime import date, datetime, time, timedelta

CHOICES = [("reading", "Enter a meter reading"),
           ("bills", "See the bills"),
           ("ac", "AC stats"),
           ("hours", "When are teams in?")]

GREETING = ("Assalam o Alaikum! I am the EnergyCam assistant. What would "
            "you like to do? Tap a choice or type it (e.g. “reading "
            "dalni”, “bill”, “ac”, “kab "
            "aate”).")

# Keywords per choice, English and Roman Urdu. Matched as whole words
# (after lower-casing); a phrase counts double. Order breaks ties.
KEYWORDS = {
    "reading": ["reading", "readings", "meter", "dalni", "dalna", "daalni",
                "daalna", "dalo", "likhni", "likhna", "enter", "parha",
                "padha", "add", "type", "meter reading", "reading dalni"],
    "bills": ["bill", "bills", "bijli", "units", "unit", "electricity",
              "kharcha", "kharch", "kitna", "kitne", "cost", "payment",
              "mahina", "month", "bill dekhna", "kitna bill"],
    "ac": ["ac", "acs", "a/c", "aircon", "air", "conditioner", "cooling",
           "thanda", "waste", "zaya", "khali", "empty", "chal", "chalra",
           "chal raha", "chal rahe", "ac stats"],
    "hours": ["kab", "aate", "ate", "aty", "jaate", "jate", "jaty",
              "employee", "employees", "staff", "team", "teams", "timing",
              "timings", "hours", "office", "log", "maintenance", "arrive",
              "leave", "when", "kab aate", "kab jate", "office time"],
}
MENU_WORDS = {"menu", "help", "hi", "hello", "salam", "aoa", "assalam",
              "start", "back", "wapas", "cancel", "band", "stop", "nahi",
              "chhoro", "chodo", "reset", "home"}
YES_WORDS = {"yes", "y", "haan", "han", "ha", "ji", "jee", "ok", "okay",
             "save", "theek", "thik", "sahi", "kardo", "krdo"}
NO_WORDS = {"no", "n", "nahi", "nai", "na", "mat", "galat", "change"}


def _words(text):
    return re.findall(r"[a-z0-9/]+", str(text or "").lower())


def intent(text):
    """Which choice typed words mean: "reading", "bills", "ac", "hours",
    "menu" or None. Plain rules -- each keyword found scores one, a phrase
    two; the highest wins, ties in CHOICES' order."""
    words = _words(text)
    if not words:
        return None
    joined = " " + " ".join(words) + " "
    scores = {}
    for key, kws in KEYWORDS.items():
        s = 0
        for kw in kws:
            if " " in kw:
                s += 2 if (" " + kw + " ") in joined else 0
            elif kw in words:
                s += 1
        scores[key] = s
    best = max(scores.values())
    if best == 0:
        return "menu" if set(words) & MENU_WORDS else None
    for key, _ in CHOICES:
        if scores[key] == best:
            return key
    return None


def parse_number(text):
    """The meter's number in what was typed: "1,23,456" or "123456.0" ->
    123456.0; None when there is no number, or more than one."""
    t = str(text or "").replace(",", "").replace("٬", "")
    found = re.findall(r"\d+(?:\.\d+)?", t)
    if len(found) != 1:
        return None
    v = float(found[0])
    return v if v > 0 else None


def parse_day(text, today):
    """The day a reading was taken: today / aaj, yesterday / kal, parson,
    or a date (07/12, 7-12-2026, 2026-12-07). None if not understood; a day
    after today is refused (None)."""
    t = str(text or "").strip().lower()
    words = set(_words(t))
    if words & {"today", "aaj", "aj", "abhi", "now"}:
        return today
    if words & {"yesterday", "kal", "kl"}:
        return today - timedelta(days=1)
    if words & {"parson", "parso"}:
        return today - timedelta(days=2)
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    try:
        if m:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        else:
            m = re.search(r"(\d{1,2})[/\-.](\d{1,2})(?:[/\-.](\d{2,4}))?", t)
            if not m:
                return None
            y = int(m.group(3)) if m.group(3) else today.year
            y = y + 2000 if y < 100 else y
            d = date(y, int(m.group(2)), int(m.group(1)))
            if not m.group(3) and d > today:
                d = date(y - 1, d.month, d.day)
    except ValueError:
        return None
    return d if d <= today else None


def parse_time(text):
    """A clock time: "18:30", "6:30 pm", "6pm", "9 am", "subah 9",
    "shaam 6" -> time; None if not understood."""
    t = str(text or "").strip().lower()
    m = re.search(r"(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?", t)
    if not m:
        return None
    h, mins = int(m.group(1)), int(m.group(2) or 0)
    half = m.group(3)
    words = set(_words(t))
    if not half and words & {"shaam", "sham", "raat", "evening", "night",
                             "dopahar", "dopehar"} and h < 12:
        half = "pm"
    if half == "pm" and h < 12:
        h += 12
    if half == "am" and h == 12:
        h = 0
    if h > 23 or mins > 59:
        return None
    return time(h, mins)


_METER_STOP = {"floor", "and", "meter", "the", "+"}
_METER_ALIAS = {"gf": "ground", "neeche": "ground", "nichy": "ground",
                "1st": "first", "upar": "first", "oopar": "first",
                "cafeteria": "cafe"}


def match_meter(text, meters):
    """The meter typed: its place in the list ("1", "2") or a word of its
    label ("ground", "cafe", "gf"). meters [(code, label)]. None if not one
    meter."""
    words = [_METER_ALIAS.get(w, w) for w in _words(text)]
    if len(words) == 1 and words[0].isdigit():
        i = int(words[0]) - 1
        return meters[i][0] if 0 <= i < len(meters) else None
    hits = []
    for code, label in meters:
        mine = set(_words(label)) - _METER_STOP
        if set(words) & mine or code.lower() in words:
            hits.append(code)
    return hits[0] if len(hits) == 1 else None


def n(v):
    """12345.6 -> '12,346'."""
    return format(int(round(float(v))), ",")


def clock(h):
    """10.25 (hours) -> '10:15 am'."""
    if h is None:
        return "–"
    m = int(round(float(h) * 60)) % (24 * 60)
    hh, mm = m // 60, m % 60
    return "%d:%02d %s" % (hh % 12 or 12, mm, "am" if hh < 12 else "pm")


def when_text(at):
    """A reading's moment, as the form says it: 'Mon 7 Dec, 6:05 pm'."""
    return (at.strftime("%a %d %b, %I:%M %p").replace(" 0", " ")
            .replace("AM", "am").replace("PM", "pm"))


# ------------------------------------------------------------- the answers

def bills_lines(p):
    """today_view.power's dict as short lines, meter by meter: the last
    whole day, this bill so far / expected, the last bill and the same
    month in other years -- units (kWh for the AC a camera reads)."""
    if not p or not p.get("cols"):
        return ["No meter readings for this campus yet. Meters are read at "
                "140-H; open its page."]
    out = []

    def block(label, cells):
        parts = ["• %s: %s %s" % (col, n(v),
                                       "kWh" if "AC" in col else "units")
                 for col, v in zip(p["cols"], cells) if v is not None]
        return ["**%s**" % label] + (parts or ["• no figures yet"])
    for label, cells in p["rows"]:
        out += block(label, cells)
    if len(p["rows"]) > 1 and any(v is not None for v in p["total"]):
        out += block("Both meters", p["total"])
    pace = p.get("pace")
    if pace and pace.get("units"):
        line = "This bill (%s) is heading for about %s units" % (
            pace.get("span") or "this cycle", n(pace["units"]))
        if pace.get("rs"):
            line += ", about Rs %s" % n(pace["rs"])
        out.append(line + ".")
    if p.get("left_out"):
        out.append("Not complete (a meter's bill missing): %s."
                   % ", ".join(p["left_out"]))
    out.append("All figures are units (kWh), from the meters and the bills.")
    return out


def ac_lines(live, today=None, private=()):
    """live: live_ac.rows' dicts (units a camera reads); today:
    energy_rooms.totals of today's AC ledger so far. Only units a camera
    sees count as waste. A private-hours room is no fault (left out)."""
    out = []
    live = [r for r in live or [] if r.get("room") not in set(private)]
    on = [r for r in live if r.get("state") == "on"]
    waste = [r for r in on if r.get("waste")]
    if not live:
        out.append("No air conditioner on this campus is read by a camera "
                   "right now.")
    else:
        out.append("Right now: %d of %d rooms with an AC a camera reads have "
                   "it running." % (len(on), len(live)))
        if waste:
            out.append("**Running in an empty room now:**")
            for r in waste[:12]:
                many = (" (%d of %d units)" % (r["running"], r["count"])
                        if r.get("running") and r.get("count", 1) > 1 else "")
                out.append("• %s%s" % (r["room"], many))
            if len(waste) > 12:
                out.append("… and %d more." % (len(waste) - 12))
        else:
            out.append("No AC a camera reads is running in an empty room.")
    if today:
        rs, kwh = today.get("seen_waste_rs", 0.0), today.get("seen_waste_kwh",
                                                              0.0)
        if rs >= 1:
            out.append("Today so far: about **Rs %s** (%s kWh) of cooling in "
                       "empty rooms, seen by a camera." % (n(rs), n(kwh)))
        else:
            out.append("Today so far: no cooling of an empty room seen by a "
                       "camera.")
    out.append("Only units a camera reads are counted.")
    return out


def hours_lines(dh, campus=""):
    """today_view.dept_hours as lines -- teams only, never a person."""
    if not dh or not dh.get("campus"):
        return ["The attendance machines' days are not here yet for this "
                "campus."]

    def line(d, label):
        bits = ["half in by %s" % clock(d["typical"]),
                "80%% in by %s" % clock(d["most_in"])]
        if d.get("leave_from") is not None:
            bits.append("leaving from %s" % clock(d["leave_from"]))
        if d.get("most_gone") is not None:
            bits.append("90%% gone by %s" % clock(d["most_gone"]))
        return "**%s** (%d people): %s." % (label, d["people"],
                                             ", ".join(bits))
    out = ["Usual day over the last %d working days, by the attendance "
           "machines%s. Teams only." % (dh.get("days", 0),
                                         " at " + campus if campus else "")]
    out.append(line(dh["campus"], "Whole campus"))
    for d in dh.get("depts") or []:
        out.append(line(d, d["name"]))
    c = dh["campus"]
    if c.get("most_gone") is not None:
        out.append("Quiet for maintenance: before %s, and after %s."
                   % (clock(c["first"]), clock(c["most_gone"])))
    return out


def check_reading(readings, code, value, at, usual=None):
    """The readings form's own checks on one number (rooms_dashboard.
    _reading_form): against the reading before `at` (energy_view.
    reading_check), the one after (reading_fits: "high" refuses), and a
    jump far over the meter's usual day (reading_jump: asks again).
    {level: none / ok / odd / low, text, units, jump}."""
    import energy_view as ev
    before = ev.reading_before(readings, code, at)
    check = ev.reading_check(value, before, at, usual)
    check["jump"] = ev.reading_jump(check, usual)
    fit, why = ev.reading_fits(value, at, readings, code)
    if fit == "high":
        check.update(level="low", text=why, jump=False)
    return check


# ------------------------------------------------------- the conversation

def new_state():
    return {"flow": None, "stage": None, "meter": None, "value": None,
            "day": None, "at": None}


def menu_buttons(hours=True):
    return [(k, lab) for k, lab in CHOICES if hours or k != "hours"]


def step(state, said, ctx):
    """One turn. said: a button's value or typed text. ctx: what the page
    knows -- "meters" [(code, label)], "now" (local datetime), "hours_ok",
    and callables "bills"(), "ac"(), "hours"() -> lines, "last"(code) ->
    (reading, taken) or None, "check"(code, value, at) -> check_reading's
    dict, "save"(code, value, at) -> None (raises on failure).

    Returns (state, replies [str], buttons [(value, label)])."""
    state = dict(state or new_state())
    said = str(said or "").strip()
    low = said.lower()
    hours_ok = ctx.get("hours_ok", True)
    menu = menu_buttons(hours_ok)

    # a button's own value, or words that mean one, start a choice anew --
    # except in the middle of a reading, where words are its answers
    if said.startswith("go:"):
        choice = said[3:]
    elif state.get("flow") == "reading" and state.get("stage") and \
            not (set(_words(low)) & (MENU_WORDS - {"nahi"})):
        choice = None
    else:
        choice = intent(said)
    if choice == "menu" or (choice is None and not state.get("flow")):
        state = new_state()
        lead = [] if choice == "menu" or not said else [
            "Sorry, I did not get that. Pick one of these:"]
        return state, lead or [GREETING], menu
    if choice:
        state = new_state()
        if choice == "bills":
            return state, ctx["bills"](), menu
        if choice == "ac":
            return state, ctx["ac"](), menu
        if choice == "hours":
            if not hours_ok:
                return state, ["That is not part of this page."], menu
            return state, ctx["hours"](), menu
        if choice == "reading":
            meters = ctx.get("meters") or []
            if not meters:
                return state, ["This campus has no meter on the page. "
                               "Meter readings go in on 140-H's page."], menu
            state.update(flow="reading")
            if len(meters) == 1:
                return _ask_value(state, meters[0][0], ctx)
            state["stage"] = "meter"
            return state, ["Which meter?"], [
                ("m:" + c, lab) for c, lab in meters] + [("go:menu", "Back")]
        return state, [GREETING], menu
    return _reading_turn(state, said, ctx)


def _label(ctx, code):
    return dict(ctx.get("meters") or []).get(code, code)


def _ask_value(state, code, ctx):
    state.update(meter=code, stage="value")
    last = ctx["last"](code)
    head = ("Last reading: **%s** (%s)." % (n(last[0]), when_text(last[1]))
            if last else "No reading yet on this meter.")
    return state, ["**%s meter.** %s" % (_label(ctx, code), head),
                   "Type the whole number on the meter."], [
                       ("go:menu", "Cancel")]


def _ask_day(state):
    state["stage"] = "day"
    return state, ["When was it read? Tap one, or type a date "
                   "(e.g. 05/12)."], [
        ("d:today", "Today, just now"), ("d:yesterday", "Yesterday"),
        ("go:menu", "Cancel")]


def _reading_turn(state, said, ctx):
    stage = state.get("stage")
    meters = ctx.get("meters") or []
    now = ctx["now"]
    if stage == "meter":
        code = said[2:] if said.startswith("m:") else match_meter(said,
                                                                  meters)
        if code not in dict(meters):
            return state, ["Which meter? Tap one."], [
                ("m:" + c, lab) for c, lab in meters] + [
                    ("go:menu", "Back")]
        return _ask_value(state, code, ctx)
    if stage == "value":
        v = parse_number(said)
        if v is None:
            return state, ["Please type only the number on the meter, "
                           "e.g. 123456."], [("go:menu", "Cancel")]
        state["value"] = v
        return _ask_day(state)
    if stage == "day":
        key = said[2:] if said.startswith("d:") else said
        if key == "today":
            d = now.date()
        else:
            d = parse_day(key, now.date())
        if d is None:
            return state, ["I did not get the day. Tap one, or type it as "
                           "dd/mm (not a day after today)."], [
                ("d:today", "Today, just now"), ("d:yesterday", "Yesterday"),
                ("go:menu", "Cancel")]
        state["day"] = d.isoformat()
        if d == now.date():
            # "just now", to five minutes, as the form's clock says it
            at = now.replace(minute=now.minute // 5 * 5, second=0,
                             microsecond=0)
            return _confirm(state, at, ctx)
        state["stage"] = "time"
        return state, ["At what time was it read? (e.g. 6:30 pm)"], [
            ("t:09:00", "9:00 am"), ("t:18:00", "6:00 pm"),
            ("go:menu", "Cancel")]
    if stage == "time":
        t = parse_time(said[2:] if said.startswith("t:") else said)
        if t is None:
            return state, ["Please type the time like 6:30 pm or 18:30."], [
                ("t:09:00", "9:00 am"), ("t:18:00", "6:00 pm"),
                ("go:menu", "Cancel")]
        d = date.fromisoformat(state["day"])
        at = now.tzinfo.localize(datetime.combine(d, t)) \
            if hasattr(now.tzinfo, "localize") else \
            datetime.combine(d, t).replace(tzinfo=now.tzinfo)
        if at > now:
            return state, ["That time has not come yet today. Type an "
                           "earlier time."], [("go:menu", "Cancel")]
        return _confirm(state, at, ctx)
    if stage == "confirm":
        w = set(_words(said))
        if said == "c:yes" or (w & YES_WORDS and not w & NO_WORDS):
            return _save(state, ctx)
        if said == "c:no" or w & NO_WORDS:
            state["stage"] = "value"
            state["value"] = None
            return state, ["OK, not saved. Type the number again."], [
                ("go:menu", "Cancel")]
        return state, ["Save it? Tap Yes or No."], _yes_no(state)
    return new_state(), [GREETING], menu_buttons(ctx.get("hours_ok", True))


def _yes_no(state):
    return [("c:yes", "Yes, save"), ("c:no", "No, change it")]


def _confirm(state, at, ctx):
    code, v = state["meter"], state["value"]
    state["at"] = at.isoformat()
    check = ctx["check"](code, v, at)
    if check.get("level") == "low":
        state.update(stage="value", value=None)
        return state, ["**Not saved:** %s" % (check.get("text") or
                                             "it does not fit the meter's "
                                             "other readings."),
                       "A meter only goes up. Check the number on the meter "
                       "and type it again."], [("go:menu", "Cancel")]
    state["stage"] = "confirm"
    lines = ["Save **%s meter: %s**, read %s?" % (_label(ctx, code), n(v),
                                                   when_text(at))]
    if check.get("units") is not None and check["units"] >= 0:
        lines.append("That is %s units since the reading before." %
                     n(check["units"]))
    if check.get("jump"):
        lines.append("⚠️ That is far more than this meter uses in "
                     "that time. Check the digits; save only if it is right.")
    elif check.get("level") == "odd" and check.get("text"):
        lines.append("Note: %s" % check["text"])
    return state, lines, _yes_no(state)


def _save(state, ctx):
    from datetime import datetime as _dt
    code, v = state["meter"], state["value"]
    at = _dt.fromisoformat(state["at"])
    menu = menu_buttons(ctx.get("hours_ok", True))
    try:
        ctx["save"](code, v, at)
    except PermissionError:
        return new_state(), ["Not saved: this page is connected read-only "
                             "for readings. An administrator has to allow it "
                             "once."], menu
    except Exception as e:                                  # noqa: BLE001
        return new_state(), ["Not saved (%s). Please try again, or use the "
                             "form on the Energy page." % type(e).__name__], \
            menu
    return new_state(), ["✅ Saved: %s meter %s, read %s." % (
        _label(ctx, code), n(v), when_text(at))], \
        [("go:reading", "Another reading")] + [
            b for b in menu if b[0] != "reading"]


# ------------------------------------------------------------- Streamlit

# 7 Dec (Shamroze: "bot ki picture kch lagado cute c ... dark nai"): a
# little robot is the corner button and the chat's face; the chat is drawn
# light on either theme of the page.
BOT_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
    "<line x1='32' y1='9' x2='32' y2='17' stroke='#2b4c7e' stroke-width='3'"
    " stroke-linecap='round'/><circle cx='32' cy='7' r='4.5' fill='#ffb703'/>"
    "<rect x='6' y='27' width='6' height='11' rx='3' fill='#2b4c7e'/>"
    "<rect x='52' y='27' width='6' height='11' rx='3' fill='#2b4c7e'/>"
    "<rect x='11' y='16' width='42' height='34' rx='15' fill='#ffffff'"
    " stroke='#2b4c7e' stroke-width='3'/>"
    "<rect x='17' y='23' width='30' height='17' rx='8.5' fill='#2b4c7e'/>"
    "<ellipse cx='25.5' cy='30.5' rx='3.4' ry='4' fill='#7ee0ff'/>"
    "<ellipse cx='38.5' cy='30.5' rx='3.4' ry='4' fill='#7ee0ff'/>"
    "<circle cx='26.6' cy='29.2' r='1.1' fill='#fff'/>"
    "<circle cx='39.6' cy='29.2' r='1.1' fill='#fff'/>"
    "<path d='M28.5 35.5 q3.5 3 7 0' stroke='#7ee0ff' stroke-width='2'"
    " fill='none' stroke-linecap='round'/>"
    "<circle cx='18' cy='44' r='2.6' fill='#ff9fb2'/>"
    "<circle cx='46' cy='44' r='2.6' fill='#ff9fb2'/>"
    "<rect x='23' y='52' width='18' height='7' rx='3.5' fill='#2b4c7e'/>"
    "</svg>")


def bot_uri():
    """The robot as a data: URI, for CSS and <img>."""
    from urllib.parse import quote
    return "data:image/svg+xml," + quote(BOT_SVG, safe=":/=' ")


_PANEL = 'div[data-testid="stPopoverBody"]:has(.chat-head)'
CHAT_CSS = """<style>
.st-key-chat_corner{position:fixed;right:14px;bottom:14px;z-index:9990;
width:auto !important;}
div.st-key-chat_corner div[data-testid="stPopover"] button{width:66px;
height:66px;min-height:66px;padding:0 !important;border-radius:50%% !important;
border:3px solid #fff !important;background:url("%(bot)s") center/50px
no-repeat,linear-gradient(160deg,#eaf4ff,#bfdcff) !important;
box-shadow:0 8px 22px rgba(43,76,126,.35);animation:chatbob 2.6s
ease-in-out infinite;}
div.st-key-chat_corner div[data-testid="stPopover"] button *{display:none;}
@keyframes chatbob{0%%,100%%{transform:translateY(0)}50%%{transform:
translateY(-4px)}}
%(p)s{background:#f7f9fd !important;color:#1d2433 !important;
border-radius:18px !important;border:1px solid #dbe4f3 !important;}
%(p)s p,%(p)s b,%(p)s div{color:#1d2433;}
%(p)s button{min-height:38px !important;padding:4px 12px !important;
background:#fff !important;color:#2b4c7e !important;
border:1.5px solid #cfdcf0 !important;border-radius:999px !important;
font-weight:650;}
%(p)s button:hover{background:#eaf3ff !important;border-color:#2b4c7e
!important;}
%(p)s button *{color:#2b4c7e !important;}
%(p)s [data-testid="stChatInput"],%(p)s [data-testid="stChatInput"] > div{
background:#fff !important;border-color:#cfdcf0 !important;
border-radius:14px !important;}
%(p)s [data-testid="stChatInput"] textarea{color:#1d2433 !important;
background:#fff !important;}
%(p)s [data-testid="stChatInputSubmitButton"]{background:#2b4c7e !important;
border-radius:50%% !important;border:0 !important;}
%(p)s [data-testid="stChatInputSubmitButton"] *{color:#fff !important;}
%(p)s [data-testid="stVerticalBlock"]{gap:.45rem;}
.chat-top{display:flex;align-items:center;gap:10px;margin:-4px 0 4px;
padding:8px 12px;border-radius:14px;background:linear-gradient(135deg,
#2b4c7e,#4a7cc7);}
.chat-face{display:block;width:24px;height:24px;flex:0 0 24px;
background:url("%(bot)s") center/contain no-repeat;}
.chat-face.big{width:42px;height:42px;flex:0 0 42px;border-radius:50%%;
background:url("%(bot)s") center/34px no-repeat,#eaf4ff;}
.chat-top .chat-head{font-weight:750;font-size:15px;color:#fff !important;}
.chat-top .chat-note{font-size:11.5px;color:#dbe8ff !important;}
.chat-row{display:flex;align-items:flex-end;gap:6px;margin:5px 26px 5px 0;}

.chat-b{background:#fff;border:1px solid #e1e8f4;color:#1d2433;
border-radius:14px 14px 14px 4px;padding:8px 11px;font-size:14px;
line-height:1.45;box-shadow:0 1px 2px rgba(43,76,126,.06);}
.chat-u{background:#2b4c7e;color:#fff !important;border-radius:14px 14px 4px
14px;padding:8px 11px;margin:5px 0 5px 44px;font-size:14px;
text-align:right;}
.chat-u b{color:#fff !important;}
</style>""" % {"bot": "%(bot)s", "p": _PANEL}


def chat_css():
    return CHAT_CSS.replace("%(bot)s", bot_uri())


def _md(text):
    """Escape for HTML, then **bold** -> <b>."""
    t = html.escape(str(text))
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


def bubble(who, lines, face=True):
    text = "<br>".join(_md(x) for x in lines)
    if who == "you":
        return '<div class="chat-u">%s</div>' % text
    if not face:
        return '<div class="chat-b">%s</div>' % text
    return ('<div class="chat-row"><i class="chat-face"></i><div class="chat-b">'
            '%s</div></div>' % text)


def render(make_ctx, hours_ok=True):
    """The corner button and its chat. make_ctx() -> step's ctx, built only
    when somebody talks to it (the figures are read then, not on every
    page). hours_ok: False in the energy-only edition (no teams' hours)."""
    import streamlit as st

    st.markdown(chat_css(), unsafe_allow_html=True)
    ss = st.session_state
    if "chat_log" not in ss:
        ss["chat_log"] = [("bot", [GREETING])]
        ss["chat_state"] = new_state()
        ss["chat_buttons"] = None

    def say(text, shown=None):
        ctx = make_ctx()
        ss["chat_log"].append(("you", [shown or text]))
        state, replies, buttons = step(ss["chat_state"], text, ctx)
        ss["chat_state"], ss["chat_buttons"] = state, buttons
        ss["chat_log"].append(("bot", replies))
        ss["chat_log"] = ss["chat_log"][-30:]

    def typed():
        t = (ss.get("chat_text") or "").strip()
        if t:
            say(t)

    def body():
        st.markdown('<div class="chat-top"><i class="chat-face big"></i><div>'
                    '<div class="chat-head">EnergyCam assistant</div>'
                    '<div class="chat-note">Here to help · answers from '
                    'this app’s own figures</div></div></div>',
                    unsafe_allow_html=True)
        try:
            box = st.container(height=240, border=False, autoscroll=True)
        except TypeError:
            box = st.container(height=240, border=False)
        with box:
            for who, lines in ss["chat_log"]:
                st.markdown(bubble(who, lines), unsafe_allow_html=True)
        buttons = ss.get("chat_buttons")
        if buttons is None:
            buttons = menu_buttons(hours_ok)
        for i, (value, label) in enumerate(buttons):
            kw = dict(key="chat_b%d_%s" % (len(ss["chat_log"]), i),
                      on_click=say, args=(value, label))
            try:
                st.button(label, width="stretch", **kw)
            except TypeError:
                st.button(label, use_container_width=True, **kw)
        st.chat_input("Type here…", key="chat_text", on_submit=typed)

    part = st.fragment(body) if hasattr(st, "fragment") else body
    with st.popover("\U0001F4AC Chat", key="chat_corner"):
        part()
