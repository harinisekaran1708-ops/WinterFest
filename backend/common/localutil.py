"""Helpers for local mode: merged routes, in-process calls, demo seed data."""
import importlib
import json

from . import auth, database
from .models import now
from .router import make_handler

DOMAINS = ["users", "groups", "secret_santa", "wishlists", "expenses", "payments", "potluck", "trips", "notifications"]


def all_routes():
    routes = []
    for d in DOMAINS:
        routes += importlib.import_module(f"functions.{d}.handler").ROUTES
    return routes


_handler = None


def call(user_id, method, path, body=None, query=None):
    """Call the API in-process as `user_id` (used by tests and the seed script)."""
    global _handler
    if _handler is None:
        _handler = make_handler(all_routes())
    event = {"httpMethod": method, "path": path, "body": json.dumps(body) if body is not None else None,
             "headers": {"Authorization": f"Bearer {auth.make_token(user_id)}"} if user_id else {},
             "queryStringParameters": query}
    res = _handler(event)
    ctype = res["headers"].get("Content-Type", "")
    data = json.loads(res["body"]) if res["body"] and ctype.startswith("application/json") else res["body"]
    return res["statusCode"], data


DEMO_PASSWORD = "Winter@2026"
DEMO_USERS = [
    ("admin", "Winter Admin", "admin@winterfest.local", "super_admin"),
    ("harini", "Harini", "harini@winterfest.local", "user"),
    ("ananya", "Ananya", "ananya@winterfest.local", "user"),
    ("daksha", "Daksha", "daksha@winterfest.local", "user"),
    ("vithula", "Vithula", "vithula@winterfest.local", "user"),
]


def create_user(key, name, email, role="user", password=DEMO_PASSWORD):
    r = database.get_repo()
    uid = f"u-{key}"
    r.put({"PK": f"USER#{uid}", "SK": "PROFILE", "id": uid, "email": email, "name": name, "diet": [], "diet_notes": "",
           "active": True, "global_role": role, "password_hash": auth.hash_password(password), "created_at": now()})
    r.put({"PK": f"EMAIL#{email}", "SK": "USER", "user_id": uid})
    return uid


def seed():
    """Idempotent demo data. Local mode only."""
    r = database.get_repo()
    if r.get("EMAIL#admin@winterfest.local", "USER"):
        return False
    ids = {k: create_user(k, n, e, role) for k, n, e, role in DEMO_USERS}
    _, g = call(ids["admin"], "POST", "/groups", {"name": "Hostel Block C - Winter 2026", "description": "Secret Santa, potluck and the New Year trip.",
                                                  "default_budget": "500", "max_budget": "2000", "admin_email": "harini@winterfest.local"})
    gid = g["id"]
    for k in ("ananya", "daksha", "vithula"):
        call(ids["admin"], "POST", f"/groups/{gid}/members", {"email": f"{k}@winterfest.local"})
    for k, b in (("harini", "300"), ("ananya", "500"), ("daksha", "700")):
        call(ids[k], "PUT", f"/groups/{gid}/me/budget", {"budget": b})
    call(ids["jeevasri"], "POST", f"/groups/{gid}/wishlist", {"name": "Water bottle", "price": "250", "category": "Home", "priority": "high"})
    call(ids["jeevasri"], "POST", f"/groups/{gid}/wishlist", {"name": "Notebook", "price": "150", "category": "Stationery"})
    call(ids["ananya"], "POST", f"/groups/{gid}/wishlist", {"name": "Wireless earphones", "price": "700", "category": "Gadgets", "priority": "low"})
    call(ids["devika"], "PUT", "/users/me", {"diet": ["Vegetarian"], "diet_notes": "No mushrooms please"})
    call(ids["harini"], "PUT", f"/groups/{gid}/upi", {"upi_id": "winterfest.demo@upi", "receiver_name": "WinterFest Organizer",
                                                      "purpose": "WinterFest contribution", "default_amount": "500"})
    call(ids["harini"], "POST", f"/groups/{gid}/events", {"name": "Secret Santa reveal", "type": "secret_santa", "date": "2026-12-24", "location": "Common room"})
    call(ids["harini"], "POST", f"/groups/{gid}/events", {"name": "Winter potluck", "type": "potluck", "date": "2026-12-25", "location": "Terrace"})
    call(ids["harini"], "POST", f"/groups/{gid}/payments/request-all", {"amount": "500", "exclude_ids": [ids["harini"]]})
    call(ids["devika"], "POST", f"/groups/{gid}/expenses", {"description": "Decorations", "amount": "2000", "category": "Decorations", "payer_id": ids["daksha"],
                                                            "participants": [ids[k] for k in ("harini", "ananya", "daksha", "vithula")], "request_id": "seed-1"})
    call(ids["vithula"], "POST", f"/groups/{gid}/potluck", {"dish": "Veg biryani", "category": "Main", "diet_tags": ["Vegetarian"], "servings": 8})
    call(ids["harini"], "POST", f"/groups/{gid}/trips", {"name": "New Year trip", "start_date": "2026-12-30", "end_date": "2027-01-02", "budget": "12000",
                                                         "destinations": [{"name": "Ooty", "est_cost": "3000"}, {"name": "Munnar", "est_cost": "3500"}],
                                                         "itinerary": ["Day 1: Travel", "Day 2: Tea gardens", "Day 3: New Year campfire"]})
    call(ids["harini"], "POST", f"/groups/{gid}/announcements", {"title": "Welcome to WinterFest", "body": "Set your budget and wishlist before matching on the 20th.", "notify": False})
    return True
