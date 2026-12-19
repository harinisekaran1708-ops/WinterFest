"""Runs the same repository contract against a mocked DynamoDB (needs moto)."""
import os

import pytest

pytest.importorskip("moto")
import boto3  # noqa: E402
from moto import mock_aws  # noqa: E402

from common.database import Conflict, DynamoRepo  # noqa: E402


@pytest.fixture
def repo():
    os.environ.setdefault("AWS_DEFAULT_REGION", "ap-south-1")
    os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
    os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")
    with mock_aws():
        ddb = boto3.resource("dynamodb")
        table = ddb.create_table(
            TableName="WinterFest", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "PK", "KeyType": "HASH"}, {"AttributeName": "SK", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": n, "AttributeType": "S"} for n in ("PK", "SK", "GSI1PK", "GSI1SK")],
            GlobalSecondaryIndexes=[{"IndexName": "GSI1", "Projection": {"ProjectionType": "ALL"},
                                     "KeySchema": [{"AttributeName": "GSI1PK", "KeyType": "HASH"}, {"AttributeName": "GSI1SK", "KeyType": "RANGE"}]}])
        yield DynamoRepo(table)


def test_contract(repo):
    repo.put({"PK": "GROUP#1", "SK": "META", "GSI1PK": "GROUP", "GSI1SK": "t", "amount": "10.00", "n": 3, "ss_status": "none"})
    repo.put({"PK": "GROUP#1", "SK": "MEMBER#a", "name": "A"})
    assert repo.get("GROUP#1", "META")["n"] == 3 and isinstance(repo.get("GROUP#1", "META")["n"], int)
    assert [r["SK"] for r in repo.query("GROUP#1", "MEMBER#")] == ["MEMBER#a"]
    assert len(repo.query_gsi1("GROUP")) == 1
    with pytest.raises(Conflict):
        repo.put({"PK": "GROUP#1", "SK": "MEMBER#a"}, if_absent=True)
    repo.set_attrs("GROUP#1", "META", {"ss_status": "generated"}, expect={"ss_status": "none"})
    with pytest.raises(Conflict):  # second concurrent generate loses
        repo.set_attrs("GROUP#1", "META", {"ss_status": "generated"}, expect={"ss_status": "none"})
    repo.delete("GROUP#1", "MEMBER#a")
    assert repo.get("GROUP#1", "MEMBER#a") is None


def test_full_api_on_dynamo(repo):
    from common import database, localutil
    from common.localutil import call, create_user

    database.set_repo(repo)
    localutil._handler = None
    try:
        admin = create_user("admin", "Admin", "admin@x.com", "super_admin")
        a, b = create_user("a", "A", "a@x.com"), create_user("b", "B", "b@x.com")
        s, g = call(admin, "POST", "/groups", {"name": "G"})
        assert s == 201
        for e in ("a@x.com", "b@x.com"):
            assert call(admin, "POST", f"/groups/{g['id']}/members", {"email": e})[0] == 201
        assert call(admin, "POST", f"/groups/{g['id']}/secret-santa/generate")[0] == 200
        assert call(admin, "POST", f"/groups/{g['id']}/secret-santa/generate")[0] == 409
        assert call(admin, "POST", f"/groups/{g['id']}/secret-santa/finalize")[0] == 200
        assert call(a, "GET", f"/groups/{g['id']}/secret-santa/me")[1]["recipient"]["name"] == "B"
        assert len(call(admin, "GET", "/groups")[1]["groups"]) == 1
    finally:
        database.set_repo(None)
