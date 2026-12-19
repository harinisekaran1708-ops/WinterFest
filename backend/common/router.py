"""Tiny router shared by every Lambda function and the local dev server."""
import base64
import json
import logging
import re

from . import auth
from .response import ApiError, Raw, build

log = logging.getLogger()
log.setLevel(logging.INFO)


class Request:
    def __init__(self, event, user, params, body):
        self.event, self.user, self.params, self.body = event, user, params, body
        self.query = event.get("queryStringParameters") or {}


def _compile(routes):
    out = []
    for r in routes:
        method, path, fn = r[0], r[1], r[2]
        public = len(r) > 3 and r[3]
        rx = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", path) + "/?$")
        out.append((method, rx, fn, public))
    return out


def make_handler(routes):
    compiled = _compile(routes)

    def handler(event, context=None):
        try:
            method = (event.get("httpMethod") or "GET").upper()
            if method == "OPTIONS":
                return build(204, "")
            path = event.get("path") or "/"
            for m, rx, fn, public in compiled:
                match = rx.match(path) if m == method else None
                if match:
                    break
            else:
                raise ApiError(404, "Route not found")
            raw = event.get("body") or ""
            if raw and event.get("isBase64Encoded"):
                raw = base64.b64decode(raw).decode()
            try:
                body = json.loads(raw) if raw else {}
            except ValueError:
                raise ApiError(400, "Body must be valid JSON")
            if not isinstance(body, dict):
                raise ApiError(400, "Body must be a JSON object")
            user = None if public else auth.get_context(event)
            result = fn(Request(event, user, match.groupdict(), body))
            if isinstance(result, Raw):
                return build(200, result)
            status, data = result if isinstance(result, tuple) else (200, result)
            return build(status, data)
        except ApiError as e:
            return build(e.status, {"error": e.message})
        except Exception:  # never leak internals
            log.exception("Unhandled error")
            return build(500, {"error": "Something went wrong. Please try again."})

    return handler
