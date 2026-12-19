"""Pure expense maths (Decimal only). Fully unit tested."""
from decimal import Decimal

from .models import CENT, q
from .response import ApiError


def split(amount, participants, mode="equal", data=None):
    """Return {user_id: Decimal share}. Shares always sum exactly to `amount`."""
    amount = q(amount)
    ids = sorted(set(participants))
    if not ids:
        raise ApiError(400, "Choose at least one participant")
    data = data or {}
    if mode == "equal":
        base = (amount / len(ids)).quantize(CENT, rounding="ROUND_DOWN")
        shares = {u: base for u in ids}
        leftover = int((amount - base * len(ids)) / CENT)
        for u in ids[:leftover]:
            shares[u] += CENT
        return shares
    if set(data) != set(ids):
        raise ApiError(400, "Provide a value for every selected participant")
    try:
        vals = {u: Decimal(str(data[u])) for u in ids}
    except Exception:
        raise ApiError(400, "Split values must be numbers")
    if any(v < 0 or not v.is_finite() for v in vals.values()):
        raise ApiError(400, "Split values cannot be negative")
    if mode == "custom":
        shares = {u: q(v) for u, v in vals.items()}
        if sum(shares.values()) != amount:
            raise ApiError(400, f"Custom amounts must add up to {amount}")
        return shares
    if mode == "percent":
        if sum(vals.values()) != Decimal(100):
            raise ApiError(400, "Percentages must add up to 100")
        shares = {u: (amount * v / 100).quantize(CENT, rounding="ROUND_DOWN") for u, v in vals.items()}
        leftover = int((amount - sum(shares.values())) / CENT)
        for u in sorted(ids, key=lambda x: vals[x], reverse=True)[:leftover]:
            shares[u] += CENT
        return shares
    raise ApiError(400, "split_type must be equal, custom or percent")


def balances(expenses):
    """net > 0 means the person should receive money; net < 0 means they owe."""
    out = {}
    for e in expenses:
        amt = q(e["amount"])
        row = out.setdefault(e["payer_id"], {"paid": Decimal(0), "owed": Decimal(0)})
        row["paid"] += amt
        for u, s in e["shares"].items():
            out.setdefault(u, {"paid": Decimal(0), "owed": Decimal(0)})["owed"] += q(s)
    for r in out.values():
        r["net"] = r["paid"] - r["owed"]
    return out


def settlements(net):
    """Greedy settlement: repeatedly match the largest debtor with the largest
    creditor. Produces at most (people - 1) payments and preserves every balance."""
    cred = sorted([[u, v] for u, v in net.items() if v > 0], key=lambda x: -x[1])
    debt = sorted([[u, -v] for u, v in net.items() if v < 0], key=lambda x: -x[1])
    out = []
    while debt and cred:
        debt.sort(key=lambda x: -x[1])
        cred.sort(key=lambda x: -x[1])
        pay = min(debt[0][1], cred[0][1])
        out.append({"from": debt[0][0], "to": cred[0][0], "amount": q(pay)})
        debt[0][1] -= pay
        cred[0][1] -= pay
        debt = [d for d in debt if d[1] > 0]
        cred = [c for c in cred if c[1] > 0]
    return out
