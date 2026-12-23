"""The corner chat (7 Dec, Shamroze: "K-Electric jaisa chat ... meter
reading dalni? bills dekhne? ac stats dekhne? kab se kab tak employees
hote") -- a small button at the page's corner opens it; it greets, offers
four choices as buttons and answers from the app's own figures.

Rule-based only: typed words are matched to the choices by keywords
(English, Roman Urdu, and Hindi letters as a phone's dictation writes them);
nothing is sent to any outside AI service. It never shows a person's name, or
a meter's account or serial number -- only what the pages already show: the
meters by their label, rooms, and teams' hours (counts and clock times). Its
only pictures (23 Dec, Shamroze: "along with picture") are the most wasting
rooms' (waste_view.py): empty, blurred on the laptop; none in the energy
edition.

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
import unicodedata
from datetime import date, datetime, time, timedelta, timezone

import brand
import let_pass

# 17 Dec, Shamroze on K-Electric's Kineto: "short and simple tm b esa
# bnaya kro" -- short chips, a one-line greeting, short answers.
# 17 Dec evening: "Solar vs genset" moved under Bills; "Help" holds the
# A to Z (chat_help.py) -- five chips, short words
CHOICES = [("today", "Today"),
           ("reading", "Meter reading"),
           ("bills", "Bills"),
           ("saving", "Before vs after"),
           ("ac", "AC now"),
           # 23 Dec (Shamroze: "bot me b dalskte ho ... konse room sbse zada
           # energy waste krte hyn along with picture ... kitne room monitor
           # kar rahe ho")
           ("waste", "Most waste"),
           ("watched", "What I watch"),
           ("help", "Help"),
           ("hours", "Teams in"),
           # 17 Dec night (Shamroze: the ideas "bot me dalna ... wahan Puch
           # skte easily"): emergency.py's answers behind one chip
           ("safety", "Safety & night")]
SAFETY = [("go:headcount", "Headcount now"),
          ("go:closing", "Closing checklist"),
          ("go:before_peak", "Before the peak"),
          ("go:ac_hours", "AC hours"),
          ("go:empties", "When rooms empty"),
          ("go:last_night", "Last night's AC")]

GREETING = ("Hi 👋 I'm NEXA. Tap a chip, or type a room's name — "
            "\"creative room\", \"finance\".")
HELP_KEYS = ("about", "how", "peak", "pages", "3d", "right", "privacy")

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
           "thanda", "khali", "empty", "chal", "chalra", "ac stats",
           "ac chal", "ac on", "ac on hai", "ac on hain", "ac abhi"],
    # 23 Dec: where the most is wasted, with pictures; what is watched
    "waste": ["waste", "wasted", "wasting", "wastage", "zaya", "most waste", "energy waste", "zyada waste",
              "waste room", "waste rooms", "sabse zyada", "sab se zyada",
              "konse room", "kon se room", "konsa room", "konse kamre",
              "worst", "worst rooms", "top rooms", "fuzool"],
    "watched": ["monitor", "monitors", "monitoring", "monitored", "watched",
                "watching", "coverage", "covered", "kitne room",
                "kitne rooms", "kitne kamre", "kitne ac", "kitne acs",
                "kitne camera", "kitne cameras", "how many rooms",
                "how many ac", "how many acs", "how many cameras",
                "total rooms", "total ac", "total acs", "kul room", "kul ac",
                "konse ac", "kon se ac"],
    "hours": ["kab", "aate", "ate", "aty", "jaate", "jate", "jaty",
              "employee", "employees", "staff", "team", "teams", "timing",
              "timings", "hours", "office", "log", "maintenance", "arrive",
              "leave", "when", "kab aate", "kab jate", "office time",
              "aata", "ata", "aati", "ati", "late", "kon late", "log aate",
              "baje aate", "baje aata", "baje aati", "baje jate"],
    "prices": ["solar", "genset", "gensets", "generator", "diesel", "fuel",
               "price", "prices", "rate", "rates", "sasta", "mehnga",
               "mehenga", "ke", "kesc", "unit price", "per unit",
               "k electric", "fuel average", "kitne ka unit"],
    # 17 Dec: every campus's KE bills (campus_bills.py)
    "campus_bills": ["campus", "campuses", "141", "141c", "141d", "sardi",
                     "garmi", "winter", "summer", "average", "avg", "season",
                     "campus bills", "all campuses", "sab campus",
                     "c ka kharcha", "d ka kharcha", "h ka kharcha",
                     "c ka bill", "d ka bill", "141 ka bill", "cd ka bill",
                     "campus ka bill"],
    # 17 Dec: EnergyCam's bills before and after its alerts (campus_bills)
    "saving": ["saving", "savings", "bachat", "bacha", "pehle", "baad",
               "before", "after", "energycam", "farq", "fark", "fayda",
               "faida", "before vs after", "pehle baad", "kitna bacha"],
    # 17 Dec: the half hour when the read ACs run together (mdi_watch)
    "mdi": ["mdi", "demand", "load", "kw", "fixed", "sanctioned",
            "ek saath", "peak load", "fixed charge", "max demand"],
    # 17 Dec evening: the bill against Karachi's heat (karachi_heat.py)
    "heat": ["weather", "mausam", "temperature", "temp", "heat", "thand",
             "thanda", "garmi ki wajah", "mausam ki wajah", "bill vs weather",
             "degree days", "cooler month", "bill zyada", "zyada kyun",
             "kyun zyada", "bill barh", "bill kam", "kam kyun"],
    # 17 Dec evening: ways to save (save_ideas.py)
    "ideas": ["ideas", "idea", "tips", "tip", "suggestion", "suggestions",
              "26", "setpoint", "ways to save", "save more", "kaise bachaye",
              "kaise bachayen", "aur bachat", "141 solar", "solar for 141",
              "solar lagana", "solar lagayen", "ac 26", "26 par", "26 pe",
              "paise bachane", "kaise kam ho", "bachaye", "bachayen",
              "bachayein", "bachaen", "bachana", "bachane", "bachat ke liye",
              "kahan bachat", "bachat ho sakti", "tareeqa", "tarika",
              "kar sakte"],
    # 17 Dec evening: the help, A to Z (chat_help.py)
    "help": ["help", "madad", "info", "information", "guide", "faq",
             "naya", "new", "a to z", "sab kuch", "help chahiye",
             "kar sakte ho", "kya kar sakte ho", "kar sakti ho"],
    "peak": ["peak", "offpeak", "tou", "peak kab", "peak time",
             "peak hour", "peak hours", "off peak", "peak timing"],
    "about": ["about", "project", "intro", "introduce", "explain",
              "project kya", "ye kya", "energycam kya", "nexa kya",
              "kya karta hai", "kya karti hai", "tum kon", "kon ho",
              "who are you"],
    "how": ["how", "kaise", "kese", "kaisay", "works", "working",
            "how it works", "kaam kaise", "kaise kaam", "kaise chalta"],
    "pages": ["page", "pages", "tab", "tabs", "link", "links", "kahan",
              "where", "open", "dashboard", "report", "reports", "excel",
              "pdf", "csv", "download"],
    "3d": ["3d", "twin", "walk", "model", "3d dekhni", "3d model",
           "3d kahan"],
    "privacy": ["privacy", "private", "picture", "pictures", "photo",
                "photos", "safe", "gym", "data safe", "tasveer", "record"],
    # 22 Dec: how right the numbers are (trust_view.py, truth.yaml)
    "right": ["accuracy", "accurate", "reliable", "trust", "bharosa",
              "how right", "how accurate", "how correct", "kitna sahi",
              "kitne sahi", "kitni sahi", "sahi number", "sahi numbers",
              "numbers sahi", "number sahi", "data sahi"],
    # 17 Dec night: night and safety (emergency.py)
    "safety": ["safety", "security", "guard", "guards", "suraksha",
               "night and safety", "safety and night"],
    "headcount": ["emergency", "headcount", "fire", "aag", "drill",
                  "evacuation", "evacuate", "andar", "inside", "head count",
                  "kitne andar", "andar kitne", "koi andar", "andar kaun",
                  "log andar", "abhi andar", "kitne log", "log hain",
                  "me log", "room me log",
                  "kon kon", "koi hai", "kitne banday", "kitne bande",
                  "how many people"],
    "closing": ["closing", "close", "checklist", "lock", "lockup", "chutti",
                "closing checklist", "office band", "band karne se pehle",
                "jane se pehle", "ghar jane"],
    # 22 Dec: when each room's AC goes on and off (ac_hours.py)
    "ac_hours": ["on karna", "off karna", "ac hours", "ac timing", "ac timetable", "ac schedule",
                 "ac kab", "kab ac", "ac on karna", "ac off karna",
                 "ac kis time", "ac kitne baje", "when to switch",
                 "ac band karna", "ac chalana", "ac band karwaun",
                 "ac band karun", "ac band karwana"],
    # 22 Dec: when a room, a floor or a department empties (closing_time.py)
    "empties": ["khali hota", "khali hoti", "khali hote", "khali hojata",
                "khali hojati", "khali ho jata", "khali ho jati",
                "khali kab", "kab khali", "baje khali", "empties",
                "empty when", "when empty", "rooms empty", "usually empty",
                "empty for the day", "forecast"],
    "before_peak": ["prepeak", "before peak", "peak se pehle",
                    "peak say pehle", "peak se pehly", "before the peak",
                    "kya band karna", "kya band karun", "switch off",
                    "peak shuru"],
    "last_night": ["raat", "night", "overnight", "last night", "kal raat",
                   "raat ka", "raat bhar", "raat ka hisaab", "night ac",
                   "raat ko", "raat me"],
    # 20 Dec (Shamroze: "chezen bot me easy kro"): the day in four lines,
    # and which cameras are not answering
    "today": ["today", "aaj", "aj", "summary", "khulasa", "status", "haal",
              "overview", "update", "aaj ka haal", "aj ka haal",
              "kya haal", "kia haal", "sab theek", "all good",
              "kya chal raha hai", "kya ho raha hai", "kya news", "scene",
              "room khali", "rooms khali", "kamre khali", "kitne room khali",
              "kitne rooms khali", "kitne kamre khali", "room use"],
    "thanks": ["thanks", "thank", "thankyou", "shukriya", "meherbani",
               "zabardast", "great", "awesome", "nice", "thank you"],
    "cameras": ["camera", "cameras", "cctv", "offline", "recorder", "nvr",
                "dvr", "xvr", "dead", "camera band", "cameras band",
                "camera health", "nahi chal", "not working"],
    # 9 Dec: the water tank -- typed only, no chip (five fit a phone)
    "tank": ["tank", "tanki", "tankee", "pani", "paani", "water", "bhara",
             "bhari", "khali", "level", "pani kitna", "tank kitna"],
}
MENU_WORDS = {"menu", "help", "hi", "hello", "salam", "aoa", "assalam",
              "start", "back", "wapas", "cancel", "band", "stop", "nahi",
              "chhoro", "chodo", "reset", "home"}
YES_WORDS = {"yes", "y", "haan", "han", "ha", "ji", "jee", "ok", "okay",
             "save", "theek", "thik", "sahi", "kardo", "krdo"}
NO_WORDS = {"no", "n", "nahi", "nai", "na", "mat", "galat", "change"}


# 23 Dec: of 68 questions typed the way Shamroze types them 25 went to the
# wrong answer ("abhi kitne log hain" to the bills): "kitna", "kab", "kaise"
# only ask, some words name their topic by themselves, and Roman Urdu has no
# one spelling.
ASKING = {"kitna", "kitne", "kitni", "kab", "when", "how", "kaise", "month",
          "office", "log", "cost", "chal", "today", "aaj"}
NAMES_IT = {"solar", "genset", "gensets", "generator", "diesel", "camera",
            "cameras", "cctv", "tank", "tanki", "pani", "paani", "zaya",
            "waste", "sardi", "garmi", "winter", "summer", "raat",
            "wasted", "wasting", "wastage", "monitor", "monitors",
            "monitoring", "monitored", "watched", "watching", "coverage",
            "overnight", "3d", "mdi", "fixed", "emergency", "aag", "bachat", "bacha",
            "picture", "pictures", "photo", "photos", "tasveer"}
SPELT = {"kitny": "kitne", "kitnay": "kitne", "ktne": "kitne", "ktny":
         "kitne", "ktna": "kitna", "kitnaa": "kitna", "ktni": "kitni",
         "kaun": "kon", "koun": "kon", "kia": "kya", "kiya": "kya",
         "mein": "me", "main": "me", "mai": "me", "mn": "me", "h": "hai",
         "hy": "hai", "he": "hai", "hen": "hain", "hyn": "hain",
         "rha": "raha", "rhi": "rahi", "rhe": "rahe", "rahy": "rahe",
         "rahay": "rahe", "abi": "abhi", "krna": "karna", "krni": "karni",
         "krne": "karne", "krun": "karun", "krta": "karta", "krte": "karte",
         "bnd": "band", "kesy": "kaise", "kese": "kaise", "kaisay": "kaise",
         "kaisy": "kaise", "aty": "aate", "ate": "aate", "atay": "aate",
         "jaty": "jate", "jaate": "jate", "jatay": "jate", "ziada": "zyada",
         "zada": "zyada", "ziyada": "zyada", "q": "kyun", "kyu": "kyun",
         "kyon": "kyun", "ayga": "ayega", "kharch": "kharcha", "aj": "aaj",
         "hota": "hota", "hoti": "hoti", "khaali": "khali", "chl": "chal",
         "bjli": "bijli", "bijly": "bijli", "bjly": "bijli", "mje": "mujhe",
         "sbse": "sabse", "sbsy": "sabse", "sabsay": "sabse",
         "konsy": "konse", "konsay": "konse", "konc": "konse",
         "kounse": "konse", "kaunse": "konse", "kaunsa": "konsa",
         "kamray": "kamre", "kamry": "kamre", "kamro": "kamre",
         "kamron": "kamre", "krty": "karte", "krtay": "karte",
         "ziya": "zaya", "zaaya": "zaya", "moniter": "monitor",
         "monitar": "monitor", "sahe": "sahi", "shi": "sahi", "thek": "theek", "thik": "theek"}


# 23 Dec: Shamroze speaks to his phone and it writes Hindi letters; the words
# a question here is made of, each in the Roman spelling the rules know
HINDI = {
    "कौन": "kon", "कौनसे": "konse", "कौनसा": "konsa", "से": "se", "सा": "sa",
    "सबसे": "sabse", "सब": "sab", "रूम": "room", "रूम्स": "rooms",
    "कमरा": "room", "कमरे": "kamre", "कमरों": "kamre", "कितना": "kitna",
    "कितने": "kitne", "कितनी": "kitni", "एसी": "ac", "एयर": "air",
    "मॉनिटर": "monitor", "मॉनीटर": "monitor", "मानिटर": "monitor",
    "मॉनिटरिंग": "monitoring", "वेस्ट": "waste", "वेस्टेज": "waste",
    "ज्यादा": "zyada", "जाया": "zaya", "एनर्जी": "energy", "बिजली": "bijli",
    "बिल": "bill", "मीटर": "meter", "रीडिंग": "reading", "आज": "aaj",
    "कल": "kal", "रात": "raat", "को": "ko", "में": "me", "मे": "me",
    "है": "hai", "हैं": "hain", "कर": "kar", "करते": "karte", "रहे": "rahe",
    "रहा": "raha", "रही": "rahi", "हो": "ho", "होता": "hota", "होती": "hoti",
    "होते": "hote", "हुआ": "hua", "चल": "chal", "बंद": "band", "बन्द": "band",
    "करना": "karna", "करने": "karne", "ऑन": "on", "ऑफ": "off",
    "खाली": "khali", "कब": "kab", "बजे": "baje", "लोग": "log",
    "अभी": "abhi", "अंदर": "andar", "कैमरा": "camera", "कैमरे": "cameras",
    "कैमरों": "cameras", "टीम": "team", "स्टाफ": "staff", "आते": "aate",
    "आता": "aata", "जाते": "jate", "ऑफिस": "office", "सोलर": "solar",
    "जनरेटर": "generator", "जेनरेटर": "generator", "डीजल": "diesel",
    "टंकी": "tanki", "टैंक": "tank", "पानी": "pani", "आग": "aag",
    "तस्वीर": "tasveer", "फोटो": "photo", "पिक्चर": "picture", "हां": "haan",
    "नहीं": "nahi", "मस्जिद": "mosque", "कैफे": "cafe", "फाइनेंस": "finance",
    "मार्केटिंग": "marketing", "एडमिन": "admin", "क्रिएटिव": "creative",
    "रिसेप्शन": "reception", "बोर्ड": "board", "एचआर": "hr", "जिम": "gym",
    "फ्लोर": "floor", "का": "ka", "की": "ki", "के": "ke", "क्या": "kya",
    "कैसे": "kaise", "क्यों": "kyun", "बचत": "bachat", "पैसा": "paisa",
    "पैसे": "paise", "खर्चा": "kharcha", "खर्च": "kharcha", "सही": "sahi",
    "नंबर": "number", "कुल": "kul", "टोटल": "total", "पीक": "peak",
    "मदद": "madad", "हाल": "haal", "सर्वर": "server", "रेट": "rate",
    "सीडी": "cd", "महीना": "mahina", "महीने": "month", "गर्मी": "garmi",
    "सर्दी": "sardi", "मौसम": "mausam", "शुक्रिया": "shukriya"}


def _roman(text):
    """Hindi letters to the rules' Roman words; one not known is a gap. The
    dot below and the moon-dot are written either way, so neither counts."""
    t = str(text or "")
    if not re.search("[\u0900-\u097f]", t):
        return t
    t = unicodedata.normalize("NFD", t).replace("\u093c", "").replace(
        "\u0901", "\u0902")
    return re.sub("[\u0900-\u097f]+",
                  lambda m: " %s " % HINDI.get(m.group(), " "), t)


def _words(text):
    return re.findall(r"[a-z0-9/]+", _roman(text).lower())


def campus_in(text):
    """The campus typed words name ("141", "cd" / "140"), or None."""
    w = set(_words(text))
    cd = bool(w & {"141", "141c", "141d", "cd", "c/d"})
    return None if cd == bool(w & {"140", "140h"}) else \
        "141-C/D" if cd else "140-H"


def _spelt(text):
    """The words, each in its one spelling; a lone "h" is 140-H beside
    "ka" / "campus", else "hai"."""
    w = _words(text)
    return [x if x == "h" and i + 1 < len(w) and w[i + 1] in (
        "ka", "ki", "ke", "campus", "me", "mein") else SPELT.get(x, x)
        for i, x in enumerate(w)]


_SPELT_KEYWORDS = {k: sorted({" ".join(_spelt(kw)) for kw in kws})
                   for k, kws in KEYWORDS.items()}


def intent(text):
    """Which choice typed words mean: "reading", "bills", "ac", "hours",
    "menu" or None. Plain rules -- a keyword found scores one (a word that
    only asks less, one that names its topic two), a phrase its number of
    words and a half; the highest wins, ties in CHOICES' order."""
    words = _spelt(text)
    if not words:
        return None
    joined = " " + " ".join(words) + " "
    scores = {}
    for key, kws in _SPELT_KEYWORDS.items():
        s = 0
        for kw in kws:
            if " " in kw:
                s += kw.count(" ") + 1.5 if (" " + kw + " ") in joined else 0
            elif kw in words:
                s += 0.4 if kw in ASKING else 2 if kw in NAMES_IT else 1
        scores[key] = s
    best = max(scores.values())
    if best == 0:
        return "menu" if set(words) & MENU_WORDS else None
    # typed-only choices (no chip of their own) after the chips'
    for key in [k for k, _ in CHOICES if k != "watched"] + [
            "watched", "ac_hours", "empties", "headcount",
                                          "before_peak",
                                          "closing", "last_night",
                                          "campus_bills", "heat", "ideas",
                                          "peak", "mdi",
                                          "about", "how", "3d", "pages",
                                          "privacy", "right", "prices", "tank",
                                          "cameras", "thanks"]:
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
    """A reading's moment, as the form says it: 'Mon 7 Dec, 6:05 pm' -- by
    Karachi's clock: the database gives UTC, and until 23 Dec "last reading"
    was said five hours early."""
    if getattr(at, "tzinfo", None) is not None:
        at = at.astimezone(timezone(timedelta(hours=5)))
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


def bill_months(rows):
    """The bills by month, both meters together. rows: dicts {"month"
    (YYYY-MM), "meter", "units", "rs", "end" (date), "bad" (an impossible
    bill)}. -> [{"month", "label" ('Oct 2026'), "units", "rs", "end",
    "meters", "bad"}] in date order; a month's meters counted, so a month
    a meter's bill is missing from can be said so."""
    by = {}
    for r in rows or []:
        m = by.setdefault(r["month"], {"month": r["month"], "units": 0.0,
                                       "rs": 0.0, "end": r.get("end"),
                                       "meters": set(), "bad": False})
        m["units"] += float(r.get("units") or 0)
        m["rs"] += float(r.get("rs") or 0)
        m["meters"].add(r.get("meter"))
        m["bad"] = m["bad"] or bool(r.get("bad"))
        if r.get("end") and (m["end"] is None or r["end"] > m["end"]):
            m["end"] = r["end"]
    out = []
    for k in sorted(by):
        m = by[k]
        y, mo = k.split("-")
        m["label"] = "%s %s" % (date(int(y), int(mo), 1).strftime("%b"), y)
        out.append(m)
    return out


def bill_history(months, all_meters=None, pace=None):
    """The last bill (when it closed, units, rupees, rupees a unit), what
    this bill is heading for, and a chart of the last twelve bills.
    months: bill_months(); all_meters: how many meters there are (a month
    with fewer bills is marked "part"); pace: today_view.power's pace."""
    out = []
    whole = [m for m in months if not m["bad"]
             and (not all_meters or len(m["meters"]) >= all_meters)]
    if whole:
        b = whole[-1]
        line = ("**Last bill: %s** (to %s): %s units, **Rs %s**" % (
            b["label"], b["end"].strftime("%d %b %Y").lstrip("0")
            if b.get("end") else "?", n(b["units"]), n(b["rs"])))
        if b["units"]:
            line += " — Rs %.1f a unit" % (b["rs"] / b["units"])
        out.append(line + ".")
        if len(whole) > 1:
            a = whole[-2]
            if a["rs"]:
                ch = 100.0 * (b["rs"] - a["rs"]) / a["rs"]
                out.append("That is %s%.0f%% against %s (Rs %s)." % (
                    "+" if ch >= 0 else "", ch, a["label"], n(a["rs"])))
    else:
        out.append("No whole bill has been typed in yet.")
    if pace and pace.get("units"):
        line = "**This bill** (%s) is heading for about %s units" % (
            pace.get("span") or "this cycle", n(pace["units"]))
        if pace.get("rs"):
            line += ", about **Rs %s**" % n(pace["rs"])
        out.append(line + ". It comes after the cycle closes.")
        # the same bill of other years, as on the Today card (23 Dec)
        past = [(lab, u) for lab, u in pace.get("vs") or []
                if u and not lab.startswith("Last bill")]
        if past:
            out.append("The same bill of other years: %s." % "; ".join(
                "%s %s units (%s)" % (lab, n(u), "about the same"
                                      if abs(pace["units"] / u - 1) < 0.005
                                      else "%+.0f%% now" % (
                                          100.0 * (pace["units"] / u - 1)))
                for lab, u in past))
    chart = [(m["label"][:3] + " " + m["label"][-2:], round(m["rs"]))
             for m in months[-12:] if m["rs"] and not m["bad"]]
    if len(chart) >= 2:
        out.append({"chart": chart, "title": "The bills, Rs a month",
                    "unit": "Rs"})
    return out


# A usual diesel set's fuel against its load, litres an hour per kW of its
# rating, at no / quarter / half / three-quarter / full load (the common
# published table; quarter to full from it, no load extrapolated).
ENGINE_CURVE = ((0.0, 0.0299), (0.25, 0.1086), (0.5, 0.1873),
                (0.75, 0.2676), (1.0, 0.3433))


def engine_litres(rated_kw, load_kw):
    """What a usual diesel set of `rated_kw` burns an hour carrying
    `load_kw`, from ENGINE_CURVE."""
    if not rated_kw:
        return None
    f = max(0.0, min(1.0, float(load_kw) / float(rated_kw)))
    for (f0, l0), (f1, l1) in zip(ENGINE_CURVE, ENGINE_CURVE[1:]):
        if f <= f1:
            return rated_kw * (l0 + (l1 - l0) * (f - f0) / (f1 - f0))
    return rated_kw * ENGINE_CURVE[-1][1]


def genset_rows(cfg):
    """Each genset's figures from gensets.yaml: rated kW (kVA x 0.8),
    litres and rupees an hour as the sheet logs them, its tank (what a full
    one costs, how long it lasts), and -- where its load is known -- per
    season: the kW it carries, Rs a unit at the diesel bought, and what a
    usual engine would burn at that load and Rs a unit then."""
    import asset_history as ah
    rate = float(cfg.get("fuel_rs_per_litre") or 0)
    out = []
    for g in cfg.get("gensets") or []:
        lph = float(g.get("litres_per_hour") or 0)
        kva = float(g.get("kva") or 0)
        kw = kva * 0.8
        tank = float(g.get("tank_litres") or 0)
        # 9 Dec: a set whose maker's fuel table is known (140-H's Cat
        # DE200E0) is reckoned on it, not on a usual engine's
        maker = bool(ah.set_curve(g))
        seasons = []
        for season, load in (g.get("load_kw") or {}).items():
            load = float(load or 0)
            if load <= 0:
                continue
            eng = ah.set_litres(g, load)[0] if maker else \
                engine_litres(kw, load)
            seasons.append({"season": season, "kw": load,
                            "share": load / kw if kw else 0.0,
                            "rs_unit": lph * rate / load,
                            "engine_lph": eng,
                            "engine_rs_unit": eng * rate / load
                            if eng else None})
        out.append({"site": g.get("site"), "model": g.get("model"),
                    "maker": maker, "sheet_kw": ah.load_for_litres(g, lph)
                    if maker and lph else None,
                    "kva": kva, "kw": kw, "lph": lph,
                    "rs_h": lph * rate, "tank": tank, "tank_rs": tank * rate,
                    "tank_h": tank / lph if lph else 0.0,
                    "seasons": seasons})
    return out


def price_lines(ke_rate, ke_from, cfg, solar_kwh=None, solar_span=""):
    """What a unit costs from each source (7 Dec, Shamroze: "solar vs
    genset vs KE unit price ... konse genset ka 1 unit ktne ka").
    ke_rate: Rs a unit from the last bills (ke_from says which); cfg:
    gensets.yaml; solar_kwh: what the panels made since the last bill."""
    out = []
    if ke_rate:
        out.append("**KE (grid): Rs %.1f a unit** — all charges, from "
                   "%s." % (ke_rate, ke_from or "the bills"))
    else:
        out.append("**KE (grid):** no bill typed in yet to work it out.")
    line = "**Solar: about Rs 0 a unit** to run — the panels are paid "\
        "for; each unit they make is a KE unit not bought"
    if solar_kwh:
        line += ". %s: %s kWh%s" % (solar_span or "This bill so far",
                                     n(solar_kwh), (
            " = about Rs %s saved" % n(solar_kwh * ke_rate)) if ke_rate
            else "")
    out.append(line + ".")
    cfg = cfg or {}
    rate = float(cfg.get("fuel_rs_per_litre") or 0)
    rows = genset_rows(cfg) if rate else []
    if not rows:
        out.append("**Genset:** the fuel figures are not set yet.")
        return out
    out.append("**Genset:** a unit costs what an hour of diesel costs, "
               "shared over the units the building draws in that hour — "
               "a big set carrying a small load makes dear units. Diesel Rs "
               "%.2f a litre%s." % (rate, (" (%s)" % cfg["fuel_rate_date"])
                                    if cfg.get("fuel_rate_date") else ""))
    chart = [("KE", round(ke_rate or 0))]
    for g in rows:
        head = "• **%s** (%s kVA, %s kW): %g L an hour = **Rs %s an " \
            "hour**" % (g["site"], n(g["kva"]), n(g["kw"]), g["lph"],
                        n(g["rs_h"]))
        if g["seasons"]:
            parts = ["**Rs %s a unit in %s** (it carries ~%s kW, %.0f%% of "
                     "its size)" % (n(s["rs_unit"]), s["season"], n(s["kw"]),
                                    100 * s["share"]) for s in g["seasons"]]
            head += " → " + "; ".join(parts) + "."
            s0 = g["seasons"][0]
            if s0.get("engine_lph") and g.get("maker"):
                head += (" Cat's own table for this set (%s) gives ~%.0f L an "
                         "hour at that load (Rs %s a unit); the sheet's %g L "
                         "is what it burns at about %s kW. A fuel-dip test at "
                         "the next outage settles it." % (
                             g.get("model") or "its model", s0["engine_lph"],
                             n(s0["engine_rs_unit"]), g["lph"],
                             n(g["sheet_kw"]) if g.get("sheet_kw") else "?"))
            elif s0.get("engine_lph"):
                head += (" At that load a usual %s kVA engine burns only ~%.0f "
                         "L an hour (Rs %s a unit): the sheet's %g L may be "
                         "high — a fuel-dip test at the next outage "
                         "settles it." % (n(g["kva"]), s0["engine_lph"],
                                          n(s0["engine_rs_unit"]), g["lph"]))
            for s in g["seasons"]:
                chart.append(("%s %s" % (g["site"], s["season"]),
                              round(s["rs_unit"])))
        else:
            head += ". Rs a unit needs its load: %s has no electricity meter " \
                "in the app yet." % g["site"]
        if g["tank"]:
            head += " Full tank %s L = Rs %s, lasts ~%.0f hours." % (
                n(g["tank"]), n(g["tank_rs"]), g["tank_h"])
        out.append(head)
    first = next((g for g in rows if g["seasons"]), None)
    if first and ke_rate:
        s = first["seasons"]
        out.append("So at %s a genset unit costs %s a KE unit (Rs %.1f)." % (
            first["site"], " to ".join("%.0f×" % (x["rs_unit"] / ke_rate)
                                      for x in sorted(s, key=lambda x:
                                                      x["rs_unit"])),
            ke_rate))
    out.append("Litres an hour: the Hard FM sheet's genset log (0.144 L per "
               "kVA). Loads: 140-H's meters and solar. For 141-C and 141-D, "
               "their KE units would give theirs the same way.")
    chart.append(("Solar", 0))
    out.append({"chart": chart, "title": "Rs a unit", "unit": "Rs"})
    return out

def tens(v):
    """Rupees as the CEO view rounds them: 917 -> '920', under 100 as is."""
    return n(round(float(v) / 10.0) * 10 if v >= 100 else v)


def waste_rows(rooms, where, pics=None, only=None):
    """[(room, rupees, hours)] as rows for rooms_html."""
    return [{"name": r[4:] if r.startswith("141 ") else r,
             "sub": "%s%s with nobody in" % (
                 "" if only else "%s · " % where.get(r),
                 "%d h" % round(h) if h >= 1 else "under an hour"),
             "rs": "Rs %s" % tens(rs), "pic": (pics or {}).get(r)}
            for r, rs, h in rooms]


def waste_lines(got, where, pics=None, only=None, today=None, now_on=None,
                units=None, most=5):
    """The rooms where the most AC ran with nobody in, dearest first.

    got: energy_rooms.seen_week over the last seven whole days of both
    campuses, with "from" / "to" (dates); where: {room: campus}; only: one
    campus; pics: {room: {"at", "on", "jpg"}} (waste_view.py), None where no
    picture is shown; today: {campus: rupees so far}; now_on: rooms empty with
    a unit seen running now; units: (read, all)."""
    rooms = sorted(((r, rs, h) for r, (rs, h) in (got or {}).get(
        "rooms", {}).items() if only in (None, where.get(r))),
        key=lambda x: -x[1])
    span = ""
    if got and got.get("from") and got.get("to"):
        a, b = got["from"], got["to"]
        span = " (%s – %s)" % (
            str(a.day) if a.month == b.month else a.strftime("%d %b").lstrip(
                "0"), b.strftime("%d %b").lstrip("0"))
    out = ["**Most AC wasted%s**, last 7 days%s: running with nobody in."
           % (" at " + only if only else "", span)]
    if not rooms:
        out.append("None seen by a camera. ✓")
    else:
        by = {}
        for r, rs, _ in rooms:
            by[where.get(r)] = by.get(where.get(r), 0.0) + rs
        out.append("In all about **Rs %s**%s." % (
            tens(sum(by.values())), "" if len(by) < 2 else " (%s)" % ", ".join(
                "%s Rs %s" % (c, tens(v)) for c, v in sorted(by.items()))))
    # the list last: the chat opens at an answer's end
    rest, tail = rooms[most:], []
    if rest:
        tail.append("%d more room%s: Rs %s" % (
            len(rest), "" if len(rest) == 1 else "s",
            tens(sum(x[1] for x in rest))))
    if today:
        tail.append("Today so far: Rs %s" % tens(
            sum(v for c, v in today.items() if only in (None, c))))
    if tail:
        out.append(" · ".join(tail))
    if now_on is not None:
        mine = [r for r in now_on if only in (None, where.get(r))]
        out.append("Right now: %s." % (
            "**%s** — AC on, nobody in" % ", ".join(mine[:4])
            + (" and %d more" % (len(mine) - 4) if len(mine) > 4 else "")
            if mine else "none"))
    out.append("An estimate, of the ACs a camera reads%s.%s" % (
        " (%d of %d)" % tuple(units) if units and only is None else "",
        " Tap a room for its picture." if any(
            (pics or {}).get(x[0]) for x in rooms[:most]) else ""))
    if rooms:
        out.append({"rooms": waste_rows(rooms[:most], where, pics, only)})
    return out


def watched_lines(camps, only=None):
    """What the cameras watch. camps: [{"campus", "rooms" (indoors),
    "outside", "cameras", "answering" (of all places), "units", "read",
    "read_rooms": {room: (read, units)}}]."""
    out, mine = [], [c for c in camps if only in (None, c["campus"])]
    for c in mine:
        places = c["rooms"] + c["outside"]
        out += ["**%s**" % c["campus"],
                "• Watched: **%d** (%d rooms%s), by %d cameras" % (
                    places, c["rooms"], " and %d places outside"
                    % c["outside"] if c["outside"] else "", c["cameras"]),
                "• Answering now: %s" % (
                    "all %d" % places if c["answering"] >= places else
                    "%d of %d" % (c["answering"], places)),
                "• ACs: **%d**. A camera reads on / off on **%d** of them, in "
                "%d rooms" % (c["units"], c["read"], len(c["read_rooms"]))]
    if len(mine) > 1:
        read, units = sum(c["read"] for c in mine), sum(
            c["units"] for c in mine)
        out.append("**Both:** %d watched, %d ACs, %d of them read." % (
            sum(c["rooms"] + c["outside"] for c in mine), units, read))
    out.append("People are counted in every room. An AC is read only where a "
               "camera sees its light or flap; the others say \"not known\".")
    return out


def watched_ac_lines(camps, only=None):
    """Which rooms' ACs a camera reads, and how many of the room's."""
    out = []
    for c in camps:
        if only not in (None, c["campus"]):
            continue
        out.append("**%s**, %d of %d ACs read:" % (c["campus"], c["read"],
                                                   c["units"]))
        out += ["• %s: %s" % (r[4:] if r.startswith("141 ") else r,
                              "%d of %d" % (a, b) if b > 1 else "1")
                for r, (a, b) in sorted(c["read_rooms"].items(),
                                        key=lambda kv: (-kv[1][0], kv[0]))]
    return out or ["No AC is read by a camera yet."]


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


# 20 Dec (Shamroze: "chezen bot me easy kro"): a room's name typed alone --
# "creative room", "finance", "141 cafe" -- answers that room. Words that
# name no room by themselves are not enough to pick one.
_ROOM_STOP = {"room", "rooms", "the", "floor", "area", "1st", "2nd", "3rd",
              "first", "second", "ground", "and", "of", "141", "140", "h",
              "c", "d", "cd", "c/d", "140h", "ka", "ki", "ke", "me", "mein",
              "main", "hall", "office", "new", "old", "side", "ac", "koi",
              "hai", "kya", "kia", "kitne", "log", "status"}


_PRICE_ASKED = {"diesel", "fuel", "kitna", "kitne", "kitni", "rate", "price",
                "unit", "vs", "kharcha", "cost", "sasta", "mehnga", "litre",
                "litres"}
_ROOM_ALIAS = {"masjid": "mosque", "masjit": "mosque", "namaz": "mosque"}


def room_match(text, rooms):
    """The room typed words name, or None. A room is named when every one
    of its telling words (not "room", "floor", "141" ...) is typed; of
    several, the one with the most such words wins, a tie is no answer."""
    said = {_ROOM_ALIAS.get(w, w) for w in _words(text)}
    if not said:
        return None
    typed = str(text).strip().lower()
    for name in rooms or []:            # its whole name, as a button sends it
        if name.lower() == typed:
            return name
    tells = {name: {w for w in _words(name)
                    if w not in _ROOM_STOP and len(w) > 1}
             for name in rooms or []}
    best, best_n, tie = None, 0, False
    for name, tell in tells.items():
        if not tell or not tell <= said:
            continue
        if len(tell) > best_n:
            best, best_n, tie = name, len(tell), False
        elif len(tell) == best_n:
            tie = True
    if best is None or tie:
        return None
    # "cafe" names 141-C Cafe and Prompt Cafe alike: a room whose words take
    # in all of the best one's, not itself typed in full, makes it unsure
    if any(n != best and tells[best] < t for n, t in tells.items()):
        return None
    return best


def room_choices(text, rooms, most=8):
    """The rooms typed words may mean where they name no single one
    ("finance room" is three): those sharing the most telling words, 2 to
    `most` of them, else []."""
    said = {_ROOM_ALIAS.get(w, w) for w in _words(text)} - _ROOM_STOP
    got = {}
    for name in rooms or []:
        k = len(said & {w for w in _words(name)
                        if len(w) > 2 or w.isdigit()})
        if k:
            got.setdefault(k, []).append(name)
    best = sorted(got[max(got)]) if got else []
    return best if 2 <= len(best) <= most else []


def room_lines(r, now_text=""):
    """One room as the last pass left it. r: status, people, ac_state,
    has_unit, ac_units_on, units, campus, zone, private."""
    name = r.get("room", "This room")
    status = r.get("status") or "unknown"
    out = ["**%s**%s" % (name, (" (%s)" % r["campus"]) if r.get("campus")
                         else "")]
    if r.get("private"):
        out.append("In its private hours: its camera is not opened now.")
        return out
    if status == "occupied":
        p = r.get("people")
        out.append("In use: about **%s** %s." % (
            n(p) if p is not None else "some",
            "person" if p == 1 else "people"))
    elif status == "empty":
        out.append("Empty right now.")
    else:
        out.append("Its camera did not answer on the last pass: not known.")
    if r.get("has_unit"):
        st_ = r.get("ac_state")
        units = r.get("units") or 0
        on = r.get("ac_units_on")
        if st_ == "on":
            many = (" (%s of %s units)" % (n(on), n(units))
                    if on and units and units > 1 else "")
            out.append("AC: **running**%s%s." % (
                many, " — in an empty room" if status == "empty" else ""))
        elif st_ == "off":
            out.append("AC: off.")
        elif r.get("read"):
            out.append("AC: not known now (a camera reads %s of its %s)." % (
                n(r["read"]), n(units or r["read"])))
        else:
            out.append("AC: no camera reads it, so not known.")
    else:
        out.append("No AC recorded here.")
    if now_text:
        out.append(now_text)
    return out


def today_lines(snap, meters_due=None, unread=None):
    """The day in a few lines (the chat's "Today"): people and rooms as the
    page says them, empty rooms with a read AC running, cameras not
    answering, and whether the meters are read."""
    if not snap:
        return ["The rooms are not loaded on this page yet."]
    out = ["**%s people** in %s of %s rooms." % (
        n(snap.get("people", 0)), n(snap.get("occupied", 0)),
        n(snap.get("rooms", 0)))]
    waste = snap.get("waste") or []
    if waste:
        out.append("AC running in an empty room: %s." % ", ".join(waste[:6])
                   + (" and %d more" % (len(waste) - 6) if len(waste) > 6
                      else ""))
    else:
        out.append("No AC a camera reads is cooling an empty room. ✓")
    if unread:
        out.append("%d room%s not answering on the last pass." % (
            unread, "" if unread == 1 else "s"))
    if meters_due:
        out.append(meters_due)
    if snap.get("at"):
        out.append("Last pass %s%s." % (snap["at"], " — the loop looks "
                                        "silent" if snap.get("old") else ""))
    return out


def camera_lines(rows):
    """rows: [(room, recorder)] of rooms whose camera did not answer on the
    last pass. Grouped by recorder: a whole recorder out is one fault."""
    if not rows:
        return ["Every camera answered on the last pass. ✓"]
    by = {}
    for room, rec in rows:
        by.setdefault(rec or "?", []).append(room)
    out = ["**%d room%s** not answering:" % (len(rows),
                                             "" if len(rows) == 1 else "s")]
    for rec, rooms in sorted(by.items(), key=lambda kv: -len(kv[1])):
        out.append("• %s: %s%s" % (rec, ", ".join(sorted(rooms)[:5]),
                                   " +%d" % (len(rooms) - 5)
                                   if len(rooms) > 5 else ""))
    out.append("A whole recorder out is usually its network or power.")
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
            "day": None, "at": None, "more": []}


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
        # a room's name answers that room (20 Dec), before a looser topic
        named = room_match(said, ctx.get("room_names")) \
            if ctx.get("room") and not said.startswith("m:") else None
        # "genset kitna diesel khata hai" asks the price, not who is there
        if named and choice not in ("reading", "menu") and not (
                choice == "prices" and set(_spelt(said)) & _PRICE_ASKED):
            return new_state(), ctx["room"](named), [
                ("go:ac", "AC now"), ("go:today", "Today"),
                ("go:menu", "Main menu")]
        if not named and ctx.get("room") and choice in (
                None, "headcount", "ac", "empties", "ac_hours"):
            which = room_choices(said, ctx.get("room_names"))
            if which:
                return new_state(), ["Which one?"], [
                    (r, r) for r in which] + [("go:menu", "Main menu")]
    # a meter's number typed as it is, or both at once ("38258 and 56638")
    if choice in (None, "reading", "today") and not said.startswith(("go:", "m:",
                                                            "d:", "t:",
                                                            "c:")):
        got = _numbers_turn(state, said, ctx)
        if got:
            return got
    if choice == "thanks":
        return new_state(), ["Anytime 🙂"], menu
    if choice == "menu" or (choice is None and not state.get("flow")):
        state = new_state()
        lead = [] if choice == "menu" or not said else [
            "Sorry, I did not get that. Try a room's name (\"creative "
            "room\"), \"aaj ka haal\", \"bill\" or \"ac\" — or tap one:"]
        return state, lead or [GREETING], menu
    if choice:
        state = new_state()
        if choice == "bills":
            # short: the bills and their chart; the meters on one more tap
            return state, ctx["bills"](), [
                ("go:bill_meters", "Meter by meter"),
                ("go:campus_bills", "All campuses"),
                ("go:prices", "Solar vs genset")] + menu
        if choice == "help" or choice in HELP_KEYS:
            import chat_help
            key = None if choice == "help" else choice
            return state, chat_help.answer(key, ctx.get("help_info")), \
                chat_help.buttons(key)
        if choice == "bill_meters" and ctx.get("bill_meters"):
            return state, ctx["bill_meters"](), menu
        if choice == "campus_bills":
            if ctx.get("campus_bills"):
                return state, ctx["campus_bills"](), menu
            import campus_bills as cbl
            return state, cbl.chat_lines(cbl.summary(cbl.load())), menu
        if choice == "heat":
            # 17 Dec: the latest bill against a year before, the weather
            # taken out (karachi_heat.py; its file is in the repository)
            import campus_bills as cbl
            import karachi_heat
            got = karachi_heat.lines(cbl.load())
            return state, got or ["Karachi's temperatures are not on this "
                                  "page yet."], menu
        if choice == "ideas":
            # 17 Dec evening: ways to save (save_ideas.py)
            if ctx.get("ideas"):
                return state, ctx["ideas"](), menu
            import campus_bills as cbl
            import karachi_heat
            import save_ideas
            return state, save_ideas.lines(cbl.load(), karachi_heat.load()), \
                menu
        if choice == "saving":
            # compact: the next questions, then one way back
            more = ([("go:mdi", "Peak (MDI)")] if ctx.get("mdi") else []) + [
                ("go:heat", "Bill vs weather"), ("go:ideas", "Ways to save"),
                ("go:menu", "Main menu")]
            if ctx.get("saving"):
                return state, ctx["saving"](), more
            import campus_bills as cbl
            return state, cbl.before_after_chat(cbl.before_after(
                cbl.load())), more
        if choice == "mdi":
            if not ctx.get("mdi"):
                return state, ["The peak needs the cameras' history; it is "
                               "not on this page."], menu
            return state, ctx["mdi"](), menu
        if choice == "safety":
            return state, ["Night & safety. What do you need?"], SAFETY + [
                ("go:menu", "Main menu")]
        if choice in ("headcount", "closing", "before_peak", "last_night"):
            back = [b for b in SAFETY if b[0] != "go:" + choice] + [
                ("go:menu", "Main menu")]
            if not ctx.get(choice):
                return state, ["That is not on this page."], back
            return state, ctx[choice](), back
        if choice == "today":
            if not ctx.get("today"):
                return state, ["That is not on this page."], menu
            return state, ctx["today"](), [
                ("go:ac", "AC now"), ("go:cameras", "Cameras"),
                ("go:bills", "Bills"), ("go:menu", "Main menu")]
        if choice == "cameras":
            if not ctx.get("cameras"):
                return state, ["That is not on this page."], menu
            return state, ctx["cameras"](), [("go:today", "Today"),
                                             ("go:menu", "Main menu")]
        if choice in ("empties", "ac_hours"):
            if not ctx.get(choice):
                return state, ["That is not on this page."], menu
            return state, ctx[choice](), menu
        if choice == "ac":
            return state, ctx["ac"](), menu
        if choice in ("waste", "watched", "watched_ac"):
            if not ctx.get(choice):
                return state, ["That is not on this page."], menu
            more = [("go:waste", "Most waste"), ("go:watched", "What I watch"),
                    ("go:watched_ac", "Which ACs?"), ("go:ac", "AC now"),
                    ("go:menu", "Main menu")]
            return state, ctx[choice](None if said.startswith("go:")
                                      else campus_in(said)), [
                b for b in more if b[0] != "go:" + choice and not (
                    choice == "waste" and b[0] == "go:watched_ac")]
        if choice == "prices":
            return state, ctx["prices"](), menu
        if choice == "tank":
            if not ctx.get("tank"):
                return state, ["No water tank is connected to this page "
                               "yet."], menu
            return state, ctx["tank"](), menu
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
            return state, ["Which meter? Or type the numbers as they are, "
                           "both together: 38258 and 56638."], [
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


def by_value(v, ctx):
    """The meter a bare number belongs to: the one whose last reading it
    passes by least -- a meter only goes up. None when it is under every
    meter, a month's use past the nearest, or two are about as near."""
    near = []
    for code, _ in ctx.get("meters") or []:
        last = ctx["last"](code)
        if last and 0 <= v - float(last[0]) <= 15000:
            near.append((v - float(last[0]), code))
    near.sort()
    if not near or (len(near) > 1 and near[1][0] < 5 * near[0][0] + 1000):
        return None
    return near[0][1]


def _numbers_turn(state, said, ctx):
    """The turn when the words are meter numbers whose meters are plain from
    their last readings, else None. The question before saving names each
    meter and its units, as always."""
    stage = state.get("stage")
    if stage not in (None, "meter", "value"):
        return None
    found = [float(x) for x in re.findall(
        r"(?<![\d/.:-])\d{4,}(?:\.\d+)?(?![\d/:-])",
        said.replace(",", ""))]
    if not found or len(found) > 2 or (stage == "value" and len(found) == 1):
        return None
    codes = [by_value(v, ctx) for v in found]
    if None in codes or len(set(codes)) < len(codes):
        # a little under a meter's last reading is a slip of a digit or an old
        # number, and is said, not passed over
        low = [(v, code, last) for v, c in zip(found, codes) if c is None
               for code, _ in ctx.get("meters") or []
               for last in [ctx["last"](code)]
               if last and 0 < float(last[0]) - v <= 3000]
        if low:
            return new_state(), ["%s is under the last reading of %s: **%s** "
                                 "(%s). A meter only goes up -- check the "
                                 "number and type it again." % (
                                     n(v), _label(ctx, code), n(last[0]),
                                     when_text(last[1]))
                                 for v, code, last in low], [
                ("go:reading", "Meter reading"), ("go:menu", "Main menu")]
        return None
    pairs = sorted(zip(codes, found), key=lambda p: [
        c for c, _ in ctx["meters"]].index(p[0]))
    state = dict(new_state(), flow="reading", meter=pairs[0][0],
                 value=pairs[0][1], more=[list(p) for p in pairs[1:]])
    head = " and ".join("**%s: %s**" % (_label(ctx, c), n(v))
                        for c, v in pairs)
    words = set(_words(said))
    if words & {"today", "aaj", "aj", "abhi", "now"}:
        state, lines, buttons = _reading_turn(dict(state, stage="day"),
                                              "d:today", ctx)
        return state, lines, buttons
    if words & {"yesterday", "kal", "kl"}:
        state, lines, buttons = _reading_turn(dict(state, stage="day"),
                                              "d:yesterday", ctx)
        return state, [head + ", yesterday."] + lines, buttons
    state, lines, buttons = _ask_day(state)
    return state, [head + "."] + lines, buttons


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
        let_pass.note()
        return new_state(), ["Not saved (%s). Please try again, or use the "
                             "form on the Energy page." % type(e).__name__], \
            menu
    done = "✅ Saved: %s meter %s, read %s." % (_label(ctx, code), n(v),
                                                when_text(at))
    if state.get("more"):               # the other number typed with it
        code, v = state["more"][0]
        state, lines, buttons = _confirm(
            dict(new_state(), flow="reading", meter=code, value=v,
                 day=state.get("day"), more=state["more"][1:]), at, ctx)
        return state, [done] + lines, buttons
    return new_state(), [done], \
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


# 10 Dec (Shamroze: "UI/UX hamari priority"): the robot comes alive -- it
# blinks and its antenna glows, all inside the SVG's own <style> (no
# library, nothing fetched; an SVG drawn as a CSS background runs its own
# animations). TALK_SVG is the same face with its mouth moving, shown
# while an answer is being worked out. Both stand still for a reader who
# asked for less motion.
_ALIVE = (
    "<style>.e{transform-origin:32px 30.5px;animation:b 4.6s infinite}"
    "@keyframes b{0%,90%,96%,100%{transform:scaleY(1)}93%{transform:"
    "scaleY(.12)}}.a{animation:g 2.2s ease-in-out infinite}"
    "@keyframes g{0%,100%{opacity:1}50%{opacity:.45}}"
    ".m{transform-origin:32px 37px;animation:t .32s ease-in-out infinite"
    " alternate}@keyframes t{from{transform:scaleY(.3)}to{transform:"
    "scaleY(1.25)}}@media (prefers-reduced-motion:reduce){*{animation:"
    "none!important}}</style>")


def _alive(svg, talking=False):
    """BOT_SVG with the blink, the glow and (talking) a moving mouth."""
    s = svg.replace("viewBox='0 0 64 64'>", "viewBox='0 0 64 64'>" + _ALIVE, 1)
    s = s.replace("<circle cx='32' cy='7' r='4.5' fill='#ffb703'/>",
                  "<circle class='a' cx='32' cy='7' r='4.5' fill='#ffb703'/>")
    eyes = s[s.index("<ellipse cx='25.5'"):s.index("<path d='M28.5")]
    s = s.replace(eyes, "<g class='e'>%s</g>" % eyes)
    if talking:
        s = s.replace("<path d='M28.5 35.5 q3.5 3 7 0' stroke='#7ee0ff' "
                      "stroke-width='2' fill='none' stroke-linecap='round'/>",
                      "<ellipse class='m' cx='32' cy='37' rx='3.6' ry='2.2'"
                      " fill='#7ee0ff'/>")
    return s


def bot_uri(talking=False):
    """The robot as a data: URI, for CSS and <img> (alive: it blinks)."""
    from urllib.parse import quote
    return "data:image/svg+xml," + quote(_alive(BOT_SVG, talking),
                                         safe=":/=' ")


_PANEL = 'div[data-testid="stPopoverBody"]:has(.chat-head)'
CHAT_CSS = """<style>
.st-key-chat_corner{position:fixed;right:14px;bottom:14px;z-index:9990;
width:auto !important;}
@media (max-width:900px){.st-key-chat_corner{bottom:84px;right:10px;}}
div.st-key-chat_corner div[data-testid="stPopover"] button{width:66px;
height:66px;min-height:66px;padding:0 !important;border-radius:50%% !important;
border:3px solid #fff !important;background:url("%(bot)s") center/50px
no-repeat,linear-gradient(160deg,#eaf4ff,#bfdcff) !important;
box-shadow:0 8px 22px rgba(43,76,126,.35);animation:chatbob 2.6s
ease-in-out infinite;}
div.st-key-chat_corner div[data-testid="stPopover"] button *{display:none;}
@keyframes chatbob{0%%,100%%{transform:translateY(0)}50%%{transform:
translateY(-4px)}}
%(p)s{background:radial-gradient(120%% 70%% at 85%% 0%%,#1b3a6b 0%%,#0e1830 55%%,
#0a1122 100%%) !important;color:#e8eefc !important;font-family:%(font)s;
-webkit-font-smoothing:antialiased;
border-radius:20px !important;border:1px solid rgba(120,170,255,.28) !important;
box-shadow:0 16px 44px rgba(5,12,30,.55),0 0 0 1px rgba(80,140,255,.08) inset
!important;}
%(p)s p,%(p)s b,%(p)s div{color:#e8eefc;}
%(p)s button{min-height:36px !important;padding:4px 14px !important;
background:rgba(255,255,255,.06) !important;color:#cfe3ff !important;
border:1px solid rgba(110,170,255,.45) !important;border-radius:12px !important;
font-weight:600;backdrop-filter:blur(6px);}
%(p)s button:hover{background:rgba(59,140,255,.28) !important;
border-color:#5fb0ff !important;}
%(p)s button *{color:#cfe3ff !important;}
%(p)s button:hover *{color:#fff !important;}
%(p)s [data-testid="stChatInput"],%(p)s [data-testid="stChatInput"] > div{
background:rgba(255,255,255,.06) !important;border-color:rgba(110,170,255,.45)
!important;border-radius:14px !important;}
%(p)s [data-testid="stChatInput"] textarea{color:#e8eefc !important;
background:transparent !important;}
%(p)s [data-testid="stChatInput"] textarea::placeholder{color:#8ea3c7
!important;}
%(p)s [data-testid="stChatInputSubmitButton"]{background:linear-gradient(135deg,
#2f80ff,#22c3ee) !important;border-radius:10px !important;border:0 !important;}
%(p)s [data-testid="stChatInputSubmitButton"] *{color:#fff !important;}
%(p)s [data-testid="stVerticalBlock"]{gap:.45rem;}
.chat-top{display:flex;align-items:center;gap:12px;margin:-16px -16px 2px;
padding:14px 16px;border-radius:20px 20px 0 0;background:linear-gradient(120deg,
rgba(47,128,255,.35),rgba(34,195,238,.18));border-bottom:1px solid
rgba(120,170,255,.25);}
.chat-face{display:block;width:26px;height:26px;flex:0 0 26px;
border-radius:50%%;background:url("%(bot)s") center/20px no-repeat,#e8f1ff;
border:1.5px solid rgba(120,200,255,.8);box-shadow:0 0 8px rgba(60,170,255,.45);}
.chat-face.big{width:50px;height:50px;flex:0 0 50px;
background:url("%(bot)s") center/38px no-repeat,#eef5ff;border:2px solid
#5fb0ff;box-shadow:0 0 14px rgba(60,170,255,.6);}
.chat-top .chat-head{font-weight:700;font-size:18px;color:#fff !important;
letter-spacing:2px;display:flex;align-items:center;gap:8px;}
.chat-live{width:9px;height:9px;border-radius:50%%;background:#3ddc84;
box-shadow:0 0 8px #3ddc84;}
.chat-top .chat-note{font-size:12.5px;color:#a9c4ec !important;}
.chat-who{font-size:11.5px;color:#8ea3c7 !important;margin:8px 0 1px 34px;}
.chat-who.u{text-align:right;margin:8px 4px 1px 0;}
.chat-at{font-size:10.5px;color:#6f84a8 !important;margin:2px 0 4px 34px;}
.chat-at.u{text-align:right;margin:2px 4px 4px 0;}
.chat-foot{font-size:10.5px;color:#6f84a8 !important;text-align:right;
margin:-2px 2px 0;}
.chat-row{display:flex;align-items:flex-end;gap:6px;margin:5px 26px 5px 0;}
.chat-b{background:rgba(255,255,255,.07);border:1px solid rgba(120,170,255,.3);
color:#e8eefc;border-radius:16px 16px 16px 4px;padding:9px 12px;font-size:14px;
line-height:1.45;box-shadow:0 4px 14px rgba(0,0,0,.25);}
.chat-u{background:linear-gradient(135deg,#2563eb,#38bdf8);color:#fff
!important;border-radius:16px 16px 4px 16px;padding:8px 13px;
margin:2px 0 0 auto;font-size:14px;box-shadow:0 4px 12px rgba(47,128,255,.35);
width:fit-content;max-width:80%%;text-align:left;}
.nx-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:2px 0;}
.nx-t{display:flex;align-items:center;gap:8px;padding:8px 9px;border-radius:12px;
background:rgba(255,255,255,.06);border:1px solid rgba(120,170,255,.25);}
.nx-i{width:30px;height:30px;flex:0 0 30px;border-radius:9px;display:flex;
align-items:center;justify-content:center;font-size:16px;
background:rgba(47,128,255,.22);}
.nx-t.warn .nx-i{background:rgba(255,176,32,.2);}
.nx-t.bad .nx-i{background:rgba(255,90,90,.2);}
.nx-n{font-size:20px;font-weight:600;letter-spacing:-.02em;line-height:1.05;
color:#fff !important;font-variant-numeric:tabular-nums;}
.nx-l{font-size:10.5px;color:#a9c4ec !important;line-height:1.2;}
.nx-at{font-size:10px;color:#6f84a8 !important;margin:2px 2px 5px;}
.nx-snap{padding-bottom:10px;}
.nx-warn{margin:4px 0 2px;padding:9px 11px;border-radius:12px;
border:1.5px solid #ffb020;background:linear-gradient(120deg,
rgba(255,176,32,.16),rgba(255,120,32,.06));box-shadow:0 0 14px
rgba(255,176,32,.25);}
.nx-warn .h{font-weight:800;color:#ffc24d !important;font-size:13.5px;}
.nx-warn .s{font-size:12.5px;color:#f2e6cf !important;}
.cw-all{margin:2px 0 4px;display:grid;gap:6px;}
.cw{border:1px solid rgba(120,170,255,.28);border-radius:12px;
background:rgba(255,255,255,.05);overflow:hidden;}
.cw-s{display:flex;align-items:center;gap:10px;padding:6px 10px 6px 6px;
list-style:none;}
summary.cw-s{cursor:pointer;}
.cw-s::-webkit-details-marker{display:none;}
.cw-s img{width:84px;aspect-ratio:16/9;object-fit:cover;border-radius:8px;
flex:0 0 auto;margin:0;}
.cw-t{flex:1 1 auto;min-width:0;}
.cw-t b{display:block;font-size:13px;line-height:1.25;overflow-wrap:anywhere;}
.cw-t i{display:block;font-style:normal;font-size:11px;line-height:1.3;
color:#a9c4ec;}
.cw-r{flex:0 0 auto;font-size:13.5px;font-variant-numeric:tabular-nums;}
.cw[open] .cw-s{flex-wrap:wrap;padding:6px;}
.cw[open] .cw-s img{width:100%%;max-width:100%%;}
.cw-n{font-size:11px;color:#a9c4ec;padding:0 8px 8px;}
.chat-chart{font-size:12px;color:#a9c4ec;margin:2px 0 -4px 30px;}
%(p)s .st-key-chat_chips button{width:auto !important;
padding:3px 11px !important;min-height:34px !important;}
%(p)s .st-key-chat_chips{gap:7px !important;}
.chat-u b{color:#fff !important;}
.chat-new{position:relative;}
.chat-new .chat-txt{animation:chatin .22s ease-out .55s both;}
.chat-new .chat-dots{position:absolute;left:11px;top:9px;
animation:chatout .12s linear .5s both;}
.chat-dots{display:inline-flex;gap:4px;padding:3px 0;}
.chat-dots i{width:7px;height:7px;border-radius:50%%;background:#5fb0ff;
animation:chatdot .9s ease-in-out infinite;}
.chat-dots i:nth-child(2){animation-delay:.15s}
.chat-dots i:nth-child(3){animation-delay:.3s}
@keyframes chatdot{0%%,80%%,100%%{opacity:.3;transform:translateY(0)}
40%%{opacity:1;transform:translateY(-3px)}}
@keyframes chatin{from{opacity:0;transform:translateY(3px)}to{opacity:1;
transform:none}}
@keyframes chatout{to{opacity:0;visibility:hidden}}
.chat-typing{display:none;}
%(p)s:has([data-stale="true"]) .chat-typing{display:flex;}
%(p)s:has([data-stale="true"]) .chat-face.big{background-image:
url("%(talk)s");}
%(p)s [data-stale="true"]{opacity:1 !important;}
@media (prefers-reduced-motion:reduce){
div.st-key-chat_corner div[data-testid="stPopover"] button{animation:none;}
.chat-dots i,.chat-new .chat-txt,.chat-new .chat-dots{animation:none;}
.chat-new .chat-dots{display:none;}}
</style>""" % {"bot": "%(bot)s", "talk": "%(talk)s", "p": _PANEL,
                  # 17 Dec night: disrupt.com's type, as the page's
                  "font": brand.FONT}


def chat_css():
    return (CHAT_CSS.replace("%(bot)s", bot_uri())
            .replace("%(talk)s", bot_uri(talking=True)))


TYPING = ('<div class="chat-row chat-typing"><i class="chat-face"></i>'
          '<div class="chat-b"><span class="chat-dots"><i></i><i></i><i></i>'
          '</span></div></div>')


def _md(text):
    """Escape for HTML, then **bold** -> <b>, and [text](?query) -> a link
    to the page itself (17 Dec: the help's links; only "?..." links, so
    nothing in a message can point anywhere else)."""
    t = html.escape(str(text))
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"\[([^\]]+)\]\((\?[^)\s\"'<>]*)\)",
                  r'<a href="\2" target="_self" style="color:#7fb6ff;'
                  r'text-decoration:underline">\1</a>', t)


BOT_NAME = "NEXA"


def bubble(who, lines, face=True, new=False, at=None):
    """A message as HTML; a chart item ({"chart": ...}) is drawn apart.
    new: the newest answer -- it shows the typing dots a moment first.
    at: "11:03 am" -- the sender's name above and the time under it, as
    K-Electric's Kineto chat does (Shamroze, 16 Dec: "bot b mjhe esa")."""
    text = "<br>".join(_md(x) for x in lines if not isinstance(x, dict))
    when = '<div class="chat-at">%s</div>' % html.escape(at) if at else ""
    if who == "you":
        if not at:
            return '<div class="chat-u">%s</div>' % text
        return ('<div class="chat-who u">You</div><div class="chat-u">%s</div>'
                '<div class="chat-at u">%s</div>' % (text, html.escape(at)))
    if new:
        text = ('<span class="chat-dots"><i></i><i></i><i></i></span>'
                '<span class="chat-txt">%s</span>' % text)
    cls = "chat-b chat-new" if new else "chat-b"
    if not face:
        return '<div class="%s">%s</div>%s' % (cls, text, when)
    who_line = '<div class="chat-who">%s</div>' % BOT_NAME if at else ""
    return ('%s<div class="chat-row"><i class="chat-face"></i><div class="%s">'
            '%s</div></div>%s' % (who_line, cls, text,
                                  when.replace('chat-at"', 'chat-at b"')))


def snapshot_html(snap):
    """The workplace right now, as four tiles and an attention card (the
    NEXA picture Shamroze sent, 16 Dec) -- only figures the cameras gave:
    people counted, rooms with people, empty rooms whose AC a camera sees
    running, and the share of rooms the last pass could read."""
    if not snap:
        return ""
    rooms = max(1, int(snap.get("rooms") or 0))
    read = int(round(100.0 * int(snap.get("read") or 0) / rooms))
    waste = list(snap.get("waste") or [])
    old = bool(snap.get("old"))

    # 17 Dec, Shamroze: "kinetto shuru me bht choti choti cheez dikhata h
    # ... keep it compact and keep it clean" -- one line of small chips,
    # and one short line only when an empty room's AC runs
    pill = ('<span style="display:inline-flex;align-items:center;gap:4px;'
            'padding:3px 9px;border-radius:999px;font-size:12px;'
            'background:rgba(255,255,255,.08);border:1px solid '
            'rgba(255,255,255,.14);color:%s" title="%s">%s</span>')
    pills = [
        pill % ("#e8eef8", "people the cameras count now",
                "\U0001F465 %d" % int(snap.get("people") or 0)),
        pill % ("#e8eef8", "rooms with people",
                "\U0001F6AA %d/%d" % (int(snap.get("occupied") or 0), rooms)),
        pill % ("#ffb547" if waste else "#e8eef8",
                "empty rooms with the AC seen running",
                "❄️ %d" % len(waste)),
        pill % ("#ff7a6b" if old or read < 90 else "#e8eef8",
                "rooms the last pass could read", "\U0001F4F7 %d%%" % read),
    ]
    h = ['<div style="display:flex;flex-wrap:wrap;gap:6px;margin:2px 0 6px">'
         '%s</div>' % "".join(pills)]
    if old and snap.get("at"):
        h.append('<div style="font-size:12px;color:#ff7a6b">⚠️ Cameras quiet '
                 'since %s</div>' % html.escape(snap["at"]))
    if waste:
        names = ", ".join(html.escape(w) for w in waste[:2])
        more = " +%d" % (len(waste) - 2) if len(waste) > 2 else ""
        h.append('<div style="font-size:12px;color:#ffb547">⚠️ AC on, nobody '
                 'in: %s%s</div>' % (names, more))
    return '<div class="nx-snap">%s</div>' % "".join(h)


def greeting(nudge=None):
    """The first message: the greeting, and today's readings when they are
    not in yet (Shamroze: open it anywhere, it asks for the reading)."""
    return [GREETING] + ([nudge] if nudge else [])


def short_rs(v):
    """1464469 -> '14.6L', 95000 -> '95k', 68 -> '68' (lakh, as bills are
    said here)."""
    v = float(v or 0)
    if v >= 1e5:
        return "%.1fL" % (v / 1e5)
    if v >= 1e3:
        return "%.0fk" % (v / 1e3)
    return "%.0f" % v


def draw_chart(st, item):
    """A chat chart: bars in the given order, light on any theme, each bar
    with its figure (in lakh for rupees)."""
    import altair as alt
    import pandas as pd
    d = pd.DataFrame(item["chart"], columns=["label", "value"])
    d["txt"] = [short_rs(v) for v in d["value"]]
    order = list(d["label"])
    base = alt.Chart(d).encode(
        x=alt.X("label:N", sort=order, title=None,
                axis=alt.Axis(labelAngle=0 if len(d) <= 4 else -45,
                              labelColor="#3c4a63", labelFontSize=10,
                              domainColor="#cfdcf0", ticks=False)),
        y=alt.Y("value:Q", title=None, axis=None,
                scale=alt.Scale(domainMax=float(d["value"].max()) * 1.18
                                if len(d) else None)))
    bars = base.mark_bar(color="#4a7cc7", cornerRadiusTopLeft=4,
                         cornerRadiusTopRight=4)
    text = base.mark_text(dy=-7, fontSize=9.5, color="#2b4c7e",
                          fontWeight="bold").encode(text="txt:N")
    chart = (bars + text).properties(
        height=150, background="#ffffff",
        title=alt.TitleParams(item.get("title", ""), fontSize=12,
                              color="#2b4c7e", anchor="start")) \
        .configure_view(stroke=None)
    try:
        st.altair_chart(chart, theme=None, use_container_width=True)
    except TypeError:
        st.altair_chart(chart, use_container_width=True)


def rooms_html(items):
    """The most wasting rooms as rows, each with its small picture; a tap
    opens it to the chat's width (one picture, two sizes)."""
    out = []
    for i, r in enumerate(items, 1):
        pic = r.get("pic") or {}
        jpg = str(pic.get("jpg") or "")
        words = ('<span class="cw-t"><b>%s%s</b><i>%s</i></span><b class='
                 '"cw-r">%s</b>' % ("%d. " % i if len(items) > 1 else "",
                                    html.escape(r["name"]),
                                    html.escape(r["sub"]),
                                    html.escape(r["rs"])))
        if not re.fullmatch(r"[A-Za-z0-9+/=]+", jpg):
            out.append('<div class="cw"><div class="cw-s">%s</div></div>'
                       % words)
            continue
        at = datetime.fromisoformat(pic["at"])
        out.append(
            '<details class="cw"><summary class="cw-s"><img alt="%s, blurred" '
            'src="data:image/jpeg;base64,%s">%s</summary><div class="cw-n">%s '
            '%s, blurred.</div></details>' % (
                html.escape(r["name"]), jpg, words,
                "Its AC on with nobody in," if pic.get("on")
                else "The room, empty,", when_text(at)))
    return '<div class="cw-all">%s</div>' % "".join(out)


def segments(lines):
    """A message's items in order as ("text", [str]), ("chart", dict) and
    ("rooms", dict), so each sits where its answer puts it."""
    out, buf = [], []
    for x in lines:
        if isinstance(x, dict):
            if buf:
                out.append(("text", buf))
                buf = []
            if x.get("chart"):
                out.append(("chart", x))
            elif x.get("rooms"):
                out.append(("rooms", x))
        else:
            buf.append(x)
    if buf:
        out.append(("text", buf))
    return out

def render(make_ctx, hours_ok=True, nudge=None, snap=None):
    """The corner button and its chat. make_ctx() -> step's ctx, built only
    when somebody talks to it (the figures are read then, not on every
    page). hours_ok: False in the energy-only edition (no teams' hours).
    nudge: a line for the greeting (today's readings not in yet)."""
    import streamlit as st

    st.markdown(chat_css(), unsafe_allow_html=True)
    ss = st.session_state

    def stamp():
        from datetime import datetime, timedelta, timezone
        t = datetime.now(timezone(timedelta(hours=5)))
        return t.strftime("%I:%M %p").lstrip("0").lower()

    if "chat_log" not in ss:
        ss["chat_log"] = [("bot", greeting(nudge))]
        ss["chat_times"] = [stamp()]
        ss["chat_state"] = new_state()
        ss["chat_buttons"] = None

    def say(text, shown=None):
        ctx = make_ctx()
        times = ss.setdefault("chat_times", [])
        times += [None] * (len(ss["chat_log"]) - len(times))
        ss["chat_log"].append(("you", [shown or text]))
        times.append(stamp())
        state, replies, buttons = step(ss["chat_state"], text, ctx)
        ss["chat_state"], ss["chat_buttons"] = state, buttons
        ss["chat_log"].append(("bot", replies))
        times.append(stamp())
        ss["chat_log"] = ss["chat_log"][-30:]
        ss["chat_times"] = times[-len(ss["chat_log"]):]

    def typed():
        t = (ss.get("chat_text") or "").strip()
        if t:
            say(t)

    def body():
        st.markdown('<div class="chat-top"><i class="chat-face big"></i><div>'
                    '<div class="chat-head">%s<i class="chat-live" '
                    'title="online"></i></div>'
                    '<div class="chat-note">Digital Workplace Intelligence &middot; connected</div>'
                    '</div></div>' % BOT_NAME,
                    unsafe_allow_html=True)
        if snap:
            st.markdown(snapshot_html(snap), unsafe_allow_html=True)
        try:
            # taller for an answer with pictures, its chips being few
            tall = 380 if any(isinstance(x, dict) and x.get("rooms")
                              for x in ss["chat_log"][-1][1]) else 240
            box = st.container(height=tall, border=False, autoscroll=True)
        except TypeError:
            box = st.container(height=240, border=False)
        with box:
            log = ss["chat_log"]
            times = ss.get("chat_times") or []
            times = [None] * (len(log) - len(times)) + list(times)
            for i, (who, lines) in enumerate(log):
                new = who == "bot" and i == len(log) - 1 and i > 0
                parts = segments(lines)
                for j, (kind, part) in enumerate(parts):
                    if kind == "text":
                        # the name above the first part, the time under it
                        st.markdown(bubble(who, part, new=new,
                                           at=times[i] if j == 0 else None),
                                    unsafe_allow_html=True)
                        new = False
                        continue
                    try:
                        if kind == "rooms":
                            st.markdown(rooms_html(part["rooms"]),
                                        unsafe_allow_html=True)
                        else:
                            draw_chart(st, part)
                    except Exception:                       # noqa: BLE001
                        let_pass.note()
            # shown by CSS only while the answer is being worked out
            st.markdown(TYPING, unsafe_allow_html=True)
        buttons = ss.get("chat_buttons")
        if buttons is None:
            buttons = menu_buttons(hours_ok)
        # the choices as chips that wrap, K-Electric's way: five fit a
        # phone's screen without scrolling
        try:
            row = st.container(horizontal=True, gap="small",
                               key="chat_chips")
        except TypeError:
            row = st.container()
        with row:
            for i, (value, label) in enumerate(buttons):
                st.button(label, key="chat_b%d_%s" % (len(ss["chat_log"]), i),
                          on_click=say, args=(value, label))
        st.chat_input("Type your message here…", key="chat_text",
                      on_submit=typed)
        st.markdown('<div class="chat-foot">Disrupt Workplace · answers '
                    'from this app’s own figures</div>',
                    unsafe_allow_html=True)

    part = st.fragment(body) if hasattr(st, "fragment") else body
    with st.popover("\U0001F4AC Chat", key="chat_corner"):
        part()
