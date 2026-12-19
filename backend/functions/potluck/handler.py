"""Winter potluck planner."""
import re

from common import validators as v
from common.access import access, gpk, names, repo, require_member
from common.models import new_id, now
from common.response import ApiError
from common.router import make_handler

CATEGORIES = ["Starter", "Main", "Side", "Dessert", "Drink", "Snack", "Other"]
STATUSES = ["planned", "confirmed", "brought"]


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _view(p, nm):
    out = {k: x for k, x in p.items() if k not in ("PK", "SK")}
    out["contributor_name"] = nm.get(p["user_id"], "Former member")
    return out


def _parse(b, ex=None):
    ex = ex or {}
    return {"dish": v.text(b, "dish", max_len=80) if "dish" in b or not ex else ex["dish"],
            "description": v.text(b, "description", required=False, max_len=300, default=ex.get("description", "")),
            "category": v.choice(b.get("category", ex.get("category", "Main")), CATEGORIES, "category"),
            "diet_tags": v.diet_list(b.get("diet_tags", ex.get("diet_tags", []))),
            "custom_diet": v.text(b, "custom_diet", required=False, max_len=120, default=ex.get("custom_diet", "")),
            "allergens": v.text(b, "allergens", required=False, max_len=120, default=ex.get("allergens", "")),
            "servings": v.integer(b.get("servings", ex.get("servings")), "servings", 1, 500, default=4),
            "status": v.choice(b.get("status", ex.get("status", "planned")), STATUSES, "status"),
            "event_id": b.get("event_id", ex.get("event_id", "")) or ""}


def list_items(req):
    g, _, _ = access(req, req.params["gid"])
    nm = names(g["id"])
    rows = sorted(repo().query(gpk(g["id"]), "POT#"), key=lambda p: p["created_at"])
    return {"items": [_view(p, nm) for p in rows], "categories": CATEGORIES, "diets": v.DIETS}


def add(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    data = _parse(req.body)
    if data["event_id"] and not repo().get(gpk(g["id"]), f"EVENT#{data['event_id']}"):
        raise ApiError(400, "Unknown event")
    if not req.body.get("force"):
        for p in repo().query(gpk(g["id"]), "POT#"):
            if _norm(p["dish"]) == _norm(data["dish"]):
                raise ApiError(409, f"'{p['dish']}' is already on the list. Pick another dish or confirm to add it anyway.")
    pid = new_id()
    item = {"PK": gpk(g["id"]), "SK": f"POT#{pid}", "id": pid, "user_id": m["user_id"], "created_at": now(), **data}
    repo().put(item)
    return 201, _view(item, names(g["id"]))


def _owned(req):
    g, role, m = access(req, req.params["gid"])
    p = repo().get(gpk(g["id"]), f"POT#{req.params['pid']}")
    if not p:
        raise ApiError(404, "Dish not found")
    if role == "participant" and p["user_id"] != req.user["id"]:
        raise ApiError(403, "You can only change your own dishes")
    return g, p


def update(req):
    g, p = _owned(req)
    p.update(_parse(req.body, p))
    repo().put(p)
    return _view(p, names(g["id"]))


def delete(req):
    g, p = _owned(req)
    repo().delete(p["PK"], p["SK"])
    return {"deleted": True}


ROUTES = [("GET", "/groups/{gid}/potluck", list_items), ("POST", "/groups/{gid}/potluck", add),
          ("PUT", "/groups/{gid}/potluck/{pid}", update), ("DELETE", "/groups/{gid}/potluck/{pid}", delete)]
handler = make_handler(ROUTES)
