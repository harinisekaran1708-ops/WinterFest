"""Groups, members, events, budgets, dashboard summary, CSV export, audit log."""
import csv
import io
from decimal import Decimal

from common import notify, validators as v
from common.access import (access, audit, effective_budget, gpk, load_group, members, names, new_invite_code,
                           repo, require_member)
from common.models import D, fmt, new_id, now, q
from common.response import ApiError, Raw
from common.router import make_handler

EVENT_TYPES = ["secret_santa", "potluck", "party", "trip", "other"]


# ---------- views ----------
def _group_view(g, role, m=None):
    out = {k: g[k] for k in ("id", "name", "description", "currency", "default_budget", "min_budget", "max_budget",
                             "ss_status", "created_at", "admins_can_generate")}
    out["my_role"] = role
    out["my_budget"] = effective_budget(g, m) if m else None
    out["upi_configured"] = bool(g.get("upi"))
    if role in ("super", "admin"):
        out["invite_code"] = g["invite_code"]
    return out


def list_groups(req):
    r = repo()
    if req.user["is_super"]:
        return {"groups": [_group_view(g, "super", r.get(gpk(g["id"]), f"MEMBER#{req.user['id']}")) for g in r.query_gsi1("GROUP")]}
    out = []
    for link in r.query(f"USER#{req.user['id']}", "GROUP#"):
        g, m = r.get(gpk(link["group_id"]), "META"), r.get(gpk(link["group_id"]), f"MEMBER#{req.user['id']}")
        if g and m and m.get("active", True):
            out.append(_group_view(g, "admin" if m["role"] == "admin" else "participant", m))
    return {"groups": out}


def get_group(req):
    g, role, m = access(req, req.params["gid"])
    return _group_view(g, role, m)


def _settings(body, g=None):
    g = g or {}
    maxb = v.money(body.get("max_budget", g.get("max_budget", "2000")), "max_budget", maximum=D("1000000"))
    minb = v.money(body.get("min_budget", g.get("min_budget", "1")), "min_budget", maximum=maxb)
    default = v.money(body.get("default_budget", g.get("default_budget", "500")), "default_budget", maximum=maxb)
    if default < minb:
        raise ApiError(400, "default_budget cannot be below min_budget")
    return {"default_budget": fmt(default), "min_budget": fmt(minb), "max_budget": fmt(maxb)}


def create_group(req):
    if not req.user["is_super"]:
        raise ApiError(403, "Only the super admin can create groups")
    r, gid = repo(), new_id()
    code = new_invite_code()
    g = {"PK": gpk(gid), "SK": "META", "GSI1PK": "GROUP", "GSI1SK": now(), "id": gid, "name": v.text(req.body, "name", max_len=80),
         "description": v.text(req.body, "description", required=False, max_len=500), "currency": "INR", "ss_status": "none",
         "admins_can_generate": True, "invite_code": code, "upi": None, "created_by": req.user["id"], "created_at": now(),
         **_settings(req.body)}
    r.put(g)
    r.put({"PK": f"INVITE#{code}", "SK": "META", "group_id": gid})
    audit(gid, req.user, "group.create", {"name": g["name"]})
    if req.body.get("admin_email"):
        _add_member(g, v.email(req.body["admin_email"]), req.body.get("admin_name", ""), "admin", req.user)
    return 201, _group_view(g, "super")


def update_group(req):
    g, role, _ = access(req, req.params["gid"], admin=True)
    attrs = _settings(req.body, g)
    for key, mx in (("name", 80), ("description", 500)):
        if key in req.body:
            attrs[key] = v.text(req.body, key, required=key == "name", max_len=mx)
    if "admins_can_generate" in req.body and role == "super":
        attrs["admins_can_generate"] = bool(req.body["admins_can_generate"])
    repo().set_attrs(gpk(g["id"]), "META", attrs)
    audit(g["id"], req.user, "group.update", attrs)
    return _group_view({**g, **attrs}, role)


def rotate_invite(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    code = new_invite_code()
    repo().delete(f"INVITE#{g['invite_code']}", "META")
    repo().put({"PK": f"INVITE#{code}", "SK": "META", "group_id": g["id"]})
    repo().set_attrs(gpk(g["id"]), "META", {"invite_code": code})
    audit(g["id"], req.user, "group.rotate_invite")
    return {"invite_code": code}


def delete_group(req):
    if not req.user["is_super"]:
        raise ApiError(403, "Only the super admin can delete groups")
    g = load_group(req.params["gid"])
    r = repo()
    for row in r.query(gpk(g["id"])):
        if row["SK"].startswith("MEMBER#"):
            r.delete(f"USER#{row['user_id']}", f"GROUP#{g['id']}")
        if row["SK"].startswith("PENDING#"):
            r.delete(row["SK"], f"GROUP#{g['id']}")
        r.delete(row["PK"], row["SK"])
    r.delete(f"INVITE#{g['invite_code']}", "META")
    return {"deleted": True}


# ---------- members ----------
def _member_view(m, admin):
    out = {"user_id": m["user_id"], "name": m["name"], "role": m["role"], "active": m.get("active", True)}
    if admin:  # emails are only for admins; budgets are never shown in lists
        out.update({"email": m.get("email"), "budget_set": bool(m.get("budget"))})
    return out


def list_members(req):
    g, role, _ = access(req, req.params["gid"])
    admin = role != "participant"
    out = [_member_view(m, admin) for m in members(g["id"])]
    pending = []
    if admin:
        pending = [{"email": p["SK"][8:], "name": p["name"], "role": p["role"]} for p in repo().query(gpk(g["id"]), "PENDING#")]
    return {"members": out, "pending": pending}


def _add_member(g, email, name, role, actor):
    r, gid = repo(), g["id"]
    name = (name or "").strip()[:60]
    link = r.get(f"EMAIL#{email}", "USER")
    if link:
        uid = link["user_id"]
        if r.get(gpk(gid), f"MEMBER#{uid}"):
            raise ApiError(409, "This person is already in the group")
        prof = r.get(f"USER#{uid}", "PROFILE")
        r.put({"PK": gpk(gid), "SK": f"MEMBER#{uid}", "user_id": uid, "name": name or prof["name"], "email": email,
               "role": role, "active": True, "budget": None, "joined_at": now()})
        r.put({"PK": f"USER#{uid}", "SK": f"GROUP#{gid}", "group_id": gid})
        notify.send(uid, email, f"You're in {g['name']}", f"You were added to the group '{g['name']}' on WinterFest.")
    else:
        if r.get(gpk(gid), f"PENDING#{email}"):
            raise ApiError(409, "This email has already been invited")
        row = {"group_id": gid, "name": name, "role": role}
        r.put({"PK": gpk(gid), "SK": f"PENDING#{email}", **row})
        r.put({"PK": f"PENDING#{email}", "SK": f"GROUP#{gid}", **row})
        notify.ensure_subscription(f"pending:{email}", email)
        notify.send(f"pending:{email}", email, f"Join {g['name']} on WinterFest",
                    f"You've been invited to '{g['name']}'. Create an account with this email, or use invite code {g['invite_code']}.")
    audit(gid, actor, "member.add", {"email": email, "role": role})


def add_member(req):
    g, role, _ = access(req, req.params["gid"], admin=True)
    mrole = v.choice(req.body.get("role", "participant"), ["participant", "admin"], "role")
    if mrole == "admin" and role != "super":
        raise ApiError(403, "Only the super admin can assign admin privileges")
    _add_member(g, v.email(req.body.get("email")), req.body.get("name", ""), mrole, req.user)
    return 201, {"ok": True}


def _locked(g):
    if g["ss_status"] != "none":
        raise ApiError(409, "Secret Santa matching exists. Reset it before changing who takes part.")


def update_member(req):
    g, role, _ = access(req, req.params["gid"], admin=True)
    uid = req.params["uid"]
    m = repo().get(gpk(g["id"]), f"MEMBER#{uid}")
    if not m:
        raise ApiError(404, "Member not found")
    attrs = {}
    if "name" in req.body:
        attrs["name"] = v.text(req.body, "name", max_len=60)
    if "email" in req.body:
        attrs["email"] = v.email(req.body["email"])  # contact email for notifications
    if "active" in req.body:
        attrs["active"] = bool(req.body["active"])
        if not attrs["active"]:
            _locked(g)
    if "role" in req.body:
        if role != "super":
            raise ApiError(403, "Only the super admin can assign admin privileges")
        attrs["role"] = v.choice(req.body["role"], ["participant", "admin"], "role")
    repo().set_attrs(gpk(g["id"]), f"MEMBER#{uid}", attrs)
    if "email" in attrs:
        notify.ensure_subscription(uid, attrs["email"])
    audit(g["id"], req.user, "member.update", {"user_id": uid, **{k: x for k, x in attrs.items() if k != "email"}})
    return _member_view({**m, **attrs}, True)


def remove_member(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    uid = req.params["uid"]
    r = repo()
    if not r.get(gpk(g["id"]), f"MEMBER#{uid}"):
        raise ApiError(404, "Member not found")
    _locked(g)
    for e in r.query(gpk(g["id"]), "EXP#"):
        if uid == e["payer_id"] or uid in e["shares"]:
            raise ApiError(409, "This person appears in expenses. Deactivate them instead of removing.")
    for w in r.query(gpk(g["id"]), f"WISH#{uid}#"):
        r.delete(w["PK"], w["SK"])
    r.delete(gpk(g["id"]), f"MEMBER#{uid}")
    r.delete(f"USER#{uid}", f"GROUP#{g['id']}")
    audit(g["id"], req.user, "member.remove", {"user_id": uid})
    return {"removed": True}


def remove_pending(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    email = req.params["email"].lower()
    repo().delete(gpk(g["id"]), f"PENDING#{email}")
    repo().delete(f"PENDING#{email}", f"GROUP#{g['id']}")
    return {"removed": True}


def join_group(req):
    code = v.text(req.body, "code", max_len=20).upper()
    inv = repo().get(f"INVITE#{code}", "META")
    if not inv:
        raise ApiError(404, "That invitation code is not valid")
    g = load_group(inv["group_id"])
    uid = req.user["id"]
    if repo().get(gpk(g["id"]), f"MEMBER#{uid}"):
        raise ApiError(409, "You are already in this group")
    repo().put({"PK": gpk(g["id"]), "SK": f"MEMBER#{uid}", "user_id": uid, "name": req.user["name"], "email": req.user["email"],
                "role": "participant", "active": True, "budget": None, "joined_at": now()})
    repo().put({"PK": f"USER#{uid}", "SK": f"GROUP#{g['id']}", "group_id": g["id"]})
    return 201, _group_view(g, "participant", {"budget": None})


def set_my_budget(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    amount = v.money(req.body.get("budget"), "budget", minimum=D(g["min_budget"]), maximum=D(g["max_budget"]))
    repo().set_attrs(gpk(g["id"]), f"MEMBER#{m['user_id']}", {"budget": fmt(amount)})
    return {"budget": fmt(amount), "min_budget": g["min_budget"], "max_budget": g["max_budget"]}


# ---------- events ----------
def create_event(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    eid = new_id()
    item = {"PK": gpk(g["id"]), "SK": f"EVENT#{eid}", "id": eid, "name": v.text(req.body, "name", max_len=80),
            "type": v.choice(req.body.get("type", "party"), EVENT_TYPES, "type"), "date": v.iso_date(req.body.get("date"), "date", True),
            "location": v.text(req.body, "location", required=False, max_len=120),
            "description": v.text(req.body, "description", required=False, max_len=500), "created_at": now()}
    repo().put(item)
    audit(g["id"], req.user, "event.create", {"name": item["name"]})
    return 201, {k: x for k, x in item.items() if k not in ("PK", "SK")}


def list_events(req):
    g, _, _ = access(req, req.params["gid"])
    rows = sorted(repo().query(gpk(g["id"]), "EVENT#"), key=lambda e: e["date"])
    return {"events": [{k: x for k, x in e.items() if k not in ("PK", "SK")} for e in rows]}


def delete_event(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    repo().delete(gpk(g["id"]), f"EVENT#{req.params['eid']}")
    return {"deleted": True}


# ---------- dashboard / reports ----------
def summary(req):
    g, role, m = access(req, req.params["gid"])
    r, gid, uid = repo(), g["id"], req.user["id"]
    mems = members(gid, active_only=True)
    expenses = r.query(gpk(gid), "EXP#")
    pays = r.query(gpk(gid), "PAY#")
    mine = [p for p in pays if p["user_id"] == uid and p["status"] != "verified"]
    today = now()[:10]
    out = {
        "total_members": len(mems), "event_budget": g["default_budget"], "max_budget": g["max_budget"],
        "my_budget": effective_budget(g, m) if m else None, "ss_status": g["ss_status"],
        "wishlist_items": len(r.query(gpk(gid), f"WISH#{uid}#")) if m else 0,
        "total_expenses": fmt(sum((q(e["amount"]) for e in expenses), Decimal(0))),
        "my_pending_payments": fmt(sum((q(p["amount"]) for p in mine), Decimal(0))), "my_pending_count": len(mine),
        "potluck_total": len(r.query(gpk(gid), "POT#")),
        "potluck_mine": len([p for p in r.query(gpk(gid), "POT#") if p["user_id"] == uid]),
        "upcoming_events": [{"name": e["name"], "date": e["date"], "type": e["type"]}
                            for e in sorted(r.query(gpk(gid), "EVENT#"), key=lambda e: e["date"]) if e["date"] >= today][:5],
        "role": role,
    }
    if role != "participant":
        out["payments_awaiting_review"] = len([p for p in pays if p["status"] in ("submitted", "under_verification")])
        out["secret_santa_participants"] = len(mems)
    return out


def _cell(x):
    s = "" if x is None else str(x)
    return "'" + s if s[:1] in "=+-@" else s  # block spreadsheet formula injection


def export_csv(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    kind = v.choice(req.params["kind"], ["participants", "expenses", "payments"], "kind")
    nm = names(g["id"])
    buf = io.StringIO()
    w = csv.writer(buf)
    if kind == "participants":
        w.writerow(["Name", "Email", "Role", "Active"])
        for m in members(g["id"]):
            w.writerow([_cell(m["name"]), _cell(m.get("email")), m["role"], m.get("active", True)])
    elif kind == "expenses":
        w.writerow(["Date", "Description", "Category", "Amount (INR)", "Paid by", "Split type", "Shared with"])
        for e in repo().query(gpk(g["id"]), "EXP#"):
            w.writerow([e["created_at"][:10], _cell(e["description"]), e["category"], e["amount"], _cell(nm.get(e["payer_id"])),
                        e["split_type"], _cell(", ".join(nm.get(u, "?") for u in e["shares"]))])
    else:
        w.writerow(["Participant", "Amount (INR)", "Status", "Transaction ID", "Submitted", "Verified by", "Remarks"])
        for p in repo().query(gpk(g["id"]), "PAY#"):
            w.writerow([_cell(nm.get(p["user_id"])), p["amount"], p["status"], _cell(p.get("txn_id")), p.get("submitted_at", ""),
                        _cell(p.get("verified_by_name")), _cell(p.get("remarks"))])
    audit(g["id"], req.user, "export", {"kind": kind})
    return Raw(buf.getvalue(), "text/csv", f"winterfest-{kind}.csv")


def list_audit(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    rows = sorted(repo().query(gpk(g["id"]), "AUDIT#"), key=lambda a: a["at"], reverse=True)[:100]
    return {"entries": [{k: a[k] for k in ("actor_name", "action", "detail", "at")} for a in rows]}


ROUTES = [
    ("GET", "/groups", list_groups), ("POST", "/groups", create_group), ("POST", "/groups/join", join_group),
    ("GET", "/groups/{gid}", get_group), ("PUT", "/groups/{gid}", update_group), ("DELETE", "/groups/{gid}", delete_group),
    ("POST", "/groups/{gid}/invite/rotate", rotate_invite),
    ("GET", "/groups/{gid}/members", list_members), ("POST", "/groups/{gid}/members", add_member),
    ("PUT", "/groups/{gid}/members/{uid}", update_member), ("DELETE", "/groups/{gid}/members/{uid}", remove_member),
    ("DELETE", "/groups/{gid}/pending/{email}", remove_pending),
    ("PUT", "/groups/{gid}/me/budget", set_my_budget),
    ("GET", "/groups/{gid}/events", list_events), ("POST", "/groups/{gid}/events", create_event),
    ("DELETE", "/groups/{gid}/events/{eid}", delete_event),
    ("GET", "/groups/{gid}/summary", summary), ("GET", "/groups/{gid}/export/{kind}", export_csv),
    ("GET", "/groups/{gid}/audit", list_audit),
]
handler = make_handler(ROUTES)
