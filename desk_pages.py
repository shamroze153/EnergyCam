"""The pages where a person puts names to desks and faces: the sightings to
check, a desk's pictures with the directory beside it, the seats named by
face, every desk's day. Laptop only: they show camera pictures, which the
hosted page never has. Taken out of rooms_dashboard.py on 23 Dec, unchanged."""
import os

import pandas as pd
import streamlit as st

import overview
from room_facts import PKT, _to_5min, stretch
import let_pass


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


NAMING_ALL = "All rooms"            # desks_data.ALL_ROOMS
NAMING_TODO = "Not named yet"
NAMING_EVERY = "Every desk"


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
        let_pass.note()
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
                st.caption("**%s** · %s · %s · %s ch%s%s · %s (by %s) · "
                           "%s faces"
                           % (r["name"], r["employee_id"],
                              r.get("designation", ""), r["recorder"],
                              r["channel"], room and " · " + room, r["score"],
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
