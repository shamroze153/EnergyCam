"""Check the room-by-room AC electricity ledger.

    python test_energy_rooms.py
"""
import sys
from datetime import timedelta, timezone

import pandas as pd

import energy_rooms as er

PKT = timezone(timedelta(hours=5))
FAILURES = []
RATES = (67.0, 81.0)
WINDOW = (18.5, 22.5)


def check(label, got, want):
    ok = got == want
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILURES.append(label)


def at(h, m=0, day=12):
    return (pd.Timestamp(2026, 11, day).tz_localize(PKT)
            + pd.Timedelta(hours=h, minutes=m)).tz_convert("UTC")


def events(room, rows):
    return pd.DataFrame([{"timestamp": t, "room": room, "status": s,
                          "people": p, "ac_state": ac, "ac_units_on": u}
                         for t, s, p, ac, u in rows])


def room(name, count=1, alerts=True, kw=1.2):
    return {"room": name, "has_unit": True, "alerts": alerts,
            "ac_count": count, "unit_kw": kw, "floor": "Ground floor",
            "dept": "", "tons_total": float(count)}


START, END = at(0), at(24)
ALIVE = [(START, END)]


def by_heat():
    """22 Dec: a unit no camera reads runs by the day's heat."""
    import day_heat as dh
    a = {"ac_duty": 0.5, "unread_duty_per_c": 0.11, "unread_duty_from_c": 20,
         "unread_duty_most": 0.7}
    check("a cool day: off", dh.share(a, 19.5), 0.0)
    check("23 C: a third of its rating", dh.share(a, 23.0), 0.33)
    check("the heat of June is held", dh.share(a, 32.0), 0.7)
    check("no heat known: as a unit seen on", dh.share(a, None), 0.5)
    check("a missing day is the days before it", round(dh.of_days(
        {"2026-12-14": 20.8, "2026-12-15": 20.5}, ["2026-12-17"]), 2), 20.65)
    check("nothing known near it", dh.of_days(
        {"2026-11-01": 27.0}, ["2026-12-17"]), None)
    check("the days a window touches", dh.days_of(at(16), at(40)),
          ["2026-11-12", "2026-11-13"])
    check("a day ends at midnight", dh.days_of(at(0), at(24)),
          ["2026-11-12"])
    known = {"2026-11-12": 22.0, "2026-11-13": 24.0}
    check("two days, their mean", dh.unread_duty(a, known, at(16), at(40)),
          0.33)
    hr = events("HR", [(at(0), "empty", 0, "unknown", None),
                       (at(10), "occupied", 3, "unknown", None),
                       (at(14), "empty", 0, "unknown", None)])
    usual = er.room_day(hr, room("HR", 2), START, END, ALIVE, 0, RATES,
                        WINDOW, None, 0.5)
    cool = er.room_day(hr, room("HR", 2), START, END, ALIVE, 0, RATES,
                       WINDOW, None, 0.5, 0.1)
    warm = er.room_day(hr, room("HR", 2), START, END, ALIVE, 0, RATES,
                       WINDOW, None, 0.5, 0.7)
    check("cool: a fifth of the electricity",
          round(cool["kwh"] / usual["kwh"], 3), 0.2)
    check("and a fifth of the hours", round(cool["on_h"] / usual["on_h"], 3),
          0.2)
    check("warm: harder, never longer",
          (round(warm["kwh"] / usual["kwh"], 3),
           warm["on_h"] == usual["on_h"]), (1.4, True))
    seen = events("Cafe", [(at(0), "empty", 0, "off", 0),
                           (at(10), "occupied", 8, "on", 2),
                           (at(14), "empty", 0, "off", 0)])
    check("a unit a camera reads is as it was",
          [er.room_day(seen, room("Cafe", 6), START, END, ALIVE, 6, RATES,
                       WINDOW, None, 0.5, u)["kwh"] for u in (None, 0.0)],
          [2 * 1.2 * 0.5 * 4] * 2)
    # units = 40 a day + what is known + 0.1 x rated kWh x degrees over 20
    rows = [(1.0, 40 + 10 + 0.1 * k * max(0, t - 20), 10.0, [(k, t)])
            for k, t in ((200, 27), (180, 25), (210, 22), (190, 19), (60, 26),
                         (220, 24), (150, 21), (205, 23))]
    got = dh.fit(rows)
    check("the fit finds what made it", (got[0], round(got[1]),
                                         round(got[2], 3)), (20, 40, 0.1))
    check("the small print says it", ["33%" in er.unread_note(0.33, 23.0),
                                      "off" in er.unread_note(0.0, 19.0),
                                      er.unread_note(None, None)],
          [True, True, ""])


def nights_and_week():
    """23 Dec: the night set apart from the day; the Numbers tab's week."""
    import day_story as ds
    # last night's people until one, a cleaner at seven, the staff at nine
    late = ds.spells(events("A", [(at(-2), "occupied", 2, None, None),
                                  (at(1), "empty", 0, None, None),
                                  (at(7), "occupied", 1, None, None),
                                  (at(7, 20), "empty", 0, None, None),
                                  (at(9), "occupied", 4, None, None),
                                  (at(18), "empty", 0, None, None)]),
                     START, END)
    check("the AC of a room in use past midnight: the night's stretch, the "
          "day's, never the cleaner's round",
          er.sessions(late, START), [(at(0), at(1)), (at(9), at(18))])
    guard = ds.spells(events("A", [(at(-2), "empty", 0, None, None),
                                   (at(2), "occupied", 1, None, None),
                                   (at(2, 30), "empty", 0, None, None),
                                   (at(9), "occupied", 4, None, None),
                                   (at(18), "empty", 0, None, None)]),
                      START, END)
    check("a guard's half hour at two switches nothing on, as before",
          er.sessions(guard, START), [(at(9), at(18))])
    hours = [[0.0, 0.0] for _ in range(24)]
    hours[14], hours[23] = [90.0, 30.0], [70.0, 70.0]
    led = [{"room": "A", "seen_waste_rs": 100.0, "seen_waste_kwh": 1.5,
            "empty_on_h": 2.0, "hourly": hours, "read": 1, "units": 1},
           {"room": "B", "seen_waste_rs": 0.0, "empty_on_h": 0.0,
            "hourly": [[5.0, 0.0]] * 24, "read": 0, "units": 3}]

    def split(a, b):
        return {"working hours" if 10 <= a.hour < 20 else "after hours": 60.0}
    got = er.seen_week([(at(0).tz_convert(PKT).date(), led, False)], split)
    check("the week as the cameras saw it: rupees, hours, by kind, by room, "
          "units read",
          (got["rs"], got["h"], got["by"], got["rooms"], got["read"],
           got["units"]),
          (100.0, 2.0, {"working hours": 30.0, "after hours": 70.0},
           {"A": (100.0, 2.0)}, 1, 4))
    page = er.seen_week_page("light", got, ("working hours", "after hours"))
    check("its page: the figures, the room, and what nobody knows",
          ("Rs 100" in page, "Rs 70" in page, ">A<" in page,
           "1 of 4 units" in page, "B<" in page),
          (True, True, True, True, False))
    none = er.seen_week([], split)
    check("a week with nothing seen on says so",
          "No AC was seen running" in er.seen_week_page(
              "dark", none, ("working hours",)), True)


def main():
    nights_and_week()
    by_heat()
    # Read: the cafe's camera saw two units on 10:00-14:00 with people in,
    # then one unit on 14:00-15:00 with the room empty.
    cafe = events("Cafe", [
        (at(0), "empty", 0, "off", 0),
        (at(10), "occupied", 8, "on", 2),
        (at(14), "empty", 0, "on", 1),
        (at(15), "empty", 0, "off", 0)])
    r = er.room_day(cafe, room("Cafe", 6), START, END, ALIVE, 6, RATES,
                    WINDOW, None)
    check("read: the measured units, not every unit in the room",
          round(r["kwh"], 2), round(4 * 2 * 1.2 + 1 * 1 * 1.2, 2))
    check("read: an hour on with nobody in is the waste",
          round(r["waste_kwh"], 2), 1.2)
    check("read: off-peak hours at the off-peak rate",
          round(r["rs"], 2), round((4 * 2 * 1.2 + 1.2) * 67, 2))
    check("read: badge", er.badge(r), "read")
    # Hour by hour (Shamroze, 16 Nov): the same rupees, in the hours they
    # went, the waste in the 2-3 pm hour only.
    hours = r["hourly"]
    check("hourly: the hours add up to the day",
          round(sum(h[0] for h in hours), 2), round(r["rs"], 2))
    check("hourly: 10 am to 2 pm hold the two units, 2-3 pm the one",
          [round(hours[h][0], 2) for h in (9, 10, 13, 14, 15)],
          [0.0, round(2 * 1.2 * 67, 2), round(2 * 1.2 * 67, 2),
           round(1.2 * 67, 2), 0.0])
    check("hourly: the waste is the 2-3 pm hour",
          [h for h in range(24) if hours[h][1] > 0], [14])
    check("hourly: the stretch with nobody in, as a tip",
          [(a, b, round(rs, 2)) for a, b, rs in
           er.waste_stretches(er.hourly([r]))], [(14, 15, round(1.2 * 67, 2))])
    page = er.hours_page("dark", [r], "Cafe",
                         [(START.date(), [r], False)])
    check("hourly page: names the stretch and draws the days",
          ("2 pm to 3 pm" in page, "Nobody in" in page), (True, True))
    check("hourly page: an unknown room draws nothing",
          er.hours_page("dark", [r], "Nowhere"), "")
    g = er.glance("light", [r], [r], 10, 71)
    check("glance: the four figures and the tip",
          ("10 of 71" in g, "2 pm to 3 pm" in g, "Today&#x27;s tip" in g
           or "Today's tip" in g), (True, True, True))
    check("glance: a day with nothing says so, and does not fail",
          "No hour today" in er.glance("light", [], [], 0, 0), True)
    # 19 Nov, Shamroze: follow up how many are in camera, how many read.
    check("glance: units in camera but not yet read are counted apart",
          "16 more in camera, waiting to be calibrated"
          in er.glance("light", [r], [r], 10, 71, in_view=26), True)
    check("  and with none waiting, the old note",
          "the rest are estimated from people"
          in er.glance("light", [r], [r], 10, 71, in_view=10), True)

    # Every room, every day: yesterday, the day before, the week's totals
    # leave out today.
    def lr(name, rs, waste):
        return {"room": name, "rs": rs, "waste_rs": waste, "watched_h": 24}
    wk = [(pd.Timestamp("2026-11-15").date(), [lr("Cafe", 300, 40)], False),
          (pd.Timestamp("2026-11-16").date(), [lr("Cafe", 1000, 100),
                                               lr("HR", 50, 0)], False),
          (pd.Timestamp("2026-11-17").date(), [lr("Cafe", 999, 9)], True)]
    w = er.rooms_week("light", wk, {"campus": "141"})
    check("rooms_week: yesterday and the day before, said",
          ("Yesterday (Mon) <b>Rs 1,050</b>" in w,
           "The day before (Sun) <b>Rs 300</b>" in w), (True, True))
    check("rooms_week: the cafe's two whole days, today left out",
          ("Rs 1,300" in w, "Rs 140" in w, "2 days" in w), (True, True, True))
    check("rooms_week: the dearest room first, linked",
          (w.index("Cafe") < w.index("HR"), "room=Cafe" in w), (True, True))
    check("rooms_week: a usual day, whole days only",
          "A usual day <b>Rs 675</b>" in w, True)
    # More units than people: the cafe, one unit for five, four running
    # for three people from 15:00 to 16:00 -- one for them, one spare, two
    # too many; at 16:00 twelve people, four needed, none too many.
    busy = events("Cafe", [(at(0), "empty", 0, "off", 0),
                           (at(15), "occupied", 3, "on", 4),
                           (at(16), "occupied", 12, "on", 4),
                           (at(17), "empty", 0, "off", 0)])
    row = room("Cafe", 6)
    row["people_per_unit"] = 5
    r = er.room_day(busy, row, START, END, ALIVE, 6, RATES, WINDOW, None)
    check("too many: two units for an hour", round(r["over_kwh"], 2),
          round(2 * 1.2, 2))
    check("too many: one stretch, 4 for 3, 2 would do",
          [(s["units"], s["people"], s["need"]) for s in r["over"]],
          [(4, 3, 2)])
    check("too many: the card says it",
          "4 running for 3 people, 2 would do" in er.too_many("light", [r]),
          True)
    check("too many: a room without people_per_unit has none",
          er.room_day(busy, room("Cafe", 6), START, END, ALIVE, 6, RATES,
                      WINDOW, None)["over"], [])
    check("units_needed: never more than the room has, one spare",
          (er.units_needed(0, 5, 6), er.units_needed(13, 5, 6),
           er.units_needed(40, 5, 6)), (1, 4, 6))
    # 28 Nov: the hosted One room page broke on a NaN people-per-unit
    check("  no usable people-per-unit (NaN, None, 0, text): every unit "
          "needed, never an error",
          (er.units_needed(13, float("nan"), 6), er.units_needed(13, None, 6),
           er.units_needed(13, 0, 6), er.units_needed(13, "x", 6),
           er.units_needed(float("nan"), 5, 6)), (6, 6, 6, 6, 1))
    check("rooms_week: nothing to show is empty", er.rooms_week("light", []),
          "")

    # Peak minutes cost the peak rate: one unit on 18:00-19:00 is 30 off-peak
    # minutes and 30 peak ones.
    eve = events("Admin", [(at(0), "empty", 0, "off", 0),
                           (at(18), "occupied", 2, "on", 1),
                           (at(19), "occupied", 2, "off", 0)])
    r = er.room_day(eve, room("Admin"), START, END, ALIVE, 1, RATES, WINDOW,
                    None)
    check("the peak half hour at the peak rate", round(r["rs"], 2),
          round(0.6 * 67 + 0.6 * 81, 2))

    # Assumed: nobody reads the unit. People 9:30-13:00 and 14:00-19:00 (an
    # hour's lunch: the AC stays on through it), then a cleaner's round at
    # 21:00 for ten minutes, which switches nothing on.
    hr = events("HR", [
        (at(0), "empty", 0, None, None),
        (at(9, 30), "occupied", 4, None, None),
        (at(13), "empty", 0, None, None),
        (at(14), "occupied", 4, None, None),
        (at(19), "empty", 0, None, None),
        (at(21), "occupied", 1, None, None),
        (at(21, 10), "empty", 0, None, None)])
    r = er.room_day(hr, room("HR", 2), START, END, ALIVE, 0, RATES, WINDOW,
                    None)
    check("assumed: on from settling in to the last leaving",
          round(r["on_h"], 2), 9.5)
    # 3 Dec: waste is what a camera saw -- a unit only taken to run is
    # never "on with nobody in"; its empty hour is kept apart, estimated
    check("assumed: the empty lunch hour is not counted as waste",
          (round(r["empty_on_h"], 2), round(r["waste_rs"], 2),
           round(r["seen_waste_rs"], 2)), (0.0, 0.0, 0.0))
    check("  but kept apart as an estimate",
          (round(r["assumed_empty_on_h"], 2), r["est_waste_rs"] > 0), (1.0, True))
    check("  and no hour has 'nobody in' rupees",
          sum(h[1] for h in r["hourly"]), 0.0)
    check("assumed: every unit at its rated kW", round(r["kwh"], 2),
          round(9.5 * 2.4, 2))
    check("assumed: badge", er.badge(r), "assumed")

    # Gone three hours in the afternoon: two switch-ons, not one long day.
    long_gap = events("HR", [
        (at(0), "empty", 0, None, None),
        (at(9), "occupied", 3, None, None),
        (at(12), "empty", 0, None, None),
        (at(15), "occupied", 3, None, None),
        (at(17), "empty", 0, None, None)])
    r = er.room_day(long_gap, room("HR"), START, END, ALIVE, 0, RATES,
                    WINDOW, None)
    check("many rooms' hours stay hours: 61.6 is 62h, not 2d",
          [er._h(x) for x in (61.6, 47.9, 0.5)], ["62h", "47h", "30m"])
    check("a gap of two hours or more is taken as switched off",
          round(r["on_h"], 2), 5.0)
    check("so none of it is waste", round(r["waste_kwh"], 2), 0.0)

    # Part read: three units, one read. The read one ran 10-12; people were
    # in 10-16, so the other two are assumed on 10-16.
    lc = events("LC", [
        (at(0), "empty", 0, "off", 0),
        (at(10), "occupied", 5, "on", 1),
        (at(12), "occupied", 5, "off", 0),
        (at(16), "empty", 0, "off", 0)])
    r = er.room_day(lc, room("LC", 3), START, END, ALIVE, 1, RATES, WINDOW,
                    None)
    check("part read: the read unit measured, the other two assumed",
          round(r["kwh"], 2), round(2 * 1.2 + 6 * 2 * 1.2, 2))
    check("part read: only the measured part counts as measured",
          round(r["measured_kwh"], 2), 2.4)
    check("part read: badge", er.badge(r), "read 1 of 3")
    check("part read: the assumed units' hours kept apart",
          (round(r["on_h"], 2), round(r["assumed_on_h"], 2)), (2.0, 6.0))

    # The AC line under a room's people, slot by slot (Shamroze, 13 Nov:
    # "was the AC running or off while it sat empty?"). Hourly slots here.
    s = er.ac_slots(cafe, room("Cafe", 6), 6, START, at(16), END, 24, ALIVE)
    check("read: off before ten", s[9], er.OFF)
    check("read: running with people in", s[10], er.ON)
    check("read: running with nobody in is waste", s[14], er.WASTE)
    check("read: off again after three", s[15], er.OFF)
    check("read: still to come after now", s[16], "later")
    unread = events("Cafe", [(at(0), "empty", 0, None, None)])
    check("read room, no reading: not read, never off",
          er.ac_slots(unread, room("Cafe"), 1, START, at(16), END, 24,
                      ALIVE)[5], er.UNREAD)
    # Part read, every read unit off: the loop writes the room unknown but
    # 0 units on -- the read units off, not "not read".
    part_off = events("Cafe", [(at(0), "empty", 0, None, 0),
                               (at(9, 30), "occupied", 4, "on", 2)])
    s = er.ac_slots(part_off, room("Cafe", 6), 5, START, at(12), END, 24,
                    ALIVE)
    check("part read, read units all off: off", s[8], er.OFF)
    check("  and on once one runs", s[10], er.ON)
    s = er.ac_slots(hr, room("HR", 2), 0, START, at(23), END, 24, ALIVE)
    check("assumed: on while people are in", s[10], er.ASSUMED_ON)
    check("assumed: the lunch hour inside the stretch is waste", s[13],
          er.ASSUMED_WASTE)
    check("assumed: the cleaner's round switches nothing on", s[21],
          er.ASSUMED_OFF)
    check("assumed: off before anybody came", s[8], er.ASSUMED_OFF)
    gap = [(START, at(12)), (at(14), END)]
    s = er.ac_slots(cafe, room("Cafe", 6), 6, START, at(16), END, 24, gap)
    check("a stretch nobody watched is blank, not off", s[12], None)
    check("a room with no unit has no AC line",
          er.ac_slots(cafe, {"room": "Lobby", "has_unit": False}, 0, START,
                      at(16), END, 24, ALIVE), [])

    # How many units ran, stretch by stretch (Shamroze, 18 Nov). Hourly
    # slots: two units 10-14 with 8 people, one 14-15 with nobody in.
    s = er.unit_slots(cafe, room("Cafe", 6), START, at(16), END, 24, ALIVE)
    check("units: counted with the people in", s[10], (2, 8))
    check("units: one running, nobody in", s[14], (1, 0))
    check("units: still to come after now", s[16], "later")
    spans = er.unit_spans(s, START, END)
    check("units: stretches where the count holds",
          [(sp["from"], sp["to"], sp["units"], sp["most"]) for sp in spans],
          [(at(0), at(10), 0, 0), (at(10), at(14), 2, 8),
           (at(14), at(15), 1, 0), (at(15), at(16), 0, 0)])
    s = er.unit_slots(cafe, room("Cafe", 6), START, at(16), END, 24, gap)
    spans = er.unit_spans(s, START, END)
    check("units: a stretch nobody watched breaks it, never joined over",
          [(sp["from"], sp["to"]) for sp in spans if sp["units"] == 2],
          [(at(10), at(12))])
    unread = events("Cafe", [(at(0), "empty", 0, None, None)])
    check("units: no unit read is no stretch at all",
          er.unit_spans(er.unit_slots(unread, room("Cafe"), START, at(16),
                                      END, 24, ALIVE), START, END), [])

    # A server room: cooled all day on purpose.
    dc = events("DC", [(at(0), "empty", 0, None, None)])
    r = er.room_day(dc, room("DC", 1, alerts=False), START, END, ALIVE, 0,
                    RATES, WINDOW, None)
    check("a room cooled around the clock: 24 hours", round(r["on_h"], 2),
          24.0)
    check("and none of it waste", r["waste_rs"], 0.0)

    # Time the loop was not running is not counted.
    half = [(START, at(12))]
    r = er.room_day(cafe, room("Cafe", 6), START, END, half, 6, RATES,
                    WINDOW, None)
    check("unwatched time is left out, not assumed", round(r["kwh"], 2),
          round(2 * 2 * 1.2, 2))

    # A room with no unit is not in the ledger at all.
    check("no unit, no line",
          er.room_day(cafe, {"room": "Lobby", "has_unit": False}, START,
                      END, ALIVE, 0, RATES, WINDOW, None), None)

    # The ledger and its page.
    rooms = pd.DataFrame([room("Cafe", 6), room("HR", 2),
                          dict(room("Lobby"), has_unit=False)])
    both = pd.concat([cafe, hr])
    rows = er.ledger(both, rooms, START, END, None, {"Cafe": 6}, RATES,
                     WINDOW)
    check("the ledger has a line per room with a unit",
          [r["room"] for r in rows], ["HR", "Cafe"])
    t = er.totals(rows)
    check("totals add the rooms up", round(t["kwh"], 2),
          round(sum(r["kwh"] for r in rows), 2))
    html = er.page("light", "AC electricity today", rows, {"campus": "141"},
                   {"rs": t["rs"] * 2}, "yesterday by this time", 3)
    check("the page compares with the day before", "−50% on yesterday" in
          html, True)
    check("the page says what it leaves out", "3 units in rooms no camera"
          in html, True)
    check("the page names each kind", all(w in html for w in (
        ">read<", ">assumed<")), True)
    check("the dark page draws too", er.page("dark", "x", rows, {})
          .startswith("<style>"), True)
    check("an empty ledger draws", "0 kWh" in er.page("dark", "x", [], {}),
          True)

    # A unit that is on draws half its rated kW on average: half the kWh.
    r = er.room_day(hr, room("HR", 2), START, END, ALIVE, 0, RATES, WINDOW,
                    None, duty=0.5)
    check("the duty halves the kWh", round(r["kwh"], 2),
          round(9.5 * 2.4 / 2, 2))
    check("but not the hours", round(r["on_h"], 2), 9.5)
    check("and the room's rated kW is still its rated kW", r["kw"], 2.4)

    # The check against the meters: the latest two days every meter was
    # read, the last save of each day, plus the panels' figure.
    readings = pd.DataFrame([
        {"meter": "gf", "taken": at(17, 38, day=10), "reading": 51282.0},
        {"meter": "gf", "taken": at(17, 46, day=10), "reading": 51282.0},
        {"meter": "ff", "taken": at(17, 46, day=10), "reading": 32744.0},
        {"meter": "gf", "taken": at(16, 49, day=11), "reading": 51505.0},
        {"meter": "ff", "taken": at(16, 49, day=11), "reading": 33003.0},
        {"meter": "ff", "taken": at(9, 0, day=12), "reading": 33100.0}])
    solar = pd.DataFrame([{"taken": at(16, 49, day=11), "kwh": 281.0}])
    w = er.meter_window(readings, ["gf", "ff"], solar)
    check("the meters: grid on both", w["grid"], 482.0)
    check("plus the panels", w["total"], 763.0)
    check("from the last save of the first day", w["from"], at(17, 46, day=10))
    check("a day only one meter was read on is not the end", w["to"],
          at(16, 49, day=11))
    check("one day of readings is no stretch yet",
          er.meter_window(readings[readings["taken"] < at(0, day=11)],
                          ["gf", "ff"], solar), None)
    html = er.page("light", "x", [], {}, check=dict(w, ac_kwh=534.0),
                   duty=0.5)
    check("the page shows the ACs' share of the building", "70%" in html,
          True)
    check("and says what the duty is", "draw 50% of its rated" in html, True)

    # Is it getting better: a column a day, today marked as not whole.
    def tot(rs, waste, kwh=10.0):
        return {"rs": rs, "waste_rs": waste, "kwh": kwh}

    week = [(pd.Timestamp(2026, 11, 9).date(), tot(0, 0, 0), False),
            (pd.Timestamp(2026, 11, 10).date(), tot(9000, 2000), False),
            (pd.Timestamp(2026, 11, 11).date(), tot(9000, 3000), False),
            (pd.Timestamp(2026, 11, 12).date(), tot(8000, 1250), False),
            (pd.Timestamp(2026, 11, 13).date(), tot(3000, 400), True)]
    html = er.trend("light", week)
    check("a day nobody watched is left off the week",
          "Mon 9" in html, False)
    check("the last whole day against the days before it",
          "<b>Thursday</b>: Rs 1,250 ran with nobody in" in html
          and "50% less" in html, True)
    check("today is labelled as not a whole day", "so far" in html, True)
    check("the worst whole day is pointed at", "most wasted" in html, True)
    check("a single day is no trend", er.trend("dark", week[:2]), "")
    # A day the loop watched only part of is drawn but not compared: the
    # first cut called a whole Wednesday "764% worse" than three of those.
    part = [(week[1][0], dict(week[1][1], watched_h=10.4), False),
            (week[2][0], dict(week[2][1], watched_h=23.5), False),
            (week[4][0], dict(week[4][1], watched_h=14.0), True)]
    html = er.trend("light", part)
    check("a part-watched day says how much was watched",
          "10h watched" in html, True)
    check("and is not compared with", "more than" in html
          or "less than" in html, False)
    check("which the page says", "once two whole days" in html, True)
    check("a ledger says how much of it was watched",
          er.totals(er.ledger(cafe, pd.DataFrame([room("Cafe", 6)]), START,
                              END, [START + pd.Timedelta(minutes=m)
                                    for m in range(0, 360, 5)],
                              {"Cafe": 6}, RATES, WINDOW))["watched_h"] < 7,
          True)

    # Who comes when's "empty, with the AC on", across the buildings.
    check("141-C's rooms are 141-C's", er.building({"room": "141-C Cafe",
                                                    "campus": "141"}),
          "141-C")
    check("141's other rooms are its main building",
          er.building({"room": "141 Finance Room", "campus": "141"}),
          "141 main")
    check("140-H is 140-H", er.building({"room": "Marketing",
                                         "campus": "140-H"}), "140-H")
    rooms = pd.DataFrame([dict(room("141-C Cafe", 6), campus="141"),
                          dict(room("HR", 2), campus="140-H")])
    cafe_c = cafe.assign(room="141-C Cafe")
    rows = er.ledger(pd.concat([cafe_c, hr]), rooms, START, END, None,
                     {"141-C Cafe": 6}, RATES, WINDOW)
    b = er.by_building(rows)
    check("buildings in the fixed order", list(b), ["140-H", "141-C"])
    check("each building's waste is its rooms'",
          round(b["141-C"]["waste_kwh"], 2), 1.2)
    two = er.average([rows, [dict(r, waste_rs=0.0, empty_on_h=0.0)
                             for r in rows]])
    check("two days averaged: half the waste",
          round(sum(r["waste_rs"] for r in two), 2),
          round(sum(r["waste_rs"] for r in rows) / 2, 2))
    html = er.empty_page("dark", rows, {"campus": "140-H"}, "Wed 12 Nov")
    check("the empty page lists the room a camera saw empty with its AC on",
          "141-C Cafe" in html, True)
    check("  and the waste on it is the camera-read units' only",
          round(sum(r["waste_rs"] for r in rows), 2),
          round(sum(r["seen_waste_rs"] for r in rows), 2))
    check("a room's link goes to its own campus",
          "campus=141&amp;room=141-C+Cafe" in html, True)
    # The Energy tab at 141 splits its rupees by building too.
    split = er.page("light", "AC today", rows, {"campus": "141"})
    check("the Energy page has a card a building when there are several",
          'class="er-bld"' in split and "141-C" in split and "140-H" in split,
          True)
    alone = er.page("light", "AC today", [r for r in rows
                                          if r["building"] == "140-H"], {})
    check("and none for a single building", 'class="er-bld"' in alone,
          False)
    check("nothing empty, said plainly",
          "No room with a unit sat empty" in er.empty_page(
              "light", [dict(r, empty_on_h=0.0) for r in rows], {}, "x"),
          True)

    # 25 Nov: one room's AC report card, against its usual whole day.
    hours = [[0.0, 0.0] for _ in range(24)]
    for h in range(10, 20):
        hours[h] = [60.0, 0.0]
    for h in (1, 2, 3, 4):
        hours[h] = [40.0, 40.0]
    today = {"room": "Card Room", "floor": "Ground floor", "units": 2,
             "read": 2, "tons": 3.0, "sizes": "1.5 + 1.5", "basis": er.READ,
             "on_h": 14.0, "empty_on_h": 4.0, "kwh": 30.0, "rs": 760.0,
             "waste_rs": 160.0, "over_rs": 0.0, "hourly": hours}
    usual_row = dict(today, rs=600.0, on_h=10.0, empty_on_h=1.0, kwh=22.0,
                     waste_rs=40.0, watched_h=24,
                     hourly=[[25.0, 0.0]] * 24)
    part_row = dict(usual_row, rs=50.0, watched_h=6)
    week = [(pd.Timestamp("2026-11-22"), [usual_row], False),
            (pd.Timestamp("2026-11-23"), [part_row], False),
            (pd.Timestamp("2026-11-24"), [dict(usual_row, rs=999.0)], False),
            (pd.Timestamp("2026-11-25"), [today], True)]
    u = er.room_usual(week, "Card Room", skip="2026-11-24")
    check("a room's usual day: whole days only, not the day itself, not "
          "today", (u["days"], u["rs"]), (1, 600.0))
    card = er.ac_card("light", today, week, so_far=False, day="2026-11-24")
    check("the card: dearer than a usual day, by how much",
          "27% more than a usual day (Rs 600)" in card, True)
    check("  the hours on and with nobody in, against the usual day",
          all(x in card for x in ("AC on", "usual day 10h", "With nobody in",
                                  "29% of the time on", "Could have saved")),
          True)
    check("  and one thing to do: the costliest stretch with nobody in",
          "From <b>1 am to 5 am</b>" in card, True)
    by_now = er.ac_card("light", dict(today, rs=300.0), week, so_far=True,
                        upto_h=12.0, day="2026-11-25")
    check("today so far is held against a usual day by this hour",
          "a usual day by this hour (Rs 300)" in by_now, True)
    calm = er.ac_card("light", dict(today, hourly=[[10.0, 0.0]] * 24,
                                    empty_on_h=0.0, waste_rs=0.0), [],
                      so_far=False)
    check("a room with no waste says so; no usual day yet, said",
          ("No hour with the AC running and nobody in" in calm,
           "no usual day yet" in calm), (True, True))
    check("the card says how it was measured",
          "A camera reads its units" in card and "No camera sees" in
          er.ac_card("light", dict(today, basis=er.ASSUMED, read=0), week),
          True)

    print()
    if FAILURES:
        print("%d failed: %s" % (len(FAILURES), ", ".join(FAILURES)))
        sys.exit(1)
    print("all passed")


if __name__ == "__main__":
    main()
