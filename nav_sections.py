"""The dashboard's way round: six sections, each a row of chips.

9 Dec (Shamroze: "bohat saare tabs khule hue hain ... messy", then "UI/UX
thoda boring ... international level"): the 21 views were 17 tabs in one
row (a phone saw four and scrolled sideways for the rest), four more under
"More" and all 21 again down the sidebar. Now six sections along the top
-- along the bottom on a phone, as an app's tab bar -- and the section's
views as chips under it.

A view keeps its name: the routing (`view == ...`), the links that open a
tab (?view=Energy) and the session's "view" all use it, so nothing that
worked before stops. Only the way to it changed. Today stays first and a
campus still opens on it.

Pure: names in, names and CSS out (no Streamlit).
"""

# (section, its Material Symbols icon, its views in order). A view the page
# does not offer (the energy edition, a laptop-only tab on the hosted page)
# is simply left out of its section; a section left empty is not shown.
SECTIONS = [
    ("Today", "space_dashboard", ["Today", "Overview", "Monitor"]),
    ("Energy", "bolt", ["Energy", "Savings & peak", "Empty time",
                        "Numbers & history", "Simulator"]),
    ("Rooms", "meeting_room", ["Rooms", "Office use", "One room",
                               "Who comes when", "Desks",
                               "Look at the rooms"]),
    ("Facilities", "engineering", ["AI Facility Manager", "Assets",
                                   "Reports", "WhatsApp Ops",
                                   "Camera health"]),
    ("3D", "view_in_ar", ["3D"]),
    ("Presence", "badge", ["Progress", "Management Preview"]),
]

# The chips' words where the view's own name is long or old ("Progress"
# became "Presence" on 28 Nov); the view's name itself is unchanged.
LABELS = {
    "Overview": "Campus live",
    "Numbers & history": "Numbers",
    "AI Facility Manager": "Facility Manager",
    "Look at the rooms": "Room pictures",
    "Progress": "Presence",
    "Management Preview": "Management",
}

ICONS = {
    "Today": "today", "Overview": "sensors", "Monitor": "monitoring",
    "Energy": "electric_meter", "Savings & peak": "savings",
    "Empty time": "hourglass_empty", "Numbers & history": "query_stats",
    "Simulator": "science",
    "Rooms": "grid_view", "One room": "door_front",
    "Office use": "groups",
    "Who comes when": "schedule", "Desks": "desk",
    "Look at the rooms": "photo_camera",
    "AI Facility Manager": "smart_toy", "Assets": "inventory_2",
    "Reports": "description", "WhatsApp Ops": "forum",
    "Camera health": "videocam",
    "3D": "view_in_ar",
    "Progress": "badge", "Management Preview": "insights",
}


def sections(views):
    """[(section, icon, [views])] for the views this page offers, in the
    sections' order. A view no section names goes to the last section
    shown, so a new tab is never unreachable."""
    offered = list(views)
    named = {v for _, _, vs in SECTIONS for v in vs}
    out = [(name, icon, [v for v in vs if v in offered])
           for name, icon, vs in SECTIONS]
    out = [s for s in out if s[2]]
    stray = [v for v in offered if v not in named]
    if stray and out:
        out[-1] = (out[-1][0], out[-1][1], out[-1][2] + stray)
    elif stray:
        out = [("More", "more_horiz", stray)]
    return out


def section_of(view, secs):
    """The section a view sits in; the first section for a view none has."""
    for name, _, vs in secs:
        if view in vs:
            return name
    return secs[0][0] if secs else None


def views_of(name, secs):
    for n, _, vs in secs:
        if n == name:
            return vs
    return []


def label(view, icon=True):
    """A chip's text: its icon and its short name (Streamlit draws
    ":material/x:" as the icon)."""
    word = LABELS.get(view, view)
    mark = ICONS.get(view)
    return (":material/%s: %s" % (mark, word)) if icon and mark else word


def section_label(name, secs, icon=True):
    for n, mark, _ in secs:
        if n == name:
            return (":material/%s: %s" % (mark, n)) if icon else n
    return name


def css(t):
    """The sections' and chips' look, inside app_chrome's own <style>.

    t: rooms_dashboard.THEMES[mode]. On a wide screen the sections are a
    tray of pills, the open one filled; on a phone (640 px and under) they
    are a tab bar fixed along the bottom, icon over word, and the chips
    one row that scrolls sideways. The campus header folds to two rows."""
    accent = t["ink"]["Cool"]["bar"]
    accent_fg = t["ink"]["Cool"]["fg"]
    accent_bg = t["ink"]["Cool"]["bg"]
    # by the page's brightness: a list of exact colours went stale when the
    # palette changed (17 Dec), and the phone's tab bar came out white on dark
    pg = t["page"].lstrip("#")
    dark = sum(int(pg[i:i + 2], 16) for i in (0, 2, 4)) < 3 * 96
    glass = "rgba(35,40,49,.94)" if dark else "rgba(252,252,251,.94)"
    lift = ("0 1px 0 rgba(255,255,255,.03) inset" if dark else
            "0 1px 2px rgba(0,0,0,.04), 0 8px 24px rgba(40,30,10,.06)")
    k = dict(t, accent=accent, accent_fg=accent_fg, accent_bg=accent_bg,
             glass=glass, lift=lift)
    return (
        # the chips' scroll helper (a 0-px frame) takes no room in the page
        " .st-key-nav_scroll { position: absolute !important; height: 0"
        " !important; overflow: hidden !important; margin: 0 !important; }"
        # -- the sections: a tray of pills, the open one filled
        " .st-key-nav_section [role='radiogroup'] { background: %(surface)s"
        " !important; border: 1px solid %(line)s !important;"
        " border-radius: 16px !important; padding: 5px !important;"
        " gap: 4px !important; box-shadow: %(lift)s; flex-wrap: nowrap"
        " !important; width: fit-content; max-width: 100%%; overflow-x: auto;"
        " scrollbar-width: none; }"
        # 10 Dec audit: at 700-1000 px beside the sidebar the pills shrank
        # to "T..." / "En..."; now each keeps its word and the tray scrolls
        " .st-key-nav_section div[data-testid='stButtonGroup'] button"
        " { flex: 0 0 auto; }"
        " .st-key-nav_sub [role='radiogroup'], .st-key-nav_sub [role='group']"
        " { overflow-x: auto; scrollbar-width: none; }"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button"
        " { flex: 0 0 auto; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button { min-height: 42px !important;"
        " padding: 0 16px !important; border-radius: 11px !important;"
        " transition: background .15s ease; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button p { font-size: 14.5px !important;"
        " font-weight: 620 !important; letter-spacing: -.005em; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button [data-testid='stIconMaterial']"
        " { color: %(muted)s; font-size: 19px; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button[aria-checked='true']"
        " { background: %(text)s !important; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button[aria-checked='true'] p,"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button[aria-checked='true']"
        " [data-testid='stIconMaterial'] { color: %(page)s !important; }"
        # -- the section's views: chips, the open one in the people blue
        " .st-key-nav_sub [role='radiogroup'], .st-key-nav_sub [role='group']"
        " { background: transparent !important; border: none !important;"
        " padding: 0 !important; gap: 8px !important; box-shadow: none"
        " !important; }"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button { background: %(surface)s !important;"
        " border: 1px solid %(line)s !important; border-radius: 999px"
        " !important; min-height: 34px !important; padding: 0 13px"
        " !important; }"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button p { font-size: 13px !important;"
        " font-weight: 600 !important; color: %(muted)s !important; }"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button [data-testid='stIconMaterial']"
        " { font-size: 16px; color: %(muted)s; }"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button[aria-checked='true'],"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button[kind*='Active']"
        " { background: %(accent_bg)s !important; border-color: %(accent)s"
        " !important; }"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button[aria-checked='true'] p,"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button[aria-checked='true']"
        " [data-testid='stIconMaterial'], .st-key-nav_sub"
        " button[kind*='Active'] p, .st-key-nav_sub div[data-testid='stButtonGroup'] button[kind*='Active']"
        " [data-testid='stIconMaterial'] { color: %(accent_fg)s"
        " !important; }"
        # -- a phone: the sections become the app's tab bar at the bottom
        " @media (max-width: 640px) {"
        " .st-key-nav_section { position: fixed !important; left: 0;"
        " right: 0; bottom: 0; z-index: 9985; margin: 0 !important;"
        " width: 100vw !important; padding: 4px 4px"
        " calc(4px + env(safe-area-inset-bottom)) !important;"
        " background: %(glass)s; -webkit-backdrop-filter: blur(16px);"
        " backdrop-filter: blur(16px); border-top: 1px solid %(line)s; }"
        " .st-key-nav_section [role='radiogroup'] { background: transparent"
        " !important; border: none !important; box-shadow: none !important;"
        " padding: 0 !important; gap: 0 !important; width: 100%%"
        " !important; max-width: 100%%; justify-content: space-around; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button { flex: 1 1 0 !important; min-width: 0"
        " !important; min-height: 54px !important; padding: 4px 0"
        " !important; border-radius: 12px !important; background:"
        " transparent !important; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button > div,"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button span[data-has-shortcut]"
        " { display: flex !important; flex-direction: column !important;"
        " align-items: center !important; gap: 1px !important; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button p { font-size: 10.5px !important;"
        " font-weight: 600 !important; white-space: nowrap; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button [data-testid='stIconMaterial']"
        " { font-size: 23px !important; margin: 0 !important; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button[aria-checked='true']"
        " { background: transparent !important; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button[aria-checked='true'] p,"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button[aria-checked='true']"
        " [data-testid='stIconMaterial'] { color: %(accent)s !important; }"
        " .st-key-nav_section div[data-testid='stButtonGroup'] button[aria-checked='true']"
        " [data-testid='stIconMaterial'] { background: %(accent_bg)s;"
        " border-radius: 999px; padding: 1px 14px; }"
        " div[data-testid='stMainBlockContainer'], .block-container"
        " { padding-bottom: calc(96px + env(safe-area-inset-bottom))"
        " !important; }"
        " .st-key-chat_corner { bottom: calc(76px +"
        " env(safe-area-inset-bottom)) !important; }"
        " .st-key-nav_sub [role='radiogroup'], .st-key-nav_sub [role='group']"
        " { flex-wrap: nowrap !important; overflow-x: auto;"
        " scrollbar-width: none; -webkit-overflow-scrolling: touch;"
        " -webkit-mask-image: linear-gradient(90deg, #000 88%%,"
        " transparent); mask-image: linear-gradient(90deg, #000 88%%,"
        " transparent); }"
        " .st-key-nav_sub [role='radiogroup']::-webkit-scrollbar"
        " { display: none; }"
        " .st-key-nav_sub div[data-testid='stButtonGroup'] button { flex: 0 0 auto !important; }"
        # the campus header in two rows, not four
        " .ec-top { gap: 8px !important; row-gap: 6px !important;"
        " padding: 2px 0 6px !important; }"
        " .ec-brand .prod, .ec-when { display: none !important; }"
        " .ec-brand .mark, .ec-brand .mark svg { height: 18px !important; }"
        " .ec-live, .ec-theme { font-size: 11.5px !important; padding: 3px"
        " 9px !important; }"
        " .ec-title { margin: 0 0 2px !important; gap: 10px !important; }"
        " }" % k) + MOTION


# 10 Dec (Shamroze: "bohat khoobsurat, achha, fast"): short, quiet motion --
# 150-250 ms, opacity and a few pixels only (cheap on a phone). A view
# fades up when it opens (a tab change draws it new); the chat and other
# popovers, menus and dialogs grow in from their button; an expander's
# body slides open and, where the browser can (::details-content), shut.
# A reader who asked for less motion gets none of it.
MOTION = (
    " @keyframes ec-in { from { opacity: 0; transform: translateY(6px); }"
    " to { opacity: 1; transform: none; } }"
    " @keyframes ec-pop { from { opacity: 0; transform: translateY(8px)"
    " scale(.97); } to { opacity: 1; transform: none; } }"
    " @keyframes ec-fade { from { opacity: 0; } to { opacity: 1; } }"
    # opacity only: a transform here would hold the page's fixed parts
    # (the opening curtain, the chat button, the phone's tab bar) inside
    # their block while it ran (10 Dec audit: the curtain's words over the
    # header)
    " div[data-testid='stMainBlockContainer'] > div"
    "[data-testid='stVerticalBlock'] > div { animation: ec-fade .22s"
    " ease-out; }"
    " div[data-testid='stPopoverBody'] { animation: ec-pop .2s"
    " cubic-bezier(.2,.8,.2,1) both; transform-origin: bottom right; }"
    " div[data-baseweb='popover'] > div, div[role='dialog'] { animation:"
    " ec-fade .16s ease-out both; }"
    " details[open] [data-testid='stExpanderDetails'] { animation: ec-in"
    " .2s ease-out both; }"
    " div[data-testid='stVerticalBlockBorderWrapper'] { transition:"
    " box-shadow .2s ease, transform .2s ease; }"
    " @supports selector(::details-content) {"
    " [data-testid='stExpander'] details::details-content { transition:"
    " opacity .18s ease, content-visibility .18s allow-discrete; opacity: 0; }"
    " [data-testid='stExpander'] details[open]::details-content { opacity:"
    " 1; } }"
    " @media (prefers-reduced-motion: reduce) { *, *::before, *::after"
    " { animation-duration: .01ms !important; animation-iteration-count: 1"
    " !important; transition-duration: .01ms !important; scroll-behavior:"
    " auto !important; } }")
