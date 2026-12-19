"""Input validation. Every handler validates through these helpers."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

from .response import ApiError

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
UPI_RE = re.compile(r"^[A-Za-z0-9.\-_]{2,256}@[A-Za-z][A-Za-z0-9]{1,63}$")
TXN_RE = re.compile(r"^[A-Za-z0-9]{6,40}$")
UUID_RE = re.compile(r"^[0-9a-fA-F\-]{36}$")

EXPENSE_CATEGORIES = ["Food", "Decorations", "Gifts", "Travel", "Accommodation", "Shopping", "Miscellaneous"]
DIETS = ["Vegetarian", "Vegan", "Non-Vegetarian", "Jain", "Gluten-Free", "Dairy-Free"]


def text(body, key, required=True, max_len=200, default=""):
    v = body.get(key)
    if v is None or (isinstance(v, str) and not v.strip()):
        if required:
            raise ApiError(400, f"'{key}' is required")
        return default
    if not isinstance(v, str):
        raise ApiError(400, f"'{key}' must be text")
    v = v.strip()
    if len(v) > max_len:
        raise ApiError(400, f"'{key}' must be at most {max_len} characters")
    return v


def money(v, field="amount", minimum=Decimal("0.01"), maximum=Decimal("10000000")):
    if isinstance(v, bool) or v is None or v == "":
        raise ApiError(400, f"'{field}' must be a valid amount")
    try:
        d = Decimal(str(v).strip())
    except (InvalidOperation, ValueError):
        raise ApiError(400, f"'{field}' must be a valid amount")
    if not d.is_finite():
        raise ApiError(400, f"'{field}' must be a valid amount")
    if d != d.quantize(Decimal("0.01")):
        raise ApiError(400, f"'{field}' can have at most 2 decimal places")
    if d < minimum:
        raise ApiError(400, f"'{field}' must be at least {minimum}")
    if d > maximum:
        raise ApiError(400, f"'{field}' must be at most {maximum}")
    return d


def email(v, field="email"):
    v = (v or "").strip().lower() if isinstance(v, str) else ""
    if not EMAIL_RE.match(v) or len(v) > 254:
        raise ApiError(400, f"'{field}' must be a valid email address")
    return v


def upi_id(v):
    v = (v or "").strip() if isinstance(v, str) else ""
    if not UPI_RE.match(v):
        raise ApiError(400, "UPI ID must look like name@bank")
    return v


def txn_id(v):
    v = (v or "").strip() if isinstance(v, str) else ""
    if not TXN_RE.match(v):
        raise ApiError(400, "Transaction ID must be 6-40 letters or digits")
    return v


def url(v, field="url", required=False):
    v = (v or "").strip() if isinstance(v, str) else ""
    if not v:
        if required:
            raise ApiError(400, f"'{field}' is required")
        return ""
    p = urlparse(v)
    if p.scheme not in ("http", "https") or not p.netloc or len(v) > 600:
        raise ApiError(400, f"'{field}' must be a valid http(s) link")
    return v


def choice(v, options, field):
    if v not in options:
        raise ApiError(400, f"'{field}' must be one of: {', '.join(options)}")
    return v


def iso_date(v, field, required=False):
    if not v:
        if required:
            raise ApiError(400, f"'{field}' is required")
        return ""
    try:
        return date.fromisoformat(str(v)).isoformat()
    except ValueError:
        raise ApiError(400, f"'{field}' must be a date like 2026-12-25")


def integer(v, field, minimum=1, maximum=10000, default=None):
    if v in (None, ""):
        if default is not None:
            return default
        raise ApiError(400, f"'{field}' is required")
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ApiError(400, f"'{field}' must be a whole number")
    if isinstance(v, bool) or n < minimum or n > maximum:
        raise ApiError(400, f"'{field}' must be between {minimum} and {maximum}")
    return n


def diet_list(v):
    if v in (None, ""):
        return []
    if not isinstance(v, list) or any(x not in DIETS for x in v):
        raise ApiError(400, f"Diet tags must be from: {', '.join(DIETS)}")
    return list(dict.fromkeys(v))
