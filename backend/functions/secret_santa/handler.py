"""Secret Santa: generate -> (reset) -> finalize. Assignments are only ever readable
by the giver, and only after finalization. No admin endpoint returns them."""
import secrets

from common import notify
from common.access import access, audit, effective_budget, gpk, members, repo, require_member
from common.database import Conflict
from common.models import now
from common.response import ApiError
from common.router import make_handler


def make_matching(ids):
    """Random single-cycle derangement using a CSPRNG: shuffle, then each person
    gives to the next one in the circle. Nobody gets themselves, every person
    gives once and receives once. Works for 2+ people."""
    if len(ids) < 2:
        raise ApiError(400, "At least 2 active participants are needed")
    order = list(ids)
    secrets.SystemRandom().shuffle(order)
    return {order[i]: order[(i + 1) % len(order)] for i in range(len(order))}


def _can_manage(req):
    g, role, _ = access(req, req.params["gid"], admin=True)
    if role == "admin" and not g.get("admins_can_generate", True):
        raise ApiError(403, "Only the super admin can run matching for this group")
    return g


def generate(req):
    g = _can_manage(req)
    gid = g["id"]
    ids = [m["user_id"] for m in members(gid, active_only=True)]
    if len(ids) < 2:
        raise ApiError(400, "At least 2 active participants are needed")
    try:  # claim the lock atomically so two admins cannot generate at once
        repo().set_attrs(gpk(gid), "META", {"ss_status": "generated", "ss_generated_at": now()}, expect={"ss_status": "none"})
    except Conflict:
        raise ApiError(409, "Matching has already been generated")
    try:
        for giver, receiver in make_matching(ids).items():
            repo().put({"PK": gpk(gid), "SK": f"ASSIGN#{giver}", "giver_id": giver, "receiver_id": receiver})
    except Exception:
        repo().set_attrs(gpk(gid), "META", {"ss_status": "none"})
        raise
    audit(gid, req.user, "secret_santa.generate", {"count": len(ids)})  # never logs who got whom
    return {"status": "generated", "participants": len(ids)}


def reset(req):
    g = _can_manage(req)
    gid = g["id"]
    try:
        repo().set_attrs(gpk(gid), "META", {"ss_status": "resetting"}, expect={"ss_status": "generated"})
    except Conflict:
        raise ApiError(409, "Only generated, not-yet-finalized matching can be reset")
    for a in repo().query(gpk(gid), "ASSIGN#"):
        repo().delete(a["PK"], a["SK"])
    repo().set_attrs(gpk(gid), "META", {"ss_status": "none"})
    audit(gid, req.user, "secret_santa.reset")
    return {"status": "none"}


def finalize(req):
    g = _can_manage(req)
    gid = g["id"]
    try:
        repo().set_attrs(gpk(gid), "META", {"ss_status": "finalized", "ss_finalized_at": now()}, expect={"ss_status": "generated"})
    except Conflict:
        raise ApiError(409, "Generate matching first (and it can only be finalized once)")
    by_id = {m["user_id"]: m for m in members(gid)}
    sent = 0
    for a in repo().query(gpk(gid), "ASSIGN#"):  # one private message per giver
        giver, rec = by_id.get(a["giver_id"]), by_id.get(a["receiver_id"])
        if giver and rec:
            budget = effective_budget(g, rec)
            ok = notify.send(giver["user_id"], giver.get("email"), f"Your Secret Santa for {g['name']}",
                             f"Hi {giver['name']}, your Secret Santa recipient for '{g['name']}' is {rec['name']}. "
                             f"Their gift budget is INR {budget}. Keep it secret!")
            sent += 1 if ok else 0
    audit(gid, req.user, "secret_santa.finalize", {"notified": sent})
    return {"status": "finalized", "notified": sent}


def status(req):
    g, role, m = access(req, req.params["gid"])
    out = {"status": g["ss_status"], "participants": len(members(g["id"], active_only=True))}
    if m:
        out["has_assignment"] = g["ss_status"] == "finalized" and bool(repo().get(gpk(g["id"]), f"ASSIGN#{m['user_id']}"))
    if role != "participant":
        out["assigned_count"] = len(repo().query(gpk(g["id"]), "ASSIGN#"))
    return out


def my_assignment(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    if g["ss_status"] != "finalized":
        return {"assigned": False, "status": g["ss_status"]}
    a = repo().get(gpk(g["id"]), f"ASSIGN#{m['user_id']}")
    if not a:
        return {"assigned": False, "status": g["ss_status"]}
    rec = repo().get(gpk(g["id"]), f"MEMBER#{a['receiver_id']}") or {}
    prof = repo().get(f"USER#{a['receiver_id']}", "PROFILE") or {}
    return {"assigned": True, "status": "finalized",
            "recipient": {"name": rec.get("name"), "budget": effective_budget(g, rec), "diet": prof.get("diet", []),
                          "diet_notes": prof.get("diet_notes", "")}}


ROUTES = [
    ("POST", "/groups/{gid}/secret-santa/generate", generate), ("POST", "/groups/{gid}/secret-santa/reset", reset),
    ("POST", "/groups/{gid}/secret-santa/finalize", finalize), ("GET", "/groups/{gid}/secret-santa/status", status),
    ("GET", "/groups/{gid}/secret-santa/me", my_assignment),
]
handler = make_handler(ROUTES)
