from decimal import Decimal as D

import pytest

from common import splitter
from common.localutil import call
from common.response import ApiError


def test_equal_split_exact():
    s = splitter.split(D("2000"), ["a", "b", "c", "d"])
    assert set(s.values()) == {D("500.00")}
    s = splitter.split(D("100"), ["a", "b", "c"])
    assert sum(s.values()) == D("100.00") and sorted(s.values()) == [D("33.33"), D("33.33"), D("33.34")]


def test_custom_and_percent():
    assert splitter.split(D("100"), ["a", "b"], "custom", {"a": "30", "b": "70"}) == {"a": D("30.00"), "b": D("70.00")}
    with pytest.raises(ApiError):
        splitter.split(D("100"), ["a", "b"], "custom", {"a": "30", "b": "60"})
    p = splitter.split(D("100"), ["a", "b", "c"], "percent", {"a": "33.33", "b": "33.33", "c": "33.34"})
    assert sum(p.values()) == D("100.00")
    with pytest.raises(ApiError):
        splitter.split(D("100"), ["a", "b"], "percent", {"a": "50", "b": "40"})


def test_settlements_preserve_balances():
    exps = [{"amount": "300", "payer_id": "a", "shares": {"a": "100", "b": "100", "c": "100"}},
            {"amount": "90", "payer_id": "b", "shares": {"a": "30", "b": "30", "c": "30"}}]
    net = {u: b["net"] for u, b in splitter.balances(exps).items()}
    sets = splitter.settlements(net)
    assert len(sets) <= 2
    after = dict(net)
    for s in sets:
        after[s["from"]] += s["amount"]; after[s["to"]] -= s["amount"]
    assert all(v == 0 for v in after.values())


def _exp(w, **kw):
    ids = [w.u(k) for k in ("harini", "ananya", "daksha", "vithula")]
    body = {"description": "Snacks", "amount": "2000", "category": "Food", "payer_id": ids[0], "participants": ids, **kw}
    return call(w.u("harini"), "POST", f"/groups/{w.gid}/expenses", body)


def test_api_balances_and_duplicates(w):
    s, e = _exp(w, request_id="r1")
    assert s == 201 and set(e["shares"].values()) == {"500.00"}
    s, dup = _exp(w, request_id="r1")
    assert s == 200 and dup["duplicate"] and dup["id"] == e["id"]
    assert len(call(w.u("harini"), "GET", f"/groups/{w.gid}/expenses")[1]["expenses"]) == 1
    _, b = call(w.u("ananya"), "GET", f"/groups/{w.gid}/balances")
    assert {r["name"]: r["net"] for r in b["balances"]}["Harini"] == "1500.00"
    _, st = call(w.u("ananya"), "GET", f"/groups/{w.gid}/settlements")
    assert len(st["settlements"]) == 3 and all(s["to_name"] == "Harini" for s in st["settlements"])


def test_invalid_expenses(w):
    for amt in ("-5", "0", "abc", "1.234"):
        assert _exp(w, amount=amt)[0] == 400, amt
    assert _exp(w, participants=["nobody"])[0] == 400
    assert _exp(w, payer_id=w.u("other"))[0] == 400  # not in this group
    assert _exp(w, category="Weapons")[0] == 400


def test_unauthorized_modification(w):
    _, e = _exp(w)
    url = f"/groups/{w.gid}/expenses/{e['id']}"
    assert call(w.u("ananya"), "DELETE", url)[0] == 403
    assert call(w.u("ananya"), "PUT", url, {})[0] in (400, 403)
    assert call(w.u("other"), "DELETE", url)[0] == 403  # admin of another group
    assert call(w.u("harini"), "DELETE", url)[0] == 200
