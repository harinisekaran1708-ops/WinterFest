"""Authorization helpers: group isolation, roles, audit log."""
import secrets

from . import database
from .models import new_id, now
from .response import ApiError


def repo():
    return database.get_repo()


def gpk(gid):
    return f"GROUP#{gid}"


def load_group(gid):
    g = repo().get(gpk(gid), "META")
    if not g:
        raise ApiError(404, "Group not found")
    return g


def access(req, gid, admin=False):
    """Return (group, role, member). role is 'super' | 'admin' | 'participant'.
    Group admins and participants can only reach groups they belong to."""
    g = load_group(gid)
    m = repo().get(gpk(gid), f"MEMBER#{req.user['id']}")
    if req.user["is_super"]:
        role = "super"
    elif m and m.get("active", True):
        role = "admin" if m["role"] == "admin" else "participant"
    else:
        raise ApiError(403, "You are not a member of this group")
    if admin and role == "participant":
        raise ApiError(403, "Admin access required")
    return g, role, m


def require_member(m):
    if not m:
        raise ApiError(403, "Join this group as a participant to use this feature")
    return m


def members(gid, active_only=False):
    rows = repo().query(gpk(gid), "MEMBER#")
    return [r for r in rows if r.get("active", True)] if active_only else rows


def names(gid):
    out = {m["user_id"]: m["name"] for m in members(gid)}
    return out


def audit(gid, actor, action, detail=None):
    ts = now()
    repo().put({"PK": gpk(gid), "SK": f"AUDIT#{ts}#{new_id()[:8]}", "actor_id": actor["id"],
                "actor_name": actor["name"], "action": action, "detail": detail or {}, "at": ts})


def new_invite_code():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(8))


def effective_budget(group, member):
    return (member or {}).get("budget") or group["default_budget"]


def recipient_of(gid, uid):
    a = repo().get(gpk(gid), f"ASSIGN#{uid}")
    return a["receiver_id"] if a else None
