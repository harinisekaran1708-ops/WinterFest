from common.localutil import call
from functions.secret_santa.handler import make_matching


def test_matching_properties_many_sizes():
    for n in (2, 3, 4, 7, 25):
        ids = [f"u{i}" for i in range(n)]
        m = make_matching(ids)
        assert set(m) == set(ids) and set(m.values()) == set(ids)  # everyone gives once & receives once
        assert all(g != r for g, r in m.items())  # nobody gets themselves


def test_two_participants_swap():
    assert make_matching(["a", "b"]) == {"a": "b", "b": "a"}


def test_full_flow_privacy(w):
    gid = w.gid
    assert call(w.u("ananya"), "POST", f"/groups/{gid}/secret-santa/generate")[0] == 403  # participant cannot
    assert call(w.u("harini"), "POST", f"/groups/{gid}/secret-santa/generate")[0] == 200
    assert call(w.u("harini"), "POST", f"/groups/{gid}/secret-santa/generate")[0] == 409  # no repeat
    # not visible until finalized, to anybody
    assert call(w.u("ananya"), "GET", f"/groups/{gid}/secret-santa/me")[1]["assigned"] is False
    assert call(w.u("harini"), "POST", f"/groups/{gid}/secret-santa/reset")[0] == 200
    w.finalize_matching()
    assert call(w.u("harini"), "POST", f"/groups/{gid}/secret-santa/reset")[0] == 409  # locked
    assert call(w.u("harini"), "POST", f"/groups/{gid}/secret-santa/generate")[0] == 409
    seen = set()
    for k in ("harini", "ananya", "daksha", "vithula"):
        s, a = call(w.u(k), "GET", f"/groups/{gid}/secret-santa/me")
        assert a["assigned"] and a["recipient"]["name"] != k.capitalize()
        seen.add(a["recipient"]["name"])
    assert len(seen) == 4
    # the super admin (not a participant) has no way to read anyone's assignment
    s, a = call(w.u("admin"), "GET", f"/groups/{gid}/secret-santa/me")
    assert s == 403
    s, st = call(w.u("admin"), "GET", f"/groups/{gid}/secret-santa/status")
    assert "receiver_id" not in str(st)
    s, audit = call(w.u("admin"), "GET", f"/groups/{gid}/audit")
    assert "receiver" not in str(audit)


def test_individual_notifications(w):
    import json, os
    from common import config
    w.finalize_matching()
    out = os.path.join(os.path.dirname(config.LOCAL_DB_PATH), "outbox.jsonl")
    lines = [json.loads(l) for l in open(out) if "Your Secret Santa" in l]
    assert len(lines) == 4 and len({l["to"] for l in lines}) == 4  # one private message each
    assert all(l["message"].count("recipient") == 1 for l in lines)


def test_wishlist_visible_only_to_giver(w):
    gid = w.gid
    for k in ("harini", "ananya", "daksha", "vithula"):
        call(w.u(k), "POST", f"/groups/{gid}/wishlist", {"name": f"{k} gift", "price": "100"})
    w.finalize_matching()
    for k in ("harini", "ananya", "daksha", "vithula"):
        _, a = call(w.u(k), "GET", f"/groups/{gid}/secret-santa/me")
        _, wl = call(w.u(k), "GET", f"/groups/{gid}/wishlist/recipient")
        assert wl["recipient_name"] == a["recipient"]["name"]
        assert len(wl["items"]) == 1 and k not in wl["items"][0]["name"]
