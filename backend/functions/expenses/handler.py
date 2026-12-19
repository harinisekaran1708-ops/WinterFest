"""Shared expenses, balances and settlement suggestions."""
from decimal import Decimal

from common import splitter, validators as v
from common.access import access, audit, gpk, members, names, repo, require_member
from common.database import Conflict
from common.models import fmt, new_id, now, q
from common.response import ApiError
from common.router import make_handler


def _view(e, nm):
    out = {k: x for k, x in e.items() if k not in ("PK", "SK")}
    out["payer_name"] = nm.get(e["payer_id"], "Former member")
    out["shares_named"] = {u: {"name": nm.get(u, "Former member"), "share": s} for u, s in e["shares"].items()}
    return out


def _build(req, g, existing=None):
    b, gid = req.body, g["id"]
    amount = v.money(b.get("amount"), "amount", maximum=Decimal("10000000"))
    active = {m["user_id"] for m in members(gid, active_only=True)}
    payer = b.get("payer_id")
    parts = b.get("participants")
    if payer not in active:
        raise ApiError(400, "Payer must be an active member of this group")
    if not isinstance(parts, list) or not parts or any(p not in active for p in parts):
        raise ApiError(400, "Participants must be active members of this group")
    mode = v.choice(b.get("split_type", "equal"), ["equal", "custom", "percent"], "split_type")
    shares = splitter.split(amount, parts, mode, b.get("split_values"))
    trip_id = b.get("trip_id") or ""
    if trip_id and not repo().get(gpk(gid), f"TRIP#{trip_id}"):
        raise ApiError(400, "Unknown trip")
    return {"description": v.text(b, "description", max_len=120), "amount": fmt(amount), "payer_id": payer,
            "category": v.choice(b.get("category", "Miscellaneous"), v.EXPENSE_CATEGORIES, "category"),
            "participants": sorted(set(parts)), "split_type": mode, "shares": {u: fmt(s) for u, s in shares.items()},
            "trip_id": trip_id}


def list_expenses(req):
    g, _, _ = access(req, req.params["gid"])
    nm = names(g["id"])
    rows = sorted(repo().query(gpk(g["id"]), "EXP#"), key=lambda e: e["created_at"], reverse=True)
    return {"expenses": [_view(e, nm) for e in rows], "categories": v.EXPENSE_CATEGORIES,
            "total": fmt(sum((q(e["amount"]) for e in rows), Decimal(0)))}


def create(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    data = _build(req, g)
    rid = str(req.body.get("request_id") or "")[:64]
    eid = new_id()
    if rid:  # idempotency key blocks double-submits
        try:
            repo().put({"PK": gpk(g["id"]), "SK": f"EXPKEY#{rid}", "expense_id": eid}, if_absent=True)
        except Conflict:
            prev = repo().get(gpk(g["id"]), f"EXPKEY#{rid}")
            e = repo().get(gpk(g["id"]), f"EXP#{prev['expense_id']}")
            if e:
                return 200, {**_view(e, names(g["id"])), "duplicate": True}
            raise ApiError(409, "Duplicate submission")
    item = {"PK": gpk(g["id"]), "SK": f"EXP#{eid}", "id": eid, "group_id": g["id"], "created_by": m["user_id"],
            "created_at": now(), "updated_at": now(), **data}
    repo().put(item)
    return 201, _view(item, names(g["id"]))


def _editable(req):
    g, role, m = access(req, req.params["gid"])
    e = repo().get(gpk(g["id"]), f"EXP#{req.params['eid']}")
    if not e:
        raise ApiError(404, "Expense not found")
    if role == "participant" and e["created_by"] != req.user["id"]:
        raise ApiError(403, "Only the person who added this expense or an admin can change it")
    return g, role, e


def update(req):
    g, role, e = _editable(req)
    e.update(_build(req, g))
    e["updated_at"] = now()
    repo().put(e)
    audit(g["id"], req.user, "expense.update", {"id": e["id"]}) if role != "participant" else None
    return _view(e, names(g["id"]))


def delete(req):
    g, role, e = _editable(req)
    repo().delete(e["PK"], e["SK"])
    audit(g["id"], req.user, "expense.delete", {"id": e["id"], "amount": e["amount"]})
    return {"deleted": True}


def balances(req):
    g, _, _ = access(req, req.params["gid"])
    nm = names(g["id"])
    bal = splitter.balances(repo().query(gpk(g["id"]), "EXP#"))
    rows = [{"user_id": u, "name": nm.get(u, "Former member"), "paid": fmt(b["paid"]), "owed": fmt(b["owed"]), "net": fmt(b["net"])}
            for u, b in bal.items()]
    return {"balances": sorted(rows, key=lambda r: r["name"])}


def settle(req):
    g, _, _ = access(req, req.params["gid"])
    nm = names(g["id"])
    bal = splitter.balances(repo().query(gpk(g["id"]), "EXP#"))
    sets = splitter.settlements({u: b["net"] for u, b in bal.items()})
    return {"settlements": [{"from_id": s["from"], "from_name": nm.get(s["from"], "?"), "to_id": s["to"],
                             "to_name": nm.get(s["to"], "?"), "amount": fmt(s["amount"])} for s in sets]}


ROUTES = [
    ("GET", "/groups/{gid}/expenses", list_expenses), ("POST", "/groups/{gid}/expenses", create),
    ("PUT", "/groups/{gid}/expenses/{eid}", update), ("DELETE", "/groups/{gid}/expenses/{eid}", delete),
    ("GET", "/groups/{gid}/balances", balances), ("GET", "/groups/{gid}/settlements", settle),
]
handler = make_handler(ROUTES)
