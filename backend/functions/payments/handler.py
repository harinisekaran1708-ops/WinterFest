"""UPI configuration, QR codes and manually-verified payment tracking.

A UPI link or QR code can never prove a payment happened. Payments only become
'verified' when a *different* admin reviews the proof and says so.
"""
import base64
import io
from decimal import Decimal
from urllib.parse import quote

from common import config, notify, validators as v
from common.access import access, audit, gpk, members, names, repo, require_member
from common.database import Conflict
from common.models import D, fmt, new_id, now, q
from common.response import ApiError
from common.router import make_handler

STATUSES = ["pending", "submitted", "under_verification", "verified", "rejected"]
OPEN = ("pending", "rejected")
MAX_UPI_AMOUNT = Decimal("200000")
IMAGE_TYPES = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}


def upi_uri(upi, amount=None, note=None):
    parts = [f"pa={quote(upi['upi_id'], safe='@')}", f"pn={quote(upi['receiver_name'][:50], safe='')}"]
    if amount is not None:
        parts.append(f"am={fmt(amount)}")
    parts.append("cu=INR")
    parts.append(f"tn={quote((note or upi.get('purpose') or 'WinterFest Payment')[:80], safe='')}")
    return "upi://pay?" + "&".join(parts)


def qr_data_uri(text):
    import segno

    buf = io.BytesIO()
    segno.make(text, error="m").save(buf, kind="png", scale=8, border=3)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def set_upi(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    b = req.body
    upi = {"upi_id": v.upi_id(b.get("upi_id")), "receiver_name": v.text(b, "receiver_name", max_len=50),
           "description": v.text(b, "description", required=False, max_len=120),
           "purpose": v.text(b, "purpose", required=False, max_len=80, default="WinterFest payment"),
           "default_amount": fmt(v.money(b.get("default_amount", "0.01"), "default_amount", maximum=MAX_UPI_AMOUNT))}
    repo().set_attrs(gpk(g["id"]), "META", {"upi": upi})
    audit(g["id"], req.user, "upi.update", {"upi_id": upi["upi_id"]})
    return upi


def get_upi(req):
    g, role, _ = access(req, req.params["gid"])
    upi = g.get("upi")
    if not upi:
        return {"configured": False}
    amount = None
    if req.query.get("amount"):
        amount = v.money(req.query["amount"], "amount", maximum=MAX_UPI_AMOUNT)
    uri = upi_uri(upi, amount)
    return {"configured": True, **upi, "amount": fmt(amount) if amount else None, "uri": uri, "qr": qr_data_uri(uri)}


def _view(p, nm):
    out = {k: x for k, x in p.items() if k not in ("PK", "SK", "screenshot_key")}
    out["user_name"] = nm.get(p["user_id"], "Former member")
    out["has_screenshot"] = bool(p.get("screenshot_key"))
    return out


def _summary(rows):
    tot = lambda f: fmt(sum((q(p["amount"]) for p in rows if f(p)), Decimal(0)))
    return {"total": tot(lambda p: True), "paid": tot(lambda p: p["status"] == "verified"),
            "pending": tot(lambda p: p["status"] != "verified")}


def list_payments(req):
    g, role, m = access(req, req.params["gid"])
    rows = repo().query(gpk(g["id"]), "PAY#")
    if role == "participant":
        rows = [p for p in rows if p["user_id"] == req.user["id"]]
    expenses = repo().query(gpk(g["id"]), "EXP#")
    nm = names(g["id"])
    rows.sort(key=lambda p: p["created_at"], reverse=True)
    return {"payments": [_view(p, nm) for p in rows], "summary": _summary(rows),
            "total_expense": fmt(sum((q(e["amount"]) for e in expenses), Decimal(0)))}


def _new_payment(g, uid, amount, purpose, by):
    pid = new_id()
    item = {"PK": gpk(g["id"]), "SK": f"PAY#{pid}", "id": pid, "user_id": uid, "amount": fmt(amount), "purpose": purpose,
            "status": "pending", "created_by": by, "created_at": now()}
    repo().put(item)
    return item


def create_payment(req):
    g, role, m = access(req, req.params["gid"])
    uid = req.body.get("user_id") or req.user["id"]
    if uid != req.user["id"] and role == "participant":
        raise ApiError(403, "You can only create payments for yourself")
    target = repo().get(gpk(g["id"]), f"MEMBER#{uid}")
    if not target or not target.get("active", True):
        raise ApiError(400, "Unknown participant")
    amount = v.money(req.body.get("amount"), "amount", maximum=MAX_UPI_AMOUNT)
    purpose = v.text(req.body, "purpose", required=False, max_len=80, default="WinterFest payment")
    item = _new_payment(g, uid, amount, purpose, req.user["id"])
    return 201, _view(item, names(g["id"]))


def request_all(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    amount = v.money(req.body.get("amount"), "amount", maximum=MAX_UPI_AMOUNT)
    purpose = v.text(req.body, "purpose", required=False, max_len=80, default="WinterFest contribution")
    exclude = set(req.body.get("exclude_ids") or [])
    n = 0
    for m in members(g["id"], active_only=True):
        if m["user_id"] in exclude:
            continue
        _new_payment(g, m["user_id"], amount, purpose, req.user["id"])
        notify.send(m["user_id"], m.get("email"), f"Payment request: {g['name']}", f"Please pay INR {fmt(amount)} for {purpose}.")
        n += 1
    audit(g["id"], req.user, "payments.request_all", {"amount": fmt(amount), "count": n})
    return 201, {"created": n}


def upload_url(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    ctype = v.choice(req.body.get("content_type"), list(IMAGE_TYPES), "content_type")
    key = f"proofs/{g['id']}/{m['user_id']}/{new_id()}.{IMAGE_TYPES[ctype]}"
    if config.LOCAL:
        return {"key": key, "upload_url": f"{config.LOCAL_BASE_URL}/local-files/{key}", "method": "PUT"}
    import boto3

    url = boto3.client("s3").generate_presigned_url("put_object", Params={"Bucket": config.BUCKET_NAME, "Key": key, "ContentType": ctype}, ExpiresIn=300)
    return {"key": key, "upload_url": url, "method": "PUT"}


def submit_proof(req):
    g, _, m = access(req, req.params["gid"])
    require_member(m)
    p = repo().get(gpk(g["id"]), f"PAY#{req.params['pid']}")
    if not p or p["user_id"] != m["user_id"]:
        raise ApiError(404, "Payment not found")
    if p["status"] not in OPEN:
        raise ApiError(409, f"This payment is already {p['status'].replace('_', ' ')}")
    txn = v.txn_id(req.body.get("txn_id"))
    shot = req.body.get("screenshot_key") or ""
    if shot and not str(shot).startswith(f"proofs/{g['id']}/{m['user_id']}/"):
        raise ApiError(400, "Invalid screenshot reference")
    try:  # the same transaction id can't back two payments
        repo().put({"PK": gpk(g["id"]), "SK": f"TXN#{txn.upper()}", "payment_id": p["id"]}, if_absent=True)
    except Conflict:
        raise ApiError(409, "This transaction ID was already submitted")
    attrs = {"status": "submitted", "txn_id": txn, "reference": v.text(req.body, "reference", required=False, max_len=60),
             "screenshot_key": shot, "submitted_at": now(), "remarks": ""}
    repo().set_attrs(p["PK"], p["SK"], attrs)
    return _view({**p, **attrs}, names(g["id"]))


def verify(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    p = repo().get(gpk(g["id"]), f"PAY#{req.params['pid']}")
    if not p:
        raise ApiError(404, "Payment not found")
    if p["user_id"] == req.user["id"]:
        raise ApiError(403, "You cannot review your own payment. Ask another admin.")
    decision = v.choice(req.body.get("decision"), ["under_verification", "verified", "rejected"], "decision")
    if p["status"] not in ("submitted", "under_verification"):
        raise ApiError(409, "Only submitted payments can be reviewed")
    remarks = v.text(req.body, "remarks", required=decision == "rejected", max_len=300)
    attrs = {"status": decision, "remarks": remarks, "verified_by": req.user["id"], "verified_by_name": req.user["name"], "reviewed_at": now()}
    repo().set_attrs(p["PK"], p["SK"], attrs)
    if decision == "rejected" and p.get("txn_id"):
        repo().delete(gpk(g["id"]), f"TXN#{p['txn_id'].upper()}")  # allow a corrected resubmission
    m = repo().get(gpk(g["id"]), f"MEMBER#{p['user_id']}")
    if m and decision != "under_verification":
        notify.send(m["user_id"], m.get("email"), f"Payment {decision}", f"Your payment of INR {p['amount']} was {decision}. {remarks}")
    audit(g["id"], req.user, f"payment.{decision}", {"payment_id": p["id"], "user_id": p["user_id"], "amount": p["amount"]})
    return _view({**p, **attrs}, names(g["id"]))


def proof_url(req):
    g, role, m = access(req, req.params["gid"])
    p = repo().get(gpk(g["id"]), f"PAY#{req.params['pid']}")
    if not p or not p.get("screenshot_key") or (role == "participant" and p["user_id"] != req.user["id"]):
        raise ApiError(404, "No screenshot found")
    if config.LOCAL:
        return {"url": f"{config.LOCAL_BASE_URL}/local-files/{p['screenshot_key']}"}
    import boto3

    return {"url": boto3.client("s3").generate_presigned_url("get_object", Params={"Bucket": config.BUCKET_NAME, "Key": p["screenshot_key"]}, ExpiresIn=300)}


def remind(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    sent = 0
    for p in repo().query(gpk(g["id"]), "PAY#"):
        if p["status"] in OPEN:
            m = repo().get(gpk(g["id"]), f"MEMBER#{p['user_id']}")
            if m and notify.send(m["user_id"], m.get("email"), f"Payment reminder: {g['name']}", f"Friendly reminder: INR {p['amount']} is pending for {p['purpose']}."):
                sent += 1
    return {"reminded": sent}


ROUTES = [
    ("GET", "/groups/{gid}/upi", get_upi), ("PUT", "/groups/{gid}/upi", set_upi),
    ("GET", "/groups/{gid}/payments", list_payments), ("POST", "/groups/{gid}/payments", create_payment),
    ("POST", "/groups/{gid}/payments/request-all", request_all), ("POST", "/groups/{gid}/payments/upload-url", upload_url),
    ("POST", "/groups/{gid}/payments/remind", remind),
    ("POST", "/groups/{gid}/payments/{pid}/proof", submit_proof), ("POST", "/groups/{gid}/payments/{pid}/verify", verify),
    ("GET", "/groups/{gid}/payments/{pid}/proof-url", proof_url),
]
handler = make_handler(ROUTES)
