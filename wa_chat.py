"""WhatsApp operations, part 1: reading exported chats and understanding each
message (3 Dec 2026, the local WhatsApp operations bot's first phase).

Shamroze exports the facilities groups' chats (WhatsApp's own "Export chat")
and used to hand them to Claude for an Excel of complaints, resolved and
not. This module reads those exports -- Android ("24/02/2026, 12:24 pm -
Name: text") and iPhone ("[8/18/26, 1:03:07 PM] Name: text") -- and turns
each message into what it is: a complaint, a job reported done, work in
progress, an instruction, a generator start or stop, diesel added, a meter
reading, or talk. Roman Urdu, Urdu and English, as the groups write them.

Understanding is local: rules first (fast, always there, and the guard on
everything else), and, where they cannot say, the laptop's own language
model through Ollama (llm_understand) -- never a paid or cloud API. Nothing
is invented: a campus, a floor, a room, a reading or a quantity is taken
only when it is written in the message; a reply the model makes up is
thrown away (_grounded). What is unclear goes to a person (wa_store's
review queue), never into a record by guess.

Pure apart from the optional Ollama call (plain HTTP to 127.0.0.1).
"""
import hashlib
import json
import os
import re
import unicodedata
import zipfile
from datetime import datetime

KINDS = ("complaint", "resolution", "in_progress", "instruction",
         "generator_start", "generator_stop", "fuel", "meter_reading",
         "media", "general")
CATEGORIES = ("HVAC", "Electrical", "Generator", "Plumbing", "RO plant",
              "Civil", "Housekeeping", "Safety", "Pest", "IT")

# ------------------------------------------------------------------ parsing
_STAMP = (r"(\d{1,2})/(\d{1,2})/(\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?"
          r"(?:\s*([AaPp])\.?\s?[Mm]\.?)?")
LINE_ANDROID = re.compile(r"^‎?" + _STAMP + r"\s+[-–]\s+(.*)$")
LINE_IOS = re.compile(r"^‎?\[" + _STAMP + r"\]\s+(.*)$")
MEDIA = re.compile(
    r"<(?:media|image|video|audio|sticker|document|gif|contact card)"
    r" omitted>|\b(?:image|video|audio|sticker|document|GIF) omitted\b|"
    r"<attached: [^>]+>|\S+\.(?:jpe?g|png|webp|mp4|3gp|opus|pdf|docx?|xlsx?)"
    r" \(file attached\)", re.I)
FILES = re.compile(r"<attached: ([^>]+)>|(\S+\.(?:jpe?g|png|webp|mp4|3gp|"
                   r"opus|pdf|docx?|xlsx?)) \(file attached\)", re.I)
EDITED = re.compile(r"\s*<This message was edited>\s*$", re.I)
DELETED = re.compile(r"^(?:This message was deleted|You deleted this "
                     r"message)\.?$", re.I)
# WhatsApp wraps a mention's name in Unicode isolates: @⁨Name⁩
ISOLATES = dict.fromkeys(map(ord, "⁨⁩‎‏‪‬"))


def group_of(path):
    """The group's name from an export's file or folder name."""
    base = os.path.splitext(os.path.basename(path))[0]
    if base.lower() in ("_chat", "chat"):
        base = os.path.basename(os.path.dirname(path))
    return re.sub(r"^WhatsApp Chat (?:with|-) ", "", base).strip()


def _day_first(lines):
    """Whether the export writes day/month (Pakistan's Android) or
    month/day (an iPhone set to US): any first field over 12 says day
    first, any second field over 12 month first; day first otherwise."""
    for line in lines:
        m = LINE_ANDROID.match(line) or LINE_IOS.match(line)
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12:
            return True
        if b > 12:
            return False
    return True


def _when(m, day_first):
    a, b, y, h, mi, s, ap = m.groups()[:7]
    day, month = (int(a), int(b)) if day_first else (int(b), int(a))
    year = int(y) + (2000 if len(y) == 2 else 0)
    hour = int(h)
    if ap:
        ap = ap.lower()
        if ap == "p" and hour < 12:
            hour += 12
        elif ap == "a" and hour == 12:
            hour = 0
    return datetime(year, month, day, hour, int(mi), int(s or 0))


def parse_lines(lines, group):
    """Messages from an export's lines: [{group, ts (Karachi clock, naive),
    sender (None for WhatsApp's own notes), text, media, files, edited,
    deleted}] -- a message's further lines joined to it."""
    lines = [ln.rstrip("\r\n") for ln in lines]
    day_first = _day_first(lines)
    out = []
    for line in lines:
        m = LINE_ANDROID.match(line) or LINE_IOS.match(line)
        if not m:
            if out:
                out[-1]["text"] += "\n" + line
            continue
        rest = m.group(8)
        sender, text = None, rest
        head, sep, tail = rest.partition(": ")
        if sep and 0 < len(head) <= 60 and "\n" not in head:
            sender, text = head.translate(ISOLATES).strip(), tail
        out.append({"group": group, "ts": _when(m, day_first),
                    "sender": sender, "text": text})
    for msg in out:
        t = msg["text"]
        msg["edited"] = bool(EDITED.search(t))
        t = EDITED.sub("", t)
        msg["files"] = [a or b for a, b in FILES.findall(t)]
        msg["media"] = bool(MEDIA.search(t))
        t = MEDIA.sub("", t).translate(ISOLATES)
        msg["text"] = re.sub(r"[ \t]+", " ", t).strip()
        msg["deleted"] = bool(DELETED.match(msg["text"]))
    return out


def read_export(path):
    """Messages of one export: its .txt, or the .zip WhatsApp made (the
    chat's text inside it; the media are left in the zip)."""
    if path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            name = next((n for n in z.namelist() if n.lower().endswith(".txt")),
                        None)
            if name is None:
                return []
            raw = z.read(name).decode("utf-8", errors="replace")
        return parse_lines(raw.splitlines(), group_of(path))
    with open(path, encoding="utf-8", errors="replace") as fh:
        return parse_lines(fh.read().splitlines(), group_of(path))


def message_id(msg):
    """The same message read from two exports (an Android one and an
    iPhone one of one group) is one message: the group, the minute and the
    words -- not the sender, whom the iPhone export calls "You"."""
    key = "%s|%s|%s" % (msg["group"], msg["ts"].strftime("%Y-%m-%d %H:%M"),
                        re.sub(r"\s+", " ", msg["text"].lower()).strip())
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------ understanding
def _rx(words):
    return re.compile(r"(?<![\w/])(?:%s)(?![\w/])" % words, re.I)


CAMPUS = (
    (re.compile(r"(?<!\d)140\s*[-,./]?\s*h(?![a-z])", re.I), "140-H"),
    (re.compile(r"(?<!\d)140\s*[-,./]?\s*j(?![a-z])", re.I), "140-J"),
    (re.compile(r"(?<!\d)141\s*[-,./]?\s*c(?![a-z])", re.I), "141-C"),
    (re.compile(r"(?<!\d)141\s*[-,./]?\s*d(?![a-z])", re.I), "141-D"),
)
FLOOR = (
    (_rx(r"basement|bsmt"), "Basement"),
    (_rx(r"ground floor|ground|g\.?\s?floor|g\.f|gf|grnd"), "Ground floor"),
    (_rx(r"first floor|1st floor|1st|first|ff|1 floor|f\.f"), "First floor"),
    (_rx(r"second floor|2nd floor|2nd|second|sf|2 floor|s\.f"),
     "Second floor"),
    (_rx(r"third floor|3rd floor|3rd|top floor|roof\s?top|roof"),
     "Top floor"),
)
# "SF Meeting Room 2" is not "Room 2" (3 Dec: it went to Squat Wolf Room 2)
ROOM = re.compile(r"(?<![\w])(meeting room|mr|room|rm)\s*(?:no\.?|#)?\s*"
                  r"(\d{1,3})(?!\d)", re.I)
AREAS = (
    ("DG area", r"d/?g area|genset area|generator area|dg room"),
    ("battery room", r"battery room"), ("data centre", r"data cent(?:er|re)"
                                        r"|server room"),
    ("UPS room", r"ups room"), ("cafe", r"cafe|cafeteria|canteen"),
    ("washroom", r"wash ?rooms?|washrom|toilet|w/?c"),
    ("pantry", r"pantry|pentry|kitchen"), ("reception", r"reception|resption"),
    ("mosque", r"mosque|masjid|prayer area|prayer room"),
    ("board room", r"board ?room"), ("meeting room", r"meeting room"),
    ("lobby", r"lobby"), ("stairs", r"stairs|staircase|seedhi"),
    ("parking", r"parking"), ("gate", r"main gate|gate"),
    ("RO plant", r"r\.?o\.? plant"), ("store", r"store"),
    ("gym", r"gym"), ("electric room", r"electric(?:al)? room|db room|lt room"),
)
AREA_RX = [(name, _rx(rx)) for name, rx in AREAS]

CATEGORY_RX = {
    "HVAC": _rx(r"a\.?c|a/c|acs|ac's|aircon|air ?condition\w*|split|chiller|"
                r"cooling|thanda|thandi|compressor|gas charg\w*|gas fill\w*|"
                r"pcb|outdoor unit|indoor unit|thermostat|tower unit"),
    "Electrical": _rx(r"lights?|lit|bulbs?|tube ?lights?|led|sockets?|plug|"
                      r"switch(?:es)?|db|d/b|breakers?|mcb|fuse|wires?|wiring|"
                      r"cables?|supply|voltage|trip+(?:ed)?|ups|inverter|"
                      r"panel|earthing|electric\w*|bijli|fan|exhaust|holder"),
    "Generator": _rx(r"generators?|gensets?|gen ?set|diesel|fuel|hour ?meter|"
                     r"warm ?up|dg"),
    "Plumbing": _rx(r"water|pani|leak\w*|tap|drain|blockage|blocked|flush|"
                    r"commode|wash ?basin|basin|pipes?|motor|pump|tank|geyser|"
                    r"shower|seepage|sewer\w*|nali|jet spray"),
    "RO plant": _rx(r"r\.?o\.?|ro plant|tds|membrane|ro filter|dispenser"),
    "Civil": _rx(r"doors?|darwaza|glass|windows?|ceiling|tiles?|walls?|"
                 r"deewar|paint|crack\w*|lock|handle|hinge|stairs|frame|"
                 r"furniture|chairs?|tables?|cabinet|drawer|carpet|partition|"
                 r"blinds?|curtains?|seepage"),
    "Housekeeping": _rx(r"clean\w*|safai|saaf|dust\w*|garbage|kachra|trash|"
                        r"remove|hata\w*|dust ?bin|smell|mop|atom|ashya"),
    "Safety": _rx(r"fire|extinguisher|hazard|unsafe|danger|emergency|smoke|"
                  r"short circuit|first aid|ppe|fire exit"),
    "Pest": _rx(r"pest|cockroach\w*|rats?|chooha|termite|mosquito\w*"),
    "IT": _rx(r"tv|projector|wi-?fi|internet|network|printer|tablet"),
}
# the order a tie is broken in: the trade the job most likely needs
CAT_ORDER = ("Generator", "HVAC", "RO plant", "Electrical", "Plumbing",
             "Safety", "Pest", "Civil", "IT", "Housekeeping")

NEG = r"(?:not|nahi|nahin|nhi|nh|na|no|isn't|doesn't|didn't)"
# a finished action in Roman Urdu: "(kar|kr|laga|lagwa) diya/dia/di/deya
# ...". The imperative ("kar do", "kar dein", "kar dijiye") never matches.
PAST = r"(?:diya|dia|di|dya|deya|deyan|diye|dye|liya|lia|li|chuka|chuke)"
DONE = _rx(
    r"done|work done|fixed|resolved|complete[d]?|completed|"
    r"complete (?:kar|kr) " + PAST + r"|complete ho \w+|"
    r"ho gaya|hogaya|ho gya|hogya|ho gyi|hogai|ho gai|ho chuka|"
    r"(?:kar|kr) " + PAST + r"|kardi|krdi|kardia|kardiya|krdia|krdiya|"
    r"kardya|krdya|kardeya|krdeya|kardiye|"
    r"(?:laga|lga|lagwa|lgwa) " + PAST + r"|lagadia|lgadia|lagadeya|"
    r"lagadiya|lagadeyan|"
    r"replaced|changed|repaired|installed|install ho\w*|"
    r"theek ho \w+|thik ho \w+|sahi ho \w+|properly working|"
    r"working now|ab working|ok ho \w+|"
    # English past forms, and "<verb> kiya" (did): "diesel 50 litre add kiya"
    r"started|stopped|switched (?:on|off)|turned (?:on|off)|shut ?down|"
    r"added|filled|refilled|topped up|"
    r"(?:add|refill|fill|daal|dal|change|replace|install|check|clean|"
    r"repair|service|fit|set|on|off)\w*\s+(?:kiya|kia|kiye)")
FAULT = _rx(
    r"kharab|khrab|not working|nahi chal\w*|nhi chal\w*|nh chal\w*|"
    r"band hai|band ho ga\w*|band ho gy\w*|band ho gai\w*|band hogai\w*|"
    r"issues?|problem|masla|leak\w*|broken|"
    r"break|toot\w*|tut\w*|need to repair|need repair\w*|repair kar\w*|"
    r"defective|crack\w*|trip ho\w*|fuse hai|fuse ho\w*|low|nahi a rahi|"
    r"nhi a rhi|nh arhi|nahi aa raha|nahi aa rahi|not available|missing|"
    r"damage\w*|short|spark\w*|smell|dirty|ganda|gandi|needs? to|need|"
    r"required|request\w*|do the needful|not cover\w*|out of order|not ok|"
    r"hazard|unsafe|danger|pending complain\w*|complain\w*|ruk gaya|"
    r"chal nahi|cooling nahi|nahi kar raha|nhi kr rha|nahi ho raha|"
    r"nhi ho rha|cut off nhi|jal ga\w*|burn\w*|noise|awaz|dropp\w*|"
    r"garam|hot")
# a job reported finished, said plainly: it wins over the fault words that
# say what was fixed ("leakage problem solved"), unless it is negated
SOLVED = _rx(r"solved|resolved|fixed|work done|job done|done|completed?|"
             r"properly working|working properly|working fine|working now|"
             r"ab working|theek chal\w*|sahi chal\w*|service done|"
             r"(?:problem|issue|masla) solve\w*|solve (?:ho|kar|kr)\w*")
NOT_DONE = re.compile(NEG + r"\W+(?:\w+\W+){0,2}?(?:solved|resolved?|fixed|"
                      r"done|complete\w*|hua|hoa|ho\w*)\b|abhi tak|pending|"
                      # Roman Urdu says it after: "resolved nahi hua"
                      r"(?:solved|resolved?|fixed|done|theek|thik|sahi|"
                      r"complete\w*)\s+(?:\w+\s+)?(?:nahi|nhi|nh|nahin)\b|"
                      # a question is no report: "kaam done?", "on hogaya ?"
                      r"(?:done|solved|resolved|fixed|completed?|hogaya|"
                      r"ho gaya|ho gya|hogya|kr di\w*|kar di\w*|kar dia|"
                      r"kr dia)\s*\?|"
                      # a request to have it done: "fixed karwa den"
                      r"(?:fix\w*|done|theek|thik|repair\w*|solve\w*|change|"
                      r"replace)\s+(?:karwa|krwa|kar|kr|ho)\w*\s+(?:den|dein|"
                      r"do|dain|dena|dijiye|jaye|jae)\b|"
                      r"to be (?:fixed|done|resolved|completed)|get (?:this|it)"
                      r" fixed|\bwill\b|we'll|\bneed\w*\s+(?:to\s+)?(?:be\s+)?"
                      r"fix\w*", re.I)
PROCURE = _rx(r"approve\w*|approval|work order|quotation|purchase|po|"
              r"procure\w*|vendor|order (?:de|kar|kr)\w*")
PROGRESS = _rx(
    r"kar raha|kr raha|kr rha|kar rahe|kr rhe|on the way|aa raha|a raha|"
    r"order approve\w*|approval|material|kal ho jayega|kal kar\w*|"
    r"check kar raha|dekh raha|working on|in progress|kaam chal\w*|"
    r"kaam ho raha|inshallah")
ASK = _rx(
    r"karo|kro|krwao|karwao|krwa do|karwa do|kar dein|kardein|krdein|"
    r"krdenn|krden|kar do|kr do|check kro|check karo|bhejo|update do|"
    r"batao|bataen|lagvaen|lagwao|karaien|karwaien|please check|"
    r"plz check|pls check|kindly")
ACK = re.compile(r"^(?:noted|ok(?:ay)?|ji|jee|sure|thanks?|thank you|"
                 r"shukriya|done\?|alright|right|yes|ok sir|okay sir|"
                 r"noted sir|ji sir)[.!\s]*$", re.I)
GEN = r"(?:generators?|gensets?|gen ?set|dg)"
GEN_ON = re.compile(GEN + r"\W+(?:\w+\W+){0,4}?(?:on|start\w*|chala\w*|"
                    r"chal raha|warm ?up)(?!\w)|(?:start\w*|chala\w*|"
                    r"warm ?up)\W+(?:\w+\W+){0,3}?" + GEN, re.I)
GEN_OFF = re.compile(GEN + r"\W+(?:\w+\W+){0,4}?(?:off|band|stop\w*)(?!\w)"
                     r"|(?:off|band|stop\w*)\W+(?:\w+\W+){0,3}?" + GEN, re.I)
FUEL = re.compile(r"(?:diesel|fuel)\W+(?:\w+\W+){0,6}?(?:refill\w*|add\w*|"
                  r"dala|daala|daal\w*|full|fill\w*|\d)|(?:refill\w*|fill"
                  r"\W?up)\W+(?:\w+\W+){0,5}?(?:diesel|fuel|" + GEN + r")|"
                  + GEN + r"\W+(?:\w+\W+){0,3}?refill\w*", re.I)
QTY = re.compile(r"(\d+(?:\.\d+)?)\s*(litres?|liters?|ltrs?|l\b|cans?|"
                 r"gallons?)", re.I)
METER = re.compile(r"(?:meter|ke\b|k-electric)", re.I)
READING = re.compile(r"(?<![\d.])(\d{3,7}(?:\.\d{1,2})?)(?![\d.])")
METER_NO = re.compile(r"meter\s*(?:no\.?|#)?\s*(\d)\b|^\s*(\d)\s*[,.)-]",
                      re.I)
HOURS = re.compile(r"(?:hour\s*meter|hours?|hrs?|reading)\D{0,12}"
                   r"(\d{2,6}(?:\.\d)?)", re.I)


def where(text):
    """{campuses, floor, room, area} written in the message, nothing more."""
    campuses = [name for rx, name in CAMPUS if rx.search(text)]
    floor = next((name for rx, name in FLOOR if rx.search(text)), None)
    m = ROOM.search(text)
    room = None
    if m:
        room = ("Meeting Room %d" if m.group(1).lower() in ("meeting room",
                                                            "mr")
                else "Room %d") % int(m.group(2))
    area = next((name for name, rx in AREA_RX if rx.search(text)), None)
    return {"campuses": campuses, "floor": floor, "room": room, "area": area}


def category(text):
    """The trade a message is about, by its words; None when none."""
    hits = {c: len(rx.findall(text)) for c, rx in CATEGORY_RX.items()}
    best = max(hits.values()) if hits else 0
    if not best:
        return None
    return next(c for c in CAT_ORDER if hits.get(c) == best)


def _negated_done(text):
    """'not working' / 'cooling nahi kar raha' read as done by a careless
    rule: a negation just before the done word."""
    return re.search(NEG + r"\W+(?:\w+\W+){0,2}?(?:working|kar raha|"
                     r"kr raha|chal raha|ho raha)", text, re.I) is not None


def understand(msg):
    """What a message is, by rules: {kind, category, campuses, floor, room,
    area, reading, meter, qty, unit, hour_meter, confidence, how}. The
    confidence says how sure the rules are; under 0.6 a record is not made
    from it by itself."""
    text = msg.get("text") or ""
    low = text.lower()
    out = dict(where(text), kind="general", category=category(text),
               reading=None, meter=None, qty=None, unit=None,
               hour_meter=None, confidence=0.3, how="rules")
    if msg.get("sender") is None or msg.get("deleted"):
        out.update(kind="general", confidence=0.0)
        return out
    if not text:
        out.update(kind="media" if msg.get("media") else "general",
                   confidence=0.9 if msg.get("media") else 0.0)
        return out
    if ACK.match(text.strip()):
        out.update(kind="general", confidence=0.9)
        return out
    located = bool(out["campuses"] or out["floor"] or out["room"]
                   or out["area"])
    # the generator's own events first: they carry readings. An event is a
    # thing done ("off kar diya"), never an order ("on krdo"), a question
    # ("off kar diye?") or a rule ("on off electricians k elawa koi nai")
    if re.search(GEN, low, re.I) or "diesel" in low or "fuel" in low:
        q = QTY.search(text)
        h = HOURS.search(text)
        did = DONE.search(text) and not NOT_DONE.search(text)
        if FUEL.search(text) and did:
            out.update(kind="fuel", category="Generator",
                       qty=float(q.group(1)) if q else None,
                       unit=_unit(q.group(2)) if q else None,
                       confidence=0.85 if q else 0.7)
            return out
        if GEN_OFF.search(text) and did:
            out.update(kind="generator_stop", category="Generator",
                       hour_meter=float(h.group(1)) if h else None,
                       confidence=0.8)
            return out
        if GEN_ON.search(text) and did:
            out.update(kind="generator_start", category="Generator",
                       hour_meter=float(h.group(1)) if h else None,
                       confidence=0.8)
            return out
    if METER.search(text) and "reading" in low:
        # a meter's face has four digits or more; "140-H" is a campus
        bare = text
        for rx, _name in CAMPUS:
            bare = rx.sub(" ", bare)
        r = [x for x in READING.findall(bare) if len(x.split(".")[0]) >= 4]
        if r:
            n = METER_NO.search(text)
            out.update(kind="meter_reading", category="Electrical",
                       reading=float(r[-1]),
                       meter=("Meter %s" % (n.group(1) or n.group(2)))
                       if n else None, confidence=0.8)
            return out
    not_done = bool(NOT_DONE.search(text))
    done = DONE.search(text) and not _negated_done(text) and not not_done
    solved = SOLVED.search(text) and not not_done and not _negated_done(text)
    fault = FAULT.search(text) or _negated_done(text) or not_done
    if solved or (done and not fault):
        out.update(kind="resolution",
                   confidence=0.8 if (located and out["category"]) else
                   0.65 if (located or out["category"]) else 0.45)
        return out
    if (PROGRESS.search(text) or PROCURE.search(text)) and not fault:
        out.update(kind="in_progress", confidence=0.6 if located else 0.45)
        return out
    if fault or (out["category"] and located and ASK.search(text)):
        out.update(kind="complaint",
                   confidence=0.85 if (located and out["category"]) else
                   0.6 if (located or out["category"]) else 0.4)
        return out
    if msg.get("media") and out["category"] and located:
        # a photo with a place and a trade: most likely a report, but no
        # word says so -- for a person to confirm
        out.update(kind="complaint", confidence=0.55)
        return out
    if ASK.search(text):
        out.update(kind="instruction", confidence=0.6)
        return out
    if out["category"] and located:
        # a location and a trade but no verb: likely a report with a photo
        out.update(kind="complaint", confidence=0.5)
    return out


def _unit(u):
    u = u.lower()
    if u.startswith("l") or u.startswith("ltr"):
        return "litre"
    if u.startswith("can"):
        return "can"
    return "gallon"


# --------------------------------------------- the local model (Ollama)
OLLAMA = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
# 4 Dec: the 3B model (1.8 GB) by default -- the 7B needs 5-6 GB, and the
# camera loop leaves this laptop about 1-1.5 GB free
MODEL = os.getenv("WA_MODEL", "qwen2.5:3b")
PROMPT = (
    "You read facilities-management WhatsApp messages from a company in "
    "Karachi. They are in Roman Urdu, Urdu or English. Classify ONE message."
    " Reply with JSON only: {\"kind\": one of %s, \"category\": one of %s or "
    "null, \"campus\": the campus exactly as written (like 140-H, 141-D) or "
    "null, \"reading\": a number written in the message or null}. Never add "
    "anything that is not in the message.") % (list(KINDS), list(CATEGORIES))


def _http(path, body=None, timeout=5):
    """Ollama on this laptop, by the standard library (no new dependency;
    the hosted page has no Ollama and never calls this)."""
    import urllib.request
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(OLLAMA + path, data=data, headers={
        "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def llm_available(timeout=2):
    """Whether the laptop's Ollama answers and has the model."""
    try:
        tags = _http("/api/tags", timeout=timeout)
        return any(m.get("name") == MODEL for m in tags.get("models", []))
    except Exception:                                       # noqa: BLE001
        return False


def _grounded(reply, text):
    """The model's reply, kept only where every value it gives is in the
    message: a kind and a category from the lists, a campus the rules can
    find in the words, a reading written there. Anything else is dropped."""
    out = {}
    if reply.get("kind") in KINDS:
        out["kind"] = reply["kind"]
    if reply.get("category") in CATEGORIES:
        out["category"] = reply["category"]
    camp = reply.get("campus")
    if camp and camp in [n for rx, n in CAMPUS if rx.search(text)]:
        out["campuses"] = [camp]
    r = reply.get("reading")
    try:
        r = float(r) if r is not None else None
    except (TypeError, ValueError):
        r = None
    if r is not None and any(abs(float(x) - r) < 1e-6
                             for x in READING.findall(text)):
        out["reading"] = r
    return out


def llm_understand(msg, timeout=120, threads=4):
    """The local model's reading of one message, grounded (or {} when the
    model is not there or says nothing usable). Few threads and a short
    keep-alive: the camera loop shares this laptop and comes first."""
    try:
        body = {"model": MODEL, "stream": False, "format": "json",
                "keep_alive": "60s",
                "options": {"temperature": 0, "num_thread": threads,
                            "num_ctx": 1024, "num_predict": 80},
                "messages": [{"role": "system", "content": PROMPT},
                             {"role": "user", "content": msg["text"][:600]}]}
        r = _http("/api/chat", body, timeout=timeout)
        reply = json.loads(r["message"]["content"])
        return _grounded(reply if isinstance(reply, dict) else {},
                         msg["text"])
    except Exception:                                       # noqa: BLE001
        return {}


def normalize(text):
    """For matching: lower case, accents and punctuation off."""
    t = unicodedata.normalize("NFKD", text or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()
