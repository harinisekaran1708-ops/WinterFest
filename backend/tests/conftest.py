import os
import sys
import tempfile

os.environ["APP_MODE"] = "local"
os.environ["LOCAL_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "db.json")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from common import database, localutil  # noqa: E402
from common.localutil import call, create_user  # noqa: E402


class World:
    """Super admin + group A (admin Harini, members Ananya, Daksha, Vithula) + group B with its own admin."""

    def __init__(self):
        self.call = call
        self.ids = {k: create_user(k, n, e, role) for k, n, e, role in localutil.DEMO_USERS}
        self.ids["other"] = create_user("other", "Other Admin", "other@winterfest.local")
        s, g = call(self.ids["admin"], "POST", "/groups", {"name": "Group A", "admin_email": "harini@winterfest.local"})
        assert s == 201, g
        self.gid = g["id"]
        for k in ("ananya", "daksha", "vithula"):
            assert call(self.ids["admin"], "POST", f"/groups/{self.gid}/members", {"email": f"{k}@winterfest.local"})[0] == 201
        s, g2 = call(self.ids["admin"], "POST", "/groups", {"name": "Group B", "admin_email": "other@winterfest.local"})
        self.gid2 = g2["id"]

    def u(self, key):
        return self.ids[key]

    def finalize_matching(self, by="harini"):
        assert call(self.u(by), "POST", f"/groups/{self.gid}/secret-santa/generate")[0] == 200
        assert call(self.u(by), "POST", f"/groups/{self.gid}/secret-santa/finalize")[0] == 200


@pytest.fixture
def w():
    outbox = os.path.join(os.path.dirname(os.environ["LOCAL_DB_PATH"]), "outbox.jsonl")
    if os.path.exists(outbox):
        os.remove(outbox)
    database.set_repo(database.LocalRepo(None))
    localutil._handler = None
    return World()
