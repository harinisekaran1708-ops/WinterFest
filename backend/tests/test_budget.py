from common.localutil import call


def test_individual_budget_within_limits(w):
    gid = w.gid
    call(w.u("admin"), "PUT", f"/groups/{gid}", {"default_budget": "500", "max_budget": "2000"})
    s, r = call(w.u("harini"), "PUT", f"/groups/{gid}/me/budget", {"budget": "300"})
    assert s == 200 and r["budget"] == "300.00"
    assert call(w.u("ananya"), "GET", f"/groups/{gid}")[1]["my_budget"] == "500.00"  # admin default
    assert call(w.u("harini"), "GET", f"/groups/{gid}")[1]["my_budget"] == "300.00"


def test_invalid_budgets(w):
    gid = w.gid
    for bad in ("abc", "-5", "0", "2000.01", "10.999", "", None, True, "NaN"):
        assert call(w.u("ananya"), "PUT", f"/groups/{gid}/me/budget", {"budget": bad})[0] == 400, bad


def test_admin_limit_validation(w):
    s, _ = call(w.u("admin"), "PUT", f"/groups/{w.gid}", {"default_budget": "3000", "max_budget": "2000"})
    assert s == 400
    assert call(w.u("ananya"), "PUT", f"/groups/{w.gid}", {"max_budget": "5000"})[0] == 403


def test_budget_not_exposed_in_member_lists(w):
    call(w.u("ananya"), "PUT", f"/groups/{w.gid}/me/budget", {"budget": "700"})
    for k in ("daksha", "harini"):
        _, r = call(w.u(k), "GET", f"/groups/{w.gid}/members")
        assert "700" not in str(r)


def test_wishlist_over_budget_warning(w):
    gid = w.gid
    call(w.u("ananya"), "PUT", f"/groups/{gid}/me/budget", {"budget": "300"})
    s, item = call(w.u("ananya"), "POST", f"/groups/{gid}/wishlist", {"name": "Earphones", "price": "700"})
    assert s == 201 and item["within_budget"] is False and "warning" in item
    s, item = call(w.u("ananya"), "POST", f"/groups/{gid}/wishlist", {"name": "Notebook", "price": "150"})
    assert item["within_budget"] is True
    assert call(w.u("ananya"), "POST", f"/groups/{gid}/wishlist", {"name": "x", "price": "-1"})[0] == 400
    assert call(w.u("ananya"), "POST", f"/groups/{gid}/wishlist", {"name": "x", "price": "1", "product_url": "javascript:alert(1)"})[0] == 400
