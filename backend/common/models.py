import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id():
    return str(uuid.uuid4())


def D(value):
    return Decimal(str(value))


def q(value):
    """Quantise to 2 decimal places (paise)."""
    return D(value).quantize(CENT, rounding=ROUND_HALF_UP)


def fmt(value):
    """Money is stored and transmitted as a 2-decimal string (never a float)."""
    return str(q(value))
