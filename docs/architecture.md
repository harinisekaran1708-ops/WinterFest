# Architecture

## Request flow
1. User signs in with **Cognito** (SRP, email verified). The browser keeps the ID token.
2. Every API call sends `Authorization: Bearer <ID token>` to **API Gateway**; the Cognito authorizer validates signature/expiry.
3. The **Lambda** reads identity only from `event.requestContext.authorizer.claims` (`sub`, `email`, `cognito:groups`). User ids in request bodies are never trusted.
4. `common/access.py` checks group membership and role for every group-scoped route (group isolation).
5. Data goes to **DynamoDB** through `common/database.py`, one interface with a `DynamoRepo` (AWS) and a `LocalRepo` (local).

## Code layout
* `backend/common/` – `auth.py` (claims / local demo tokens), `database.py`, `validators.py`, `response.py`, `router.py`, `access.py` (authorization + audit), `notify.py` (SNS / outbox), `splitter.py` (money maths).
* `backend/functions/<domain>/handler.py` – each file defines `ROUTES` and a Lambda `handler`.
* `scripts/gen_template.py` builds `infrastructure/template.yaml` from those `ROUTES`.
* `backend/local_server.py` – serves the same routes over HTTP for local dev.

## Security controls
Cognito JWT authorizer · role + group checks on every route · strict input validation (Decimal money, URL scheme allow-list, UPI/txn regex) · least-privilege per-function IAM (S3/SNS only where needed) · private encrypted S3 with 5-minute pre-signed URLs and key-prefix checks · audit log of admin actions (never records assignments) · CSV formula-injection guard · no secrets in the frontend · API throttling · security headers and `no-store` on API responses · duplicate transaction-ID and duplicate-expense protection · admins cannot verify their own payment.

## Notifications privacy
Each SNS message carries a `user_id` attribute; every email subscription has a filter policy `{"user_id": ["<that user>"]}`. A message for Ananya is therefore never delivered to Daksha's subscription.
