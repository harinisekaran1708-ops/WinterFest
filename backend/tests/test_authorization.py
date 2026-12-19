from common.localutil import call


def test_unauthenticated_and_bad_token(w):
    assert call(None, "GET", "/groups")[0] == 401
    assert call("nonexistent-user", "GET", "/groups")[0] == 401


def test_participant_cannot_use_admin_apis(w):
    gid, a = w.gid, w.u("ananya")
    assert call(a, "POST", "/groups", {"name": "Mine"})[0] == 403
    assert call(a, "POST", f"/groups/{gid}/members", {"email": "x@y.com"})[0] == 403
    assert call(a, "DELETE", f"/groups/{gid}/members/{w.u('daksha')}")[0] == 403
    assert call(a, "GET", f"/groups/{gid}/export/participants")[0] == 403
    assert call(a, "GET", f"/groups/{gid}/audit")[0] == 403
    assert call(a, "POST", f"/groups/{gid}/announcements", {"title": "t", "body": "b"})[0] == 403
    assert call(a, "DELETE", f"/groups/{gid}")[0] == 403


def test_group_admin_cannot_touch_other_group(w):
    h = w.u("harini")
    for method, path, body in [("GET", f"/groups/{w.gid2}", None), ("POST", f"/groups/{w.gid2}/secret-santa/generate", None),
                               ("POST", f"/groups/{w.gid2}/members", {"email": "a@b.com"}), ("GET", f"/groups/{w.gid2}/expenses", None),
                               ("PUT", f"/groups/{w.gid2}", {"name": "hijack"})]:
        assert call(h, method, path, body)[0] == 403, path
    assert [g["name"] for g in call(h, "GET", "/groups")[1]["groups"]] == ["Group A"]


def test_only_super_admin_assigns_admin_and_deletes(w):
    assert call(w.u("harini"), "POST", f"/groups/{w.gid}/members", {"email": "ananya2@x.com", "role": "admin"})[0] == 403
    assert call(w.u("harini"), "PUT", f"/groups/{w.gid}/members/{w.u('ananya')}", {"role": "admin"})[0] == 403
    assert call(w.u("admin"), "PUT", f"/groups/{w.gid}/members/{w.u('ananya')}", {"role": "admin"})[0] == 200
    assert call(w.u("harini"), "DELETE", f"/groups/{w.gid}")[0] == 403
    assert call(w.u("admin"), "DELETE", f"/groups/{w.gid}")[0] == 200


def test_join_with_invite_code_and_pending_invite(w):
    s, code = call(w.u("admin"), "GET", f"/groups/{w.gid}")[1], None
    code = s["invite_code"]
    assert "invite_code" not in call(w.u("ananya"), "GET", f"/groups/{w.gid}")[1]
    newbie = w.ids["newbie"] = __import__("common.localutil", fromlist=["x"]).create_user("newbie", "Newbie", "newbie@winterfest.local")
    assert call(newbie, "POST", "/groups/join", {"code": "WRONG123"})[0] == 404
    assert call(newbie, "POST", "/groups/join", {"code": code})[0] == 201
    assert call(newbie, "POST", "/groups/join", {"code": code})[0] == 409
    # invite by email before sign-up becomes a membership on first login
    assert call(w.u("harini"), "POST", f"/groups/{w.gid}/members", {"email": "late@winterfest.local", "name": "Late"})[0] == 201
    late = __import__("common.localutil", fromlist=["x"]).create_user("late", "Late", "late@winterfest.local")
    assert call(late, "GET", "/users/me")[0] == 200
    assert any(g["name"] == "Group A" for g in call(late, "GET", "/groups")[1]["groups"])


def test_csv_export_neutralises_formulas(w):
    call(w.u("harini"), "PUT", f"/groups/{w.gid}/members/{w.u('ananya')}", {"name": "=HYPERLINK(1)"})
    s, csv_text = call(w.u("harini"), "GET", f"/groups/{w.gid}/export/participants")
    assert s == 200 and "'=HYPERLINK" in csv_text and ",=HYPERLINK" not in csv_text


def test_potluck_trips_announcements(w):
    gid = w.gid
    s, _ = call(w.u("ananya"), "POST", f"/groups/{gid}/potluck", {"dish": "Biryani", "diet_tags": ["Vegetarian"], "servings": 6})
    assert s == 201
    assert call(w.u("daksha"), "POST", f"/groups/{gid}/potluck", {"dish": " biryani!"})[0] == 409  # duplicate dish
    assert call(w.u("daksha"), "POST", f"/groups/{gid}/potluck", {"dish": "biryani", "force": True})[0] == 201
    assert call(w.u("daksha"), "POST", f"/groups/{gid}/potluck", {"dish": "X", "diet_tags": ["Carnivore"]})[0] == 400
    trip = {"name": "NY", "start_date": "2026-12-30", "end_date": "2027-01-02", "budget": "5000",
            "destinations": [{"name": "Ooty"}, {"name": "Goa"}]}
    assert call(w.u("ananya"), "POST", f"/groups/{gid}/trips", trip)[0] == 403
    _, t = call(w.u("harini"), "POST", f"/groups/{gid}/trips", trip)
    assert call(w.u("ananya"), "POST", f"/groups/{gid}/trips/{t['id']}/vote", {"choice": 1})[0] == 200
    assert call(w.u("ananya"), "POST", f"/groups/{gid}/trips/{t['id']}/vote", {"choice": 5})[0] == 400
    assert call(w.u("daksha"), "GET", f"/groups/{gid}/trips")[1]["trips"][0]["tally"] == [0, 1]
    assert call(w.u("harini"), "POST", f"/groups/{gid}/announcements", {"title": "Hi", "body": "Party"})[0] == 201
