"""disrupt.com's touch, in one place (17 Dec night, Shamroze: "disrupt.com
ki theme rakho, venture building ki ... theme bhi, logo bhi ... pata chalna
chahiye ke disrupt.com ke liye bana hai ... dark bhi, light bhi").

Read off disrupt.com itself that night:
* Geist for words and figures, Source Serif 4 for headings. Both are free
  (SIL OFL) and served by Google Fonts to the reader's browser. Without the
  network, Segoe UI / SF and Georgia stand in.
* A sand colour for captions and the big figure.
* A horizon, blue into sand into orange: the light behind its portal.

Pure strings, no imports: the loading curtain uses them before pandas is
loaded.
"""

FONT = ('"Geist","Inter","Segoe UI Variable Text","Segoe UI",-apple-system,'
        'BlinkMacSystemFont,"SF Pro Text",system-ui,Roboto,"Helvetica Neue",'
        'sans-serif')
SERIF = '"Source Serif 4","Source Serif Pro",Georgia,"Times New Roman",serif'
FONT_IMPORT = ('@import url("https://fonts.googleapis.com/css2?family=Geist:'
               'wght@300..700&family=Source+Serif+4:opsz,wght@8..60,300..600'
               '&display=swap");')
# the sand on black (disrupt.com's own), and a deeper one that reads on white
BRAND_DARK, BRAND_LIGHT = "#f3d5ba", "#8a5a32"
HORIZON = ("linear-gradient(90deg,transparent,#2b45ff 18%,#f3d5ba 52%,"
           "#ff8a3d 82%,transparent)")
# the moving bar of the curtain and the "Opening ..." note
BAR = "linear-gradient(90deg,#2b45ff,#f3d5ba,#ff8a3d)"
# a faint glow of the horizon behind the front door's big figure
GLOW = {"dark": "radial-gradient(60% 70% at 18% 45%,rgba(43,69,255,.22),"
                "transparent 70%),radial-gradient(45% 60% at 46% 75%,"
                "rgba(255,138,61,.10),transparent 70%)",
        "light": "radial-gradient(60% 70% at 18% 45%,rgba(43,69,255,.07),"
                 "transparent 70%),radial-gradient(45% 60% at 46% 75%,"
                 "rgba(255,138,61,.07),transparent 70%)"}


def brand(theme):
    """The sand for this theme."""
    return BRAND_DARK if theme == "dark" else BRAND_LIGHT
