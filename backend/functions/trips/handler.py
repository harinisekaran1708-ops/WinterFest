"""New Year trip planner: plans, destination voting, joining, trip spend."""
from decimal import Decimal

from common import validators as v
from common.access import access, audit, gpk, names, repo, require_member
from common.models import fmt, new_id, now, q
from common.response import ApiError
from common.router import make_handler


def _dests(raw):
    if not isinstance(raw, list) or not raw or len(raw) > 10:
        raise ApiError(400, "Add 1-10 destination options")
    out = []
    for d in raw:
        out.append({"name": v.text(d if isinstance(d, dict) else {}, "name", max_len=80),
                    "est_cost": fmt(v.money((d or {}).get("est_cost", "0"), "est_cost", minimum=Decimal("0")))})
    return out


def _parse(b, ex=None):
    ex = ex or {}
    start = v.iso_date(b.get("start_date", ex.get("start_date")), "start_date", True)
    end = v.iso_date(b.get("end_date", ex.get("end_date")), "end_date", True)
    if end < start:
        raise ApiError(400, "End date cannot be before the start date")
    itin = b.get("itinerary", ex.get("itinerary", []))
    if not isinstance(itin, list) or len(itin) > 30 or any(not isinstance(x, str) or len(x) > 200 for x in itin):
        raise ApiError(400, "Itinerary must be a list of short lines")
    return {"name": v.text(b, "name", max_len=80) if "name" in b or not ex else ex["name"],
            "destinations": _dests(b.get("destinations", ex.get("destinations"))), "start_date": start, "end_date": end,
            "budget": fmt(v.money(b.get("budget", ex.get("budget", "0")), "budget", minimum=Decimal("0"))),
            "transport": v.text(b, "transport", required=False, max_len=200, default=ex.get("transport", "")),
            "accommodation": v.text(b, "accommodation", required=False, max_len=200, default=ex.get("accommodation", "")),
            "itinerary": [x.strip() for x in itin if x.strip()]}


def _view(t, g, uid, nm, votes, expenses):
    tally = [0] * len(t["destinations"])
    mine = None
    for vt in votes:
        if vt["trip_id"] == t["id"]:
            tally[vt["choice"]] += 1
            if vt["user_id"] == uid:
                mine = vt["choice"]
    spent = sum((q(e["amount"]) for e in expenses if e.get("trip_id") == t["id"]), Decimal(0))
    out = {k: x for k, x in t.items() if k not in ("PK", "SK")}
    out.update({"tally": tally, "my_vote": mine, "spent": fmt(spent), "remaining": fmt(q(t["budget"]) - spent),
                "participant_names": [nm.get(u, "?") for u in t["participants"]], "joined": uid in t["participants"]})
    return out


def list_trips(req):
    g, _, _ = access(req, req.params["gid"])
    r = repo()
    votes, exps, nm = r.query(gpk(g["id"]), "VOTE#"), r.query(gpk(g["id"]), "EXP#"), names(g["id"])
    rows = sorted(r.query(gpk(g["id"]), "TRIP#"), key=lambda t: t["start_date"])
    return {"trips": [_view(t, g, req.user["id"], nm, votes, exps) for t in rows]}


def create(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    tid = new_id()
    item = {"PK": gpk(g["id"]), "SK": f"TRIP#{tid}", "id": tid, "participants": [], "created_at": now(), **_parse(req.body)}
    repo().put(item)
    audit(g["id"], req.user, "trip.create", {"name": item["name"]})
    return 201, _view(item, g, req.user["id"], names(g["id"]), [], [])


def _trip(req, admin=False):
    g, role, m = access(req, req.params["gid"], admin=admin)
    t = repo().get(gpk(g["id"]), f"TRIP#{req.params['tid']}")
    if not t:
        raise ApiError(404, "Trip not found")
    return g, m, t


def update(req):
    g, _, t = _trip(req, admin=True)
    t.update(_parse(req.body, t))
    repo().put(t)
    for vt in repo().query(gpk(g["id"]), f"VOTE#{t['id']}#"):  # destinations may have changed
        if vt["choice"] >= len(t["destinations"]):
            repo().delete(vt["PK"], vt["SK"])
    r = repo()
    return _view(t, g, req.user["id"], names(g["id"]), r.query(gpk(g["id"]), "VOTE#"), r.query(gpk(g["id"]), "EXP#"))


def delete(req):
    g, _, t = _trip(req, admin=True)
    repo().delete(t["PK"], t["SK"])
    for vt in repo().query(gpk(g["id"]), f"VOTE#{t['id']}#"):
        repo().delete(vt["PK"], vt["SK"])
    return {"deleted": True}


def vote(req):
    g, m, t = _trip(req)
    require_member(m)
    c = v.integer(req.body.get("choice"), "choice", 0, len(t["destinations"]) - 1)
    repo().put({"PK": gpk(g["id"]), "SK": f"VOTE#{t['id']}#{m['user_id']}", "trip_id": t["id"], "user_id": m["user_id"], "choice": c})
    return {"my_vote": c}


def join(req):
    g, m, t = _trip(req)
    require_member(m)
    parts = set(t["participants"])
    parts.add(m["user_id"]) if req.body.get("join", True) else parts.discard(m["user_id"])
    repo().set_attrs(t["PK"], t["SK"], {"participants": sorted(parts)})
    return {"joined": m["user_id"] in parts}


ROUTES = [("GET", "/groups/{gid}/trips", list_trips), ("POST", "/groups/{gid}/trips", create),
          ("PUT", "/groups/{gid}/trips/{tid}", update), ("DELETE", "/groups/{gid}/trips/{tid}", delete),
          ("POST", "/groups/{gid}/trips/{tid}/vote", vote), ("POST", "/groups/{gid}/trips/{tid}/join", join)]
handler = make_handler(ROUTES)
