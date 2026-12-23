"""The corner chat's help, A to Z (17 Dec).

Shamroze: "jo naya banda ho use poore project ke baare mein poochna ho ...
sab kuch hi bataye A to Z ... 3D dekhni ho ... koi link dena ho" and "peak
hour kab hote hain aur off peak kab". Short answers, K-Electric's Kineto
way: a few lines, then chips for the next question. Links are the page's
own (relative "?campus=...&view=..." links, built by the page), so they
open the same page on the laptop and on the hosted one alike.

Pure: no Streamlit. info: {"peak": (18.5, 22.5) hours, "links": {view:
href}, "campus": "140-H"}.
"""

TOPICS = [("about", "About"), ("how", "How it works"),
          ("peak", "Peak hours"), ("pages", "Pages & links"),
          ("3d", "3D"), ("right", "How right?"), ("privacy", "Privacy")]

# KE's A2-B time-of-use rates on the Nov-26 bills (before tax and the fixed
# charge; every A2-B meter of both campuses had these, and Rs 71-85 a unit
# all in); update from a new bill when KE changes them
RATE_OFF, RATE_PEAK = 35.15, 43.82
FIXED_RS_KW = 1250


def clock(h):
    """18.5 -> '6:30 pm'."""
    hh, mm = int(h) % 24, int(round((h - int(h)) * 60))
    return "%d:%02d %s" % (hh % 12 or 12, mm, "am" if hh < 12 else "pm")


def link(info, view, text=None):
    href = (info.get("links") or {}).get(view)
    return "[%s](%s)" % (text or view, href) if href else (text or view)


def answer(key, info=None):
    info = info or {}
    if key == "about":
        return ["**Disrupt Workplace** — the offices' own CCTV, used to catch ACs "
                "running in empty rooms.",
                "Two campuses: **140-H** and **141-C/D**.",
                "It sends an alert, counts the waste in rupees, and keeps "
                "every KE bill and meter reading.",
                "Since the alerts (3 Dec), see “Before vs after”."]
    if key == "how":
        return ["1. Every few minutes the office laptop looks at each "
                "room's camera.",
                "2. An AI model counts the people in it, on the laptop.",
                "3. The AC's display or louvre says on or off.",
                "4. **Empty + AC on** → an alert and the rupees it costs.",
                "Numbers go to the page. The only pictures: empty rooms, "
                "blurred first."]
    if key == "right":
        import trust_view
        rows = info.get("truth")
        return trust_view.lines(trust_view.for_campus(
            trust_view.load() if rows is None else rows,
            info.get("campus"))) or ["Not measured yet."]
    if key == "peak":
        a, b = info.get("peak") or (18.5, 22.5)
        return ["**Peak:** %s – %s, every day (our setting; KE shifts it "
                "a little by season — the bill says)." % (clock(a), clock(b)),
                "**Off-peak:** the other %.0f hours." % (24 - (b - a)),
                "Rates (A2-B, Nov-26 bill): off-peak **Rs %.2f**, peak "
                "**Rs %.2f** a unit, before tax." % (RATE_OFF, RATE_PEAK),
                "With tax and fixed charges a unit costs about Rs 71–85.",
                "Fixed charge = the month's **MDI** kW × Rs %s." % (
                    "{:,}".format(FIXED_RS_KW))]
    if key == "pages":
        return ["• %s — what to do now" % link(info, "Today"),
                "• %s — meters, bills, before vs after" % link(info,
                                                              "Energy"),
                "• %s — every room, people and AC" % link(info, "Rooms"),
                "• %s — the waste and the peak hours' cost" % link(
                    info, "Savings & peak"),
                "• %s — walk the building" % link(info, "3D"),
                "• %s — issues and work orders" % link(
                    info, "AI Facility Manager", "Facility Manager")]
    if key == "3d":
        return ["The **3D** tab: walk the building floor by floor, with "
                "people and ACs live from the cameras.",
                "Type a room or a question there (“cafe”, “what needs me "
                "now?”): it flies to the place, and “Show the way” draws "
                "the way from the Reception.",
                "Tap a room, an AC or the genset for its card and history.",
                "On a phone: walk mode, and turn the phone to look around.",
                "Open it: %s" % link(info, "3D", "3D")]
    if key == "privacy":
        return ["The page gets counts. The only camera pictures that leave "
                "the office laptop are of empty rooms, blurred first.",
                "The 141 gym's camera is never opened 15:00–20:00.",
                "Bills and meters: no account or meter numbers on the page."]
    return ["Anything about this page, A to Z. Pick a topic 👇"]


def buttons(key=None):
    """The topics as chips, the one just answered left out; then the main
    menu."""
    out = [("go:" + k, lab) for k, lab in TOPICS if k != key]
    if key == "peak":
        out.insert(0, ("go:mdi", "Peak (MDI)"))
    return out + [("go:menu", "Main menu")]
