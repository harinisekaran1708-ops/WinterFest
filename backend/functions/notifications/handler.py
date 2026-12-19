"""Announcements and scheduled event reminders."""
from datetime import date, timedelta

from common import notify, validators as v
from common.access import access, audit, gpk, members, names, repo
from common.models import new_id, now
from common.response import ApiError
from common.router import make_handler


def list_announcements(req):
    g, _, _ = access(req, req.params["gid"])
    rows = sorted(repo().query(gpk(g["id"]), "ANN#"), key=lambda a: a["created_at"], reverse=True)
    return {"announcements": [{k: a[k] for k in ("id", "title", "body", "author_name", "created_at")} for a in rows]}


def create(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    aid = new_id()
    item = {"PK": gpk(g["id"]), "SK": f"ANN#{aid}", "id": aid, "title": v.text(req.body, "title", max_len=100),
            "body": v.text(req.body, "body", max_len=1500), "author_name": req.user["name"], "created_at": now()}
    repo().put(item)
    sent = 0
    if req.body.get("notify", True):
        for m in members(g["id"], active_only=True):
            sent += 1 if notify.send(m["user_id"], m.get("email"), f"{g['name']}: {item['title']}", item["body"]) else 0
    audit(g["id"], req.user, "announcement.create", {"title": item["title"], "emailed": sent})
    return 201, {"id": aid, "emailed": sent}


def delete(req):
    g, _, _ = access(req, req.params["gid"], admin=True)
    repo().delete(gpk(g["id"]), f"ANN#{req.params['aid']}")
    return {"deleted": True}


def scheduled_reminders(event=None, context=None):
    """EventBridge (daily): remind members about events happening tomorrow."""
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    sent = 0
    for g in repo().query_gsi1("GROUP"):
        for e in repo().query(gpk(g["id"]), "EVENT#"):
            if e["date"] == tomorrow:
                for m in members(g["id"], active_only=True):
                    sent += 1 if notify.send(m["user_id"], m.get("email"), f"Tomorrow: {e['name']}", f"{e['name']} ({g['name']}) is tomorrow. {e.get('location', '')}") else 0
    return {"sent": sent}


ROUTES = [("GET", "/groups/{gid}/announcements", list_announcements), ("POST", "/groups/{gid}/announcements", create),
          ("DELETE", "/groups/{gid}/announcements/{aid}", delete)]
handler = make_handler(ROUTES)
