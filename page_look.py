"""How the page looks: the two themes' colours, the password door and the bar
along the top. Pure strings of CSS and HTML; taken out of rooms_dashboard.py
on 23 Dec, unchanged."""
import html

import nav_sections
import overview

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
        # Streamlit's own notice to developers (23 Dec: "Install the official
        # Streamlit skills", over the corner of the laptop's page)
        "[data-testid='stSkillsNudge'] { display: none !important; } "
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
        # Streamlit gives every piece of text its own Source Sans, so half
        # the page was in other letters than the rest (23 Dec).
        ".stApp [data-testid='stCaptionContainer'] p,"
        " .stApp [data-testid='stMarkdownContainer']"
        " { font-family: %(font)s; }"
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
        # (the circle, not the words beside it: newer Streamlit keeps both in
        # one box, and every unchosen word stood in a frame, 23 Dec)
        " .stApp [data-testid='stRadio'] label:has(input:not(:checked))"
        " > div:first-of-type > div:not([data-testid])"
        " { background: %(surface)s !important;"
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
