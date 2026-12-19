from urllib.parse import parse_qs, urlparse

from common.localutil import call

UPI = {"upi_id": "organiser@okbank", "receiver_name": "WinterFest Organizer", "purpose": "Winter fund", "default_amount": "500"}


def _setup(w):
    assert call(w.u("harini"), "PUT", f"/groups/{w.gid}/upi", UPI)[0] == 200
    s, p = call(w.u("ananya"), "POST", f"/groups/{w.gid}/payments", {"amount": "500"})
    assert s == 201 and p["status"] == "pending"
    return p


def test_upi_config_validation_and_qr(w):
    assert call(w.u("ananya"), "PUT", f"/groups/{w.gid}/upi", UPI)[0] == 403
    assert call(w.u("harini"), "PUT", f"/groups/{w.gid}/upi", {**UPI, "upi_id": "not a upi"})[0] == 400
    assert call(w.u("ananya"), "GET", f"/groups/{w.gid}/upi")[1] == {"configured": False}
    call(w.u("harini"), "PUT", f"/groups/{w.gid}/upi", UPI)
    s, u = call(w.u("ananya"), "GET", f"/groups/{w.gid}/upi", query={"amount": "500"})
    q = parse_qs(urlparse(u["uri"]).query)
    assert u["uri"].startswith("upi://pay?pa=organiser@okbank") and q["am"] == ["500.00"] and q["cu"] == ["INR"]
    assert u["qr"].startswith("data:image/png;base64,")
    assert call(w.u("ananya"), "GET", f"/groups/{w.gid}/upi", query={"amount": "-1"})[0] == 400


def test_submit_verify_reject(w):
    p = _setup(w)
    base = f"/groups/{w.gid}/payments/{p['id']}"
    assert call(w.u("ananya"), "POST", base + "/verify", {"decision": "verified"})[0] == 403  # participant
    assert call(w.u("harini"), "POST", base + "/verify", {"decision": "verified"})[0] == 409  # nothing submitted yet
    assert call(w.u("ananya"), "POST", base + "/proof", {"txn_id": "x"})[0] == 400
    s, r = call(w.u("ananya"), "POST", base + "/proof", {"txn_id": "UPI123456789"})
    assert s == 200 and r["status"] == "submitted"  # never auto-verified
    assert call(w.u("ananya"), "POST", base + "/proof", {"txn_id": "UPI999999999"})[0] == 409  # already submitted
    assert call(w.u("harini"), "POST", base + "/verify", {"decision": "rejected"})[0] == 400  # remarks needed
    assert call(w.u("harini"), "POST", base + "/verify", {"decision": "rejected", "remarks": "Amount mismatch"})[1]["status"] == "rejected"
    s, r = call(w.u("ananya"), "POST", base + "/proof", {"txn_id": "UPI123456789"})  # resubmit allowed
    assert s == 200
    assert call(w.u("harini"), "POST", base + "/verify", {"decision": "under_verification"})[1]["status"] == "under_verification"
    assert call(w.u("harini"), "POST", base + "/verify", {"decision": "verified", "remarks": "ok"})[1]["status"] == "verified"
    summ = call(w.u("harini"), "GET", f"/groups/{w.gid}/payments")[1]["summary"]
    assert summ["paid"] == "500.00" and summ["pending"] == "0.00"


def test_duplicate_transaction_id_and_isolation(w):
    p1 = _setup(w)
    _, p2 = call(w.u("daksha"), "POST", f"/groups/{w.gid}/payments", {"amount": "500"})
    assert call(w.u("ananya"), "POST", f"/groups/{w.gid}/payments/{p1['id']}/proof", {"txn_id": "SAMETXN12345"})[0] == 200
    assert call(w.u("daksha"), "POST", f"/groups/{w.gid}/payments/{p2['id']}/proof", {"txn_id": "sametxn12345"})[0] == 409
    assert call(w.u("daksha"), "POST", f"/groups/{w.gid}/payments/{p1['id']}/proof", {"txn_id": "OTHERTXN1234"})[0] == 404  # not theirs
    assert len(call(w.u("daksha"), "GET", f"/groups/{w.gid}/payments")[1]["payments"]) == 1  # sees only own
    assert call(w.u("other"), "GET", f"/groups/{w.gid}/payments")[0] == 403


def test_admin_cannot_verify_own_payment(w):
    call(w.u("harini"), "PUT", f"/groups/{w.gid}/upi", UPI)
    _, p = call(w.u("harini"), "POST", f"/groups/{w.gid}/payments", {"amount": "100"})
    call(w.u("harini"), "POST", f"/groups/{w.gid}/payments/{p['id']}/proof", {"txn_id": "SELFPAY12345"})
    assert call(w.u("harini"), "POST", f"/groups/{w.gid}/payments/{p['id']}/verify", {"decision": "verified"})[0] == 403
    assert call(w.u("admin"), "POST", f"/groups/{w.gid}/payments/{p['id']}/verify", {"decision": "verified"})[0] == 200


def test_screenshot_reference_must_belong_to_user(w):
    p = _setup(w)
    s, _ = call(w.u("ananya"), "POST", f"/groups/{w.gid}/payments/{p['id']}/proof",
                {"txn_id": "UPI123456789", "screenshot_key": f"proofs/{w.gid}/someone-else/x.png"})
    assert s == 400
