"""Authentication.

AWS mode  : API Gateway's Cognito authorizer validates the JWT; we only read the
            verified claims from the request context. The frontend can never
            choose its own user id.
Local mode: HMAC-signed demo tokens (clearly separate, refused outside APP_MODE=local).
"""
import base64
import hashlib
import hmac
import json
import os
import time

from . import config, database
from .response import ApiError


def _claims(event):
    auth = (event.get("requestContext") or {}).get("authorizer") or {}
    return auth.get("claims") or None


# ---------- local demo auth ----------
def hash_password(password, salt=None):
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()
    return f"{salt}${digest}"


def check_password(password, stored):
    salt, _ = stored.split("$", 1)
    return hmac.compare_digest(hash_password(password, salt), stored)


def make_token(user_id, ttl=8 * 3600):
    payload = base64.urlsafe_b64encode(json.dumps({"uid": user_id, "exp": int(time.time()) + ttl}).encode()).decode()
    sig = hmac.new(config.LOCAL_AUTH_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def _verify_token(token):
    try:
        payload, sig = token.rsplit(".", 1)
        good = hmac.new(config.LOCAL_AUTH_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, good):
            return None
        data = json.loads(base64.urlsafe_b64decode(payload))
        return data["uid"] if data["exp"] > time.time() else None
    except Exception:
        return None


def get_context(event):
    """Return {'id','email','name','is_super'} for the caller or raise 401."""
    claims = _claims(event)
    if claims:
        groups = str(claims.get("cognito:groups", ""))
        email = (claims.get("email") or "").lower()
        return {
            "id": claims["sub"],
            "email": email,
            "name": claims.get("name") or email.split("@")[0],
            "is_super": "SuperAdmins" in groups,
        }
    if config.LOCAL:
        headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
        header = headers.get("authorization", "")
        uid = _verify_token(header[7:]) if header.lower().startswith("bearer ") else None
        if uid:
            profile = database.get_repo().get(f"USER#{uid}", "PROFILE")
            if profile and profile.get("active", True):
                return {
                    "id": uid,
                    "email": profile["email"],
                    "name": profile["name"],
                    "is_super": profile.get("global_role") == "super_admin",
                }
    raise ApiError(401, "Please sign in")
