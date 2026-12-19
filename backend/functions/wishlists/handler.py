"""Private wishlists. Visible only to the owner and to their finalized Secret Santa."""
from decimal import Decimal

from common import validators as v
from common.access import access, effective_budget, gpk, recipient_of, repo, require_member
from common.models import D, fmt, new_id, now
from common.response import ApiError
from common.router import make_handler

PRIORITIES = ["high", "medium", "low"]
CATEGORIES = ["Stationery", "Gadgets", "Fashion", "Food", "Books", "Home", "Beauty", "Other"]
HIDDEN = ("PK", "SK")


def _view(item, budget):
    out = {k: x for k, x in item.items() if k not in HIDDEN}
    out["within_budget"] = budget is None or D(item["price"]) <= D(budget)
    return out


def _parse(body, existing=None):
    ex = existing or {}
    price = v.money(body.get("price", ex.get("price")), "price", minimum=Decimal("0"), maximum=Decimal("1000000"))
    return {
        "name": v.text(body, "name", max_len=100) if "name" in body or not ex else ex["name"],
        "description": v.text(body, "description", required=False, max_len=400, default=ex.get("description", "")),
        "image_url": v.url(body.get("image_url", ex.get("image_url")), "image_url"),
        "product_url": v.url(body.get("product_url", ex.get("product_url")), "product_url"),
        "price": fmt(price),
        "category": v.choice(body.get("category", ex.get("category", "Other")), CATEGORIES, "category"),
        "priority": v.choice(body.get("priority", ex.get("priority", "medium")), PRIORITIES, "priority"),
        "purchased": bool(body.get("purchased", ex.get("purchased", False))),
    }


def list_mine(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    budget = effective_budget(g, m)
    items = sorted(repo().query(gpk(g["id"]), f"WISH#{m['user_id']}#"), key=lambda i: i["created_at"])
    return {"budget": budget, "categories": CATEGORIES, "items": [_view(i, budget) for i in items]}


def add(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    iid = new_id()
    item = {"PK": gpk(g["id"]), "SK": f"WISH#{m['user_id']}#{iid}", "id": iid, "owner_id": m["user_id"], "created_at": now(), **_parse(req.body)}
    repo().put(item)
    view = _view(item, effective_budget(g, m))
    if not view["within_budget"]:
        view["warning"] = "This item costs more than your gift budget."
    return 201, view


def _own(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    item = repo().get(gpk(g["id"]), f"WISH#{m['user_id']}#{req.params['iid']}")
    if not item:
        raise ApiError(404, "Wishlist item not found")  # also covers other people's items
    return g, m, item


def update(req):
    g, m, item = _own(req)
    item.update(_parse(req.body, item))
    repo().put(item)
    return _view(item, effective_budget(g, m))


def delete(req):
    g, m, item = _own(req)
    repo().delete(item["PK"], item["SK"])
    return {"deleted": True}


def recipient_list(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    rid = recipient_of(g["id"], m["user_id"]) if g["ss_status"] == "finalized" else None
    if not rid:
        raise ApiError(404, "You have no Secret Santa recipient yet")
    rec = repo().get(gpk(g["id"]), f"MEMBER#{rid}")
    budget = effective_budget(g, rec)
    items = sorted(repo().query(gpk(g["id"]), f"WISH#{rid}#"), key=lambda i: i["created_at"])
    return {"recipient_name": rec["name"], "budget": budget, "items": [_view(i, budget) for i in items]}


ROUTES = [
    ("GET", "/groups/{gid}/wishlist", list_mine), ("POST", "/groups/{gid}/wishlist", add),
    ("GET", "/groups/{gid}/wishlist/recipient", recipient_list),
    ("PUT", "/groups/{gid}/wishlist/{iid}", update), ("DELETE", "/groups/{gid}/wishlist/{iid}", delete),
]
handler = make_handler(ROUTES)
