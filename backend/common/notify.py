"""Notifications via Amazon SNS (AWS) or an outbox file (local).

Privacy: each message is published with a `user_id` attribute and every
subscriber has a filter policy matching only their own id, so one person's
Secret Santa message is never delivered to anyone else.
"""
import json
import logging
import os

from . import config

log = logging.getLogger()
_sns = None


def _client():
    global _sns
    if _sns is None:
        import boto3

        _sns = boto3.client("sns")
    return _sns


def ensure_subscription(user_id, email):
    """Subscribe an email to the topic with a per-user filter. The user must
    click the confirmation link SNS emails them (SNS requirement)."""
    if config.LOCAL or not config.NOTIFICATIONS_ENABLED or not config.TOPIC_ARN or not email:
        return
    try:
        _client().subscribe(
            TopicArn=config.TOPIC_ARN, Protocol="email", Endpoint=email, ReturnSubscriptionArn=True,
            Attributes={"FilterPolicy": json.dumps({"user_id": [user_id]}), "FilterPolicyScope": "MessageAttributes"},
        )
    except Exception:
        log.exception("SNS subscribe failed")


def send(user_id, email, subject, message):
    """Send one message to one person. Returns True if handed to SNS/outbox."""
    if not config.NOTIFICATIONS_ENABLED or not email:
        return False
    message = f"{message}\n\nOpen WinterFest: {config.APP_URL}"
    if config.LOCAL:
        path = os.path.join(os.path.dirname(os.path.abspath(config.LOCAL_DB_PATH)), "outbox.jsonl")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps({"to": email, "user_id": user_id, "subject": subject, "message": message}) + "\n")
        return True
    if not config.TOPIC_ARN:
        return False
    try:
        _client().publish(
            TopicArn=config.TOPIC_ARN, Subject=" ".join(subject.split())[:99], Message=message,
            MessageAttributes={"user_id": {"DataType": "String", "StringValue": user_id}},
        )
        return True
    except Exception:
        log.exception("SNS publish failed")
        return False
