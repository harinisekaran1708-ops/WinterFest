"""HTTP response helpers and the ApiError exception."""
import json
from decimal import Decimal

from . import config


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


class Raw:
    """Non-JSON response (used for CSV export)."""

    def __init__(self, body, content_type="text/plain", filename=None):
        self.body, self.content_type, self.filename = body, content_type, filename


def _default(o):
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    raise TypeError(f"Cannot serialise {type(o)}")


def _headers(extra=None):
    h = {
        "Access-Control-Allow-Origin": config.ALLOWED_ORIGIN,
        "Access-Control-Allow-Headers": "Content-Type,Authorization",
        "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    }
    h.update(extra or {})
    return h


def build(status, data):
    if isinstance(data, Raw):
        extra = {"Content-Type": data.content_type}
        if data.filename:
            extra["Content-Disposition"] = f'attachment; filename="{data.filename}"'
        return {"statusCode": status, "headers": _headers(extra), "body": data.body}
    body = "" if status == 204 else json.dumps(data, default=_default)
    return {"statusCode": status, "headers": _headers({"Content-Type": "application/json"}), "body": body}
