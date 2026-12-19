"""Users: profile, diet preferences, and (local mode only) demo login/register."""
from common import auth, config, notify, validators as v
from common.access import gpk, repo
from common.models import new_id, now
from common.response import ApiError
from common.router import make_handler


def ensure_profile(user):
    """Create the profile on first sign-in and convert pending invitations."""
    r = repo()
    prof = r.get(f"USER#{user['id']}", "PROFILE")
    if not prof:
        prof = {"PK": f"USER#{user['id']}", "SK": "PROFILE", "id": user["id"], "email": user["email"],
                "name": user["name"], "diet": [], "diet_notes": "", "active": True, "created_at": now()}
        r.put(prof)
        notify.ensure_subscription(user["id"], user["email"])
    if user["email"]:
        r.put({"PK": f"EMAIL#{user['email']}", "SK": "USER", "user_id": user["id"]})
        for p in r.query(f"PENDING#{user['email']}", "GROUP#"):
            gid = p["group_id"]
            if r.get(gpk(gid), "META") and not r.get(gpk(gid), f"MEMBER#{user['id']}"):
                r.put({"PK": gpk(gid), "SK": f"MEMBER#{user['id']}", "user_id": user["id"], "name": p["name"] or user["name"],
                       "email": user["email"], "role": p["role"], "active": True, "budget": None, "joined_at": now()})
                r.put({"PK": f"USER#{user['id']}", "SK": f"GROUP#{gid}", "group_id": gid})
            r.delete(gpk(gid), f"PENDING#{user['email']}")
            r.delete(f"PENDING#{user['email']}", f"GROUP#{gid}")
    return prof


def _public(prof, user):
    return {"id": prof["id"], "email": prof["email"], "name": prof["name"], "diet": prof.get("diet", []),
            "diet_notes": prof.get("diet_notes", ""), "is_super_admin": user["is_super"], "mode": "local" if config.LOCAL else "aws"}


def get_me(req):
    return _public(ensure_profile(req.user), req.user)


def update_me(req):
    prof = ensure_profile(req.user)
    name = v.text(req.body, "name", max_len=60, default=prof["name"], required=False) or prof["name"]
    attrs = {"name": name, "diet": v.diet_list(req.body.get("diet", prof.get("diet"))),
             "diet_notes": v.text(req.body, "diet_notes", required=False, max_len=300, default=prof.get("diet_notes", ""))}
    repo().set_attrs(prof["PK"], "PROFILE", attrs)
    for link in repo().query(f"USER#{prof['id']}", "GROUP#"):
        try:
            repo().set_attrs(gpk(link["group_id"]), f"MEMBER#{prof['id']}", {"name": name})
        except Exception:
            pass
    prof.update(attrs)
    return _public(prof, req.user)


# ---------- local demo auth (only registered when APP_MODE=local) ----------
def local_login(req):
    email = v.email(req.body.get("email"))
    link = repo().get(f"EMAIL#{email}", "USER")
    prof = repo().get(f"USER#{link['user_id']}", "PROFILE") if link else None
    if not prof or "password_hash" not in prof or not auth.check_password(str(req.body.get("password", "")), prof["password_hash"]):
        raise ApiError(401, "Wrong email or password")
    return {"token": auth.make_token(prof["id"])}


def local_register(req):
    email = v.email(req.body.get("email"))
    name = v.text(req.body, "name", max_len=60)
    pw = str(req.body.get("password", ""))
    if len(pw) < 8:
        raise ApiError(400, "Password must be at least 8 characters")
    if repo().get(f"EMAIL#{email}", "USER"):
        raise ApiError(409, "An account with this email already exists")
    uid = new_id()
    repo().put({"PK": f"USER#{uid}", "SK": "PROFILE", "id": uid, "email": email, "name": name, "diet": [], "diet_notes": "",
                "active": True, "global_role": "user", "password_hash": auth.hash_password(pw), "created_at": now()})
    ensure_profile({"id": uid, "email": email, "name": name})
    return 201, {"token": auth.make_token(uid)}


ROUTES = [("GET", "/users/me", get_me), ("PUT", "/users/me", update_me)]
if config.LOCAL:
    ROUTES += [("POST", "/auth/login", local_login, True), ("POST", "/auth/register", local_register, True)]
handler = make_handler(ROUTES)
