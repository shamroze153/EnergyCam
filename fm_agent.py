"""The facility agent (Dubai "Business AI Agent" build, 10 Dec 2026;
funding plan 15): detect -> explain -> draft a work order -> a PERSON
approves -> verify on the next passes -> every step in an audit trail.

Pure logic over what the page already works out (facility_manager's issues,
the rooms' latest state, the AC ledger's episodes) and the issue register.
The model sees TEXT ONLY: an issue's evidence lines, a room's name, counts,
AC state, minutes, rupees. Never a picture, a person's name, a desk or any
Presence figure ("workplace" issues are not the agent's).

What the agent may do -- the tools below, nothing else:
  get_issue, room_state, room_history   read
  draft_work_order                      a DRAFT (status "reviewed")
  request_approval                      marks it waiting for a person
  check_verification                    reads the latest pass
It can never approve, assign, resolve, or touch a recorder, an AC or a BMS:
`approve` / `reject` are for a named person and refuse the agent.

The model is any callable `model(system, messages, tools) -> reply` (a
dict: {"stop": "tool_use"|"end_turn", "content": [blocks as dicts],
"model": id}); tests pass a fake one. `claude_model()` is the real one,
only when FM_AGENT=on and the Anthropic key is in .env. Without a model,
or when it fails, the rules' own recommendation is drafted and labelled
"rules only".
"""
import datetime as _dt
import json
import os

import issue_register as ir

MAX_STEPS = 8            # model turns per run
AGENT_KEEP = 300         # audit steps kept per issue
ALLOWED_CATEGORIES = ("monitoring", "energy", "operations", "data")
PRIORITIES = ("critical", "high", "medium", "low")
AGENT = "agent"

SYSTEM = (
    "You are the facility agent of an office building. You look at one "
    "issue that the building's rules found (cameras that read whether a "
    "room is empty and whether its air conditioner runs, and the meters). "
    "Use the tools to read the issue, the room's latest state and its "
    "history, then draft ONE work order for the facilities team: a short "
    "title, 2-5 concrete steps, a priority and the owner. Ground every "
    "statement in the evidence lines; if something is not measured, say "
    "so. Never claim savings that are not in the evidence. You cannot "
    "approve or carry out work: after drafting, call request_approval and "
    "stop with a 3-5 sentence explanation for the supervisor: what was "
    "seen, what it costs (only figures in the evidence), what you propose.")

TOOLS = [
    {"name": "get_issue",
     "description": "The issue: title, why, the rules' action, owner, "
                    "severity, approval level, rupees a month at stake, "
                    "and its evidence lines tagged by source.",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {"key": {"type": "string"}},
                      "required": []}},
    {"name": "room_state",
     "description": "A room's latest pass: people counted, AC units seen "
                    "running, minutes since the state changed, when read.",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {"room": {"type": "string"}},
                      "required": ["room"]}},
    {"name": "room_history",
     "description": "A room's recent episodes of an AC seen running while "
                    "the room was empty: start, minutes, how it ended.",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {"room": {"type": "string"},
                                     "days": {"type": "integer"}},
                      "required": ["room"]}},
    {"name": "draft_work_order",
     "description": "Draft the work order (kept as a draft for a person to "
                    "approve; nothing is sent or done).",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {
                          "key": {"type": "string"},
                          "title": {"type": "string"},
                          "steps": {"type": "array",
                                    "items": {"type": "string"}},
                          "priority": {"type": "string", "enum":
                                       list(PRIORITIES)},
                          "owner": {"type": "string"},
                          "safety": {"type": "string"}},
                      "required": ["title", "steps", "priority",
                                   "owner"]}},
    {"name": "request_approval",
     "description": "Mark the drafted work order as waiting for the "
                    "supervisor's approval.",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {"key": {"type": "string"}},
                      "required": []}},
    {"name": "check_verification",
     "description": "After the work: does the latest pass show the issue "
                    "gone (the AC off, or people in the room)?",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {"key": {"type": "string"}},
                      "required": []}},
]
TOOL_NAMES = tuple(t["name"] for t in TOOLS)


def _now():
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def _short(v, n=400):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False,
                                                default=str)
    return s if len(s) <= n else s[:n] + "..."


def audit(reg, key, actor, tool, inputs, result, model=None, at=None):
    """One step of the trail on the issue's register entry: time, actor
    (agent / a person / system), tool, inputs, result, model id."""
    e = reg["issues"][key]
    e.setdefault("agent", []).append({
        "at": at or _now(), "actor": actor, "tool": tool,
        "input": _short(inputs), "result": _short(result),
        "model": model})
    e["agent"] = e["agent"][-AGENT_KEEP:]


# ---- the context the tools read (built by the page from what it has) ----

def context(issues, reg, rooms=None, history=None, now=None):
    """issues: facility_manager issues (list); rooms: {room: {people,
    ac_on, minutes, at}}; history: {room: [{start, minutes, ended}]}.
    Only the agent's categories are kept."""
    keep = {i["key"]: i for i in issues
            if i.get("category") in ALLOWED_CATEGORIES}
    return {"issues": keep, "reg": reg, "rooms": rooms or {},
            "history": history or {}, "now": now or _now()}


def _room_of(ctx, key):
    i = ctx["issues"].get(key) or {}
    return (i.get("where") or {}).get("room") or \
        (ctx["reg"]["issues"].get(key) or {}).get("room")


# ---- the tools ----

def t_get_issue(ctx, key):
    i = ctx["issues"].get(key)
    if i is None:
        return {"error": "no such issue for the agent: %s" % key}
    return {"key": key, "title": i["title"], "why": i.get("why"),
            "rules_action": i.get("action"), "owner": i.get("owner"),
            "severity": i["severity"], "category": i["category"],
            "approval_level": ir.level(i), "rs_month": i.get("rs_month"),
            "room": (i.get("where") or {}).get("room"),
            "confidence": list(i.get("confidence") or []),
            "evidence": ["[%s] %s: %s" % (e.get("source"), e.get("label"),
                                          e.get("value"))
                         for e in i.get("evidence") or []]}


def t_room_state(ctx, room):
    s = ctx["rooms"].get(room)
    if s is None:
        return {"room": room, "state": "not read by a camera"}
    return {"room": room, "people": s.get("people"),
            "ac_on": s.get("ac_on"), "minutes": s.get("minutes"),
            "at": str(s.get("at") or "")}


def t_room_history(ctx, room, days=7):
    eps = list(ctx["history"].get(room) or [])
    days = max(1, min(int(days or 7), 31))
    return {"room": room, "days": days, "episodes": eps[-20:],
            "count": len(eps)}


def t_draft_work_order(ctx, key, title, steps, priority, owner,
                       safety=""):
    reg = ctx["reg"]
    if key not in ctx["issues"] or key not in reg["issues"]:
        return {"error": "no such issue in the register: %s" % key}
    e = reg["issues"][key]
    if e.get("status") not in ("open", "reviewed"):
        return {"error": "the issue is %s: a person has it now"
                % e.get("status")}
    steps = [str(s).strip()[:200] for s in steps if str(s).strip()][:6]
    if not steps or priority not in PRIORITIES:
        return {"error": "a draft needs steps and a known priority"}
    e["draft"] = {"title": str(title).strip()[:120], "steps": steps,
                  "priority": priority, "owner": str(owner).strip()[:80],
                  "safety": str(safety or "").strip()[:200],
                  "by": AGENT, "at": ctx["now"],
                  "basis": ctx.get("basis", "model")}
    rules = e["draft"]["basis"] == "rules only"
    ir.set_status(reg, key, "reviewed", note="draft work order (%s): %s" % (
        "rules only" if rules else "agent", e["draft"]["title"]),
        by="system" if rules else AGENT, at=ctx["now"])
    return {"drafted": True, "status": "reviewed",
            "approval_level": ir.level(e)}


def t_request_approval(ctx, key):
    e = ctx["reg"]["issues"].get(key)
    if not e or not e.get("draft"):
        return {"error": "draft the work order first"}
    e["draft"]["awaiting"] = ctx["now"]
    return {"waiting_for": "the supervisor", "level": ir.level(e)}


def t_check_verification(ctx, key):
    room = _room_of(ctx, key)
    s = ctx["rooms"].get(room) if room else None
    if s is None:
        return {"held": None, "why": "the room was not read by a camera"}
    ac, people = s.get("ac_on") or 0, s.get("people") or 0
    if ac == 0:
        return {"held": True, "why": "AC seen off at %s" % s.get("at")}
    if people > 0:
        return {"held": True, "why": "%d people in the room at %s"
                % (people, s.get("at"))}
    return {"held": False, "why": "AC still seen running in the empty "
            "room at %s, %s min" % (s.get("at"), s.get("minutes"))}


IMPL = {"get_issue": t_get_issue, "room_state": t_room_state,
        "room_history": t_room_history,
        "draft_work_order": t_draft_work_order,
        "request_approval": t_request_approval,
        "check_verification": t_check_verification}


def valid(name, inp):
    """The input against the tool's schema: an error string, or None."""
    spec = next((t for t in TOOLS if t["name"] == name), None)
    if spec is None:
        return "tool not allowed: %s" % name
    if not isinstance(inp, dict):
        return "input is not an object"
    sch = spec["input_schema"]
    for k in sch["required"]:
        if k not in inp:
            return "missing %s" % k
    for k, v in inp.items():
        p = sch["properties"].get(k)
        if p is None:
            return "unknown field %s" % k
        want = {"string": str, "integer": int, "array": list}[p["type"]]
        if not isinstance(v, want) or (want is int and isinstance(v, bool)):
            return "%s should be %s" % (k, p["type"])
        if "enum" in p and v not in p["enum"]:
            return "%s must be one of %s" % (k, ", ".join(p["enum"]))
    return None


def call_tool(ctx, key, name, inp, model=None):
    """Run one tool the model asked for, logged. Returns (result, is_error).
    A tool asked about another issue than the one being worked on is
    refused: one run, one issue."""
    spec = next((t for t in TOOLS if t["name"] == name), None)
    if spec and isinstance(inp, dict):
        props = spec["input_schema"]["properties"]
        # a small model names fields loosely (issue_key, id): the run's
        # issue is filled in, other unknown fields are left out
        given = inp.get("key")
        inp = {k: v for k, v in inp.items() if k in props}
        if "key" in props:
            inp["key"] = key if given is None else given
    err = valid(name, inp)
    if err is None and "key" in inp and inp["key"] != key:
        err = "this run is about %s only" % key
    if err:
        res, bad = {"error": err}, True
    else:
        try:
            res = IMPL[name](ctx, **inp)
        except Exception as x:       # a tool's fault is the model's answer
            res = {"error": "%s: %s" % (type(x).__name__, x)}
        bad = "error" in res
    audit(ctx["reg"], key, AGENT, name, inp, res, model=model,
          at=ctx["now"])
    return res, bad


# ---- the run ----

def rules_only(ctx, key, why="no model"):
    """The rules' own recommendation as the draft, labelled."""
    i = ctx["issues"][key]
    ctx = dict(ctx, basis="rules only")
    res = t_draft_work_order(ctx, key, i["title"], [i.get("action") or
                                                    "Inspect"],
                             i["severity"] if i["severity"] in PRIORITIES
                             else "medium", i.get("owner") or "Facilities")
    audit(ctx["reg"], key, "system", "draft_work_order (rules only)",
          {"why": why}, res, at=ctx["now"])
    if not res.get("error"):
        t_request_approval(ctx, key)
    return {"basis": "rules only", "why": why, "result": res,
            "explanation": i.get("why") or ""}


def run(ctx, key, model=None, max_steps=MAX_STEPS):
    """The agent on one issue. Returns {basis, explanation, steps,
    drafted}. The register in ctx is changed (the caller saves it)."""
    if key not in ctx["issues"]:
        return {"basis": "refused", "explanation":
                "not an issue the agent may work on", "steps": 0,
                "drafted": False}
    if model is None:
        out = rules_only(ctx, key)
        out.update(steps=0, drafted=not out["result"].get("error"))
        return out
    facts = t_get_issue(ctx, key)
    messages = [{"role": "user", "content":
                 "Work on this issue now (key %s). What the rules found:\n%s"
                 "\nRead the room's state and history, then call "
                 "draft_work_order, then request_approval, then explain."
                 % (key, json.dumps(facts, ensure_ascii=False,
                                    default=str))}]
    text, mid = "", None
    for step in range(max_steps):
        try:
            reply = model(SYSTEM, messages, TOOLS)
        except Exception as x:
            out = rules_only(ctx, key, why="model failed: %s"
                             % type(x).__name__)
            out.update(steps=step, drafted=not out["result"].get("error"))
            return out
        mid = reply.get("model")
        blocks = reply.get("content") or []
        text = " ".join(b.get("text", "") for b in blocks
                        if b.get("type") == "text").strip() or text
        if reply.get("stop") != "tool_use":
            break
        messages.append({"role": "assistant", "content": blocks})
        results = []
        for b in blocks:
            if b.get("type") != "tool_use":
                continue
            res, bad = call_tool(ctx, key, b["name"], b.get("input"),
                                 model=mid)
            r = {"type": "tool_result", "tool_use_id": b["id"],
                 "content": json.dumps(res, ensure_ascii=False,
                                       default=str)}
            if bad:
                r["is_error"] = True
            results.append(r)
        messages.append({"role": "user", "content": results})
    else:
        audit(ctx["reg"], key, "system", "stop", {}, "step limit reached",
              model=mid, at=ctx["now"])
    e = ctx["reg"]["issues"][key]
    drafted = bool(e.get("draft")) and e["draft"].get("by") == AGENT
    if drafted and not e["draft"].get("awaiting"):   # the model forgot
        res = t_request_approval(ctx, key)
        audit(ctx["reg"], key, "system", "request_approval", {}, res,
              at=ctx["now"])
    if text:
        if drafted:
            e["draft"]["explanation"] = text[:2000]
        audit(ctx["reg"], key, AGENT, "explain", {}, text, model=mid,
              at=ctx["now"])
    return {"basis": "model", "model": mid, "explanation": text,
            "steps": step + 1, "drafted": drafted}


# ---- the person's part ----

def _person(by):
    by = str(by or "").strip()
    if not by or by.lower() in (AGENT, "system"):
        raise ValueError("only a named person may decide")
    return by[:80]


def approve(reg, key, by, assignee, note="", at=None):
    """A named person approves the draft and assigns the work order."""
    by, at = _person(by), at or _now()
    e = reg["issues"][key]
    if not e.get("draft"):
        raise ValueError("nothing drafted to approve")
    ir.set_status(reg, key, "approved", note=note or "draft approved",
                  by=by, at=at)
    ir.set_status(reg, key, "assigned", note=e["draft"]["title"],
                  assignee=assignee, by=by, at=at)
    audit(reg, key, by, "approve", {"assignee": assignee}, e.get("wo"),
          at=at)
    return e


def reject(reg, key, by, note="", at=None):
    """A named person sends the draft back: the issue opens again."""
    by, at = _person(by), at or _now()
    e = reg["issues"][key]
    e.pop("draft", None)
    ir.set_status(reg, key, "open", note=note or "draft rejected", by=by,
                  at=at)
    audit(reg, key, by, "reject", {"note": note}, "open", at=at)
    return e


def verify_now(ctx, key):
    """The quick verify: an assigned or resolved work order whose room the
    latest pass shows fixed is marked resolved (by the system, logged);
    still not fixed after the due date -> escalate in the trail."""
    reg = ctx["reg"]
    e = reg["issues"].get(key)
    if not e or e.get("status") not in ("assigned", "resolved"):
        return None
    res = t_check_verification(ctx, key)
    audit(reg, key, "system", "check_verification", {}, res,
          at=ctx["now"])
    if res["held"] and e["status"] == "assigned":
        ir.set_status(reg, key, "resolved", note="latest pass: "
                      + res["why"], assignee=e.get("assignee", ""),
                      by="system", at=ctx["now"])
    elif res["held"] is False and ir.overdue(e, ctx["now"][:10]):
        audit(reg, key, "system", "escalate", {}, "past due, still seen",
              at=ctx["now"])
    return res


def timeline(reg, key):
    """The trail for the page: the register's status log and the agent's
    steps, in time order."""
    e = (reg or {}).get("issues", {}).get(key) or {}
    rows = [{"at": s["at"], "actor": s["by"], "what": "%s -> %s" % (
        s["from"], s["to"]), "detail": s.get("note", "")}
        for s in e.get("log", [])]
    rows += [{"at": s["at"], "actor": s["actor"], "what": s["tool"],
              "detail": s["result"], "model": s.get("model")}
             for s in e.get("agent", [])]
    return sorted(rows, key=lambda r: r["at"])


# ---- the laptop's own model (Ollama; free, nothing leaves the laptop) ----

OLLAMA = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
LOCAL_MODEL = os.getenv("FM_AGENT_LOCAL_MODEL", "qwen2.5:3b")


def _ollama(path, body=None, timeout=5):
    import urllib.request
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(OLLAMA + path, data=data, headers={
        "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def to_ollama(system, messages, tools):
    """Our messages (Anthropic-shaped dicts) as an Ollama /api/chat body."""
    out = [{"role": "system", "content": system}]
    for m in messages:
        c = m["content"]
        if isinstance(c, str):
            out.append({"role": m["role"], "content": c})
        elif m["role"] == "assistant":
            out.append({"role": "assistant", "content": " ".join(
                b.get("text", "") for b in c if b.get("type") == "text"),
                "tool_calls": [{"function": {"name": b["name"],
                                             "arguments": b.get("input")}}
                               for b in c if b.get("type") == "tool_use"]})
        else:
            out += [{"role": "tool", "content": b["content"]}
                    for b in c if b.get("type") == "tool_result"]
    return {"model": LOCAL_MODEL, "messages": out, "stream": False,
            "options": {"temperature": 0},
            "tools": [{"type": "function", "function": {
                "name": t["name"], "description": t["description"],
                "parameters": t["input_schema"]}} for t in tools]}


def from_ollama(reply, n=0):
    """An Ollama reply as our reply dict."""
    msg = reply.get("message") or {}
    blocks = [{"type": "text", "text": msg["content"]}] \
        if (msg.get("content") or "").strip() else []
    for k, tc in enumerate(msg.get("tool_calls") or []):
        f = tc.get("function") or {}
        args = f.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = {"_raw": args}
        blocks.append({"type": "tool_use", "id": "call_%d_%d" % (n, k),
                       "name": f.get("name"), "input": args})
    return {"stop": "tool_use" if any(b["type"] == "tool_use"
                                      for b in blocks) else "end_turn",
            "content": blocks, "model": "local:" + LOCAL_MODEL}


def local_model(timeout=240):
    """The laptop's Ollama as a model callable, or None when it is not
    running or lacks the model (the hosted page has no Ollama)."""
    try:
        tags = _ollama("/api/tags", timeout=2)
        if not any(m.get("name") == LOCAL_MODEL
                   for m in tags.get("models", [])):
            return None
    except Exception:                                       # noqa: BLE001
        return None
    turn = [0]

    def call(system, messages, tools):
        turn[0] += 1
        return from_ollama(_ollama("/api/chat", to_ollama(
            system, messages, tools), timeout=timeout), turn[0])
    call.label = "%s on this laptop (free, nothing leaves it)" % LOCAL_MODEL
    return call


def pick_model():
    """Claude when FM_AGENT=on and its key is set; else the laptop's own
    model unless FM_AGENT=off; else None (rules only)."""
    if os.environ.get("FM_AGENT", "").strip().lower() == "off":
        return None
    if enabled() and os.environ.get("ANTHROPIC_API_KEY"):
        m = claude_model()
        if m:
            return m
    return local_model()


# ---- Claude (only with FM_AGENT=on) ----

def enabled():
    return os.environ.get("FM_AGENT", "").strip().lower() == "on"


def claude_model(model_id=None):
    """A model callable on the Anthropic API, or None when FM_AGENT is not
    on or the SDK / key is missing. The key comes from the environment
    (.env); it is never printed or logged."""
    if not enabled():
        return None
    try:
        import anthropic
    except ImportError:
        return None
    client = anthropic.Anthropic()
    mid = model_id or os.environ.get("FM_AGENT_MODEL", "claude-opus-5-5")

    def call(system, messages, tools):
        r = client.messages.create(
            model=mid, max_tokens=16000, system=system, tools=tools,
            output_config={"effort": "medium"}, messages=messages)
        if r.stop_reason == "refusal":
            raise RuntimeError("refused")
        content = []
        for b in r.content:
            if b.type == "text":
                content.append({"type": "text", "text": b.text})
            elif b.type == "tool_use":
                content.append({"type": "tool_use", "id": b.id,
                                "name": b.name, "input": b.input})
            else:                    # thinking blocks go back unchanged
                content.append(b.to_dict())
        return {"stop": r.stop_reason, "content": content, "model": r.model}
    call.label = "Claude (%s)" % mid
    return call
