"""Data access layer.

One repository interface, two implementations:
  * LocalRepo  - JSON file on disk, used when APP_MODE=local (no AWS needed)
  * DynamoRepo - Amazon DynamoDB single-table design, used on AWS

Item shape: {"PK": ..., "SK": ..., "GSI1PK": optional, "GSI1SK": optional, ...attrs}
Money values are always stored as strings, never floats.
"""
import copy
import json
import os
import threading
from decimal import Decimal

from . import config


class Conflict(Exception):
    """Raised when a conditional write fails."""


class LocalRepo:
    def __init__(self, path):
        self.path = path
        self.lock = threading.RLock()
        self.data = {}
        if path and os.path.exists(path):
            with open(path) as f:
                self.data = json.load(f)

    def _save(self):
        if not self.path:
            return
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.data, f)
        os.replace(tmp, self.path)

    @staticmethod
    def _k(pk, sk):
        return f"{pk}||{sk}"

    def put(self, item, if_absent=False):
        with self.lock:
            k = self._k(item["PK"], item["SK"])
            if if_absent and k in self.data:
                raise Conflict()
            self.data[k] = copy.deepcopy(item)
            self._save()

    def get(self, pk, sk):
        with self.lock:
            return copy.deepcopy(self.data.get(self._k(pk, sk)))

    def query(self, pk, prefix=""):
        with self.lock:
            rows = [v for v in self.data.values() if v["PK"] == pk and v["SK"].startswith(prefix)]
            return copy.deepcopy(sorted(rows, key=lambda r: r["SK"]))

    def query_gsi1(self, gsi1pk):
        with self.lock:
            rows = [v for v in self.data.values() if v.get("GSI1PK") == gsi1pk]
            return copy.deepcopy(sorted(rows, key=lambda r: r.get("GSI1SK", "")))

    def delete(self, pk, sk):
        with self.lock:
            self.data.pop(self._k(pk, sk), None)
            self._save()

    def set_attrs(self, pk, sk, attrs, expect=None):
        with self.lock:
            item = self.data.get(self._k(pk, sk))
            if item is None:
                raise Conflict()
            for k, v in (expect or {}).items():
                if item.get(k) != v:
                    raise Conflict()
            item.update(copy.deepcopy(attrs))
            self._save()

    def clear(self):
        with self.lock:
            self.data = {}
            self._save()


def _plain(v):
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, list):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    return v


class DynamoRepo:
    def __init__(self, table=None):
        import boto3

        self.table = table or boto3.resource("dynamodb").Table(config.TABLE_NAME)

    def put(self, item, if_absent=False):
        from botocore.exceptions import ClientError

        kwargs = {"ConditionExpression": "attribute_not_exists(PK)"} if if_absent else {}
        try:
            self.table.put_item(Item=item, **kwargs)
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise Conflict()
            raise

    def get(self, pk, sk):
        r = self.table.get_item(Key={"PK": pk, "SK": sk})
        return _plain(r.get("Item"))

    def _paginate(self, **kwargs):
        items = []
        while True:
            r = self.table.query(**kwargs)
            items.extend(r.get("Items", []))
            if "LastEvaluatedKey" not in r:
                break
            kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]
        return [_plain(i) for i in items]

    def query(self, pk, prefix=""):
        from boto3.dynamodb.conditions import Key

        cond = Key("PK").eq(pk)
        if prefix:
            cond = cond & Key("SK").begins_with(prefix)
        return self._paginate(KeyConditionExpression=cond)

    def query_gsi1(self, gsi1pk):
        from boto3.dynamodb.conditions import Key

        return self._paginate(IndexName="GSI1", KeyConditionExpression=Key("GSI1PK").eq(gsi1pk))

    def delete(self, pk, sk):
        self.table.delete_item(Key={"PK": pk, "SK": sk})

    def set_attrs(self, pk, sk, attrs, expect=None):
        from botocore.exceptions import ClientError

        names, values, sets = {}, {}, []
        for i, (k, v) in enumerate(attrs.items()):
            names[f"#a{i}"], values[f":a{i}"] = k, v
            sets.append(f"#a{i} = :a{i}")
        conds = ["attribute_exists(PK)"]
        for i, (k, v) in enumerate((expect or {}).items()):
            names[f"#e{i}"], values[f":e{i}"] = k, v
            conds.append(f"#e{i} = :e{i}")
        try:
            self.table.update_item(
                Key={"PK": pk, "SK": sk},
                UpdateExpression="SET " + ", ".join(sets),
                ConditionExpression=" AND ".join(conds),
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=values,
            )
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise Conflict()
            raise


_repo = None


def get_repo():
    global _repo
    if _repo is None:
        _repo = LocalRepo(config.LOCAL_DB_PATH) if config.LOCAL else DynamoRepo()
    return _repo


def set_repo(repo):
    global _repo
    _repo = repo
