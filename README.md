# ❄️ WinterFest – Secret Santa & Winter Party Group Planner

Plan Secret Santa, winter potlucks, shared expenses, UPI payments and a New Year trip for a hostel group, in one app instead of many WhatsApp groups.

* **Stack:** React + Vite + Tailwind · Python 3.13 on AWS Lambda · API Gateway · Cognito · DynamoDB · SNS · S3 · Amplify Hosting
* **Two modes:** run **locally with zero AWS** (demo login, JSON-file database, outbox file instead of SNS) or deploy the **same code** to AWS with one SAM template.

## Problem and objectives
Hostel students juggle separate chats for gift draws, party money, food and trips. WinterFest gives each group one private space with: a fair, private Secret Santa draw; flexible budgets; wishlists; shared expense splitting with minimal settlements; UPI QR/link payments with admin-verified proof; potluck and trip planners; announcements and email notifications.

## Features (what is implemented)
| Area | Status |
|---|---|
| Roles: Super Admin / Group Admin / Participant, group isolation, JWT identity from Cognito claims | ✅ |
| Dynamic budgets (admin default + min/max, per-person override, over-budget warnings, budgets never listed to other members) | ✅ |
| Secret Santa: CSPRNG single-cycle matching, atomic lock, reset before finalize, per-person SNS email, **no admin can read assignments** | ✅ |
| Wishlists (CRUD, price/priority/category, image & product links, purchased flag, budget check) | ✅ (images are links, not uploads) |
| Expenses: equal / custom / percent split, balances, settlement suggestions, idempotent create | ✅ |
| UPI: configurable ID, standard `upi://pay` URI, QR (PNG) + download, "Pay via UPI", proof (txn ID + screenshot via S3 pre-signed URL), manual verification, 5 statuses | ✅ |
| Potluck (diet tags, allergens, duplicate-dish warning), Trips (plans, voting, join, spend vs budget) | ✅ |
| Announcements + email, daily event reminders, CSV export, audit log | ✅ |
| Infrastructure as code (SAM), local mode, seed data, tests | ✅ |

See **docs/project_overview.md → Known limitations** for the honest list of what is *not* done.

## Architecture
```
 Browser (React on Amplify) ──JWT──▶ API Gateway (Cognito authorizer, throttling)
                                       │
            ┌───────── Lambda (Python 3.13): users · groups · secret_santa · wishlists ·
            │                               expenses · payments · potluck · trips · notifications
            ▼
   DynamoDB (single table + GSI1)   S3 (payment proofs, pre-signed URLs)   SNS (per-user filtered email)
```
Details: `docs/architecture.md`.

## Quick start (local, no AWS account)
Needs Python 3.12+ (3.13 recommended) and Node 18+.

```bash
# 1. Backend API on http://localhost:8000
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python local_server.py                                   # auto-seeds demo data on first run

# 2. Frontend on http://localhost:5173  (new terminal)
cd frontend
cp .env.example .env
npm install
npm run dev
```
Open http://localhost:5173 and use the demo buttons on the sign-in page.

**Demo accounts (LOCAL MODE ONLY – never use in production).** Password for all: `Winter@2026`

| Account | Role |
|---|---|
| admin@winterfest.local | Super admin |
| harini@winterfest.local | Group admin |
| ananya@ / daksha@ / vithula@winterfest.local | Participants |

Try this demo flow: sign in as Harini → Secret Santa → *Draw names* → *Finalise* → sign in as Ananya → *Tap to reveal*. Emails land in `backend/.local/outbox.jsonl`.

## Run the tests
```bash
cd backend && pytest -v        # 30 tests, includes DynamoDB tests against moto
```

## Deploy to AWS
**Full step-by-step guide: [`AWS_INTEGRATION_STEPS.md`](AWS_INTEGRATION_STEPS.md)** (accounts, Cognito, API, SNS, S3, UPI, Amplify, CORS, acceptance test, troubleshooting).

Short version (full beginner guide: `docs/aws_setup.md` and `docs/deployment_guide.md`):
```bash
aws configure                              # once
cd infrastructure
sam build && sam deploy --guided           # note the Outputs it prints
# create the first super admin (see docs/aws_setup.md §3), then
cd ../frontend && cp .env.example .env     # fill VITE_AUTH_MODE=cognito + the 3 output values
npm install && npm run build               # upload dist/ to Amplify (docs/deployment_guide.md §3)
```

## Environment variables
Backend (set by the SAM template): `APP_MODE`, `TABLE_NAME`, `BUCKET_NAME`, `TOPIC_ARN`, `APP_URL`, `ALLOWED_ORIGIN`, `NOTIFICATIONS_ENABLED`.
Local-only: `LOCAL_DB_PATH`, `LOCAL_AUTH_SECRET`, `LOCAL_BASE_URL`, `PORT`.
Frontend: `VITE_AUTH_MODE` (`local`|`cognito`), `VITE_API_URL`, `VITE_COGNITO_USER_POOL_ID`, `VITE_COGNITO_CLIENT_ID`. No secrets live in the frontend.

## Troubleshooting
* **Sign-in says "Please sign in" in AWS mode** – `VITE_API_URL` must end in `/Prod` with no trailing slash and the user must have verified their email.
* **CORS error** – redeploy with `AllowedOrigin` set to your exact Amplify URL (no trailing slash).
* **No emails** – SNS email subscribers must click the confirmation email first (`docs/aws_setup.md` §5).
* **`sam build` fails on Python 3.13** – install Python 3.13 or use `sam build --use-container`.
* **Port in use** – `PORT=8001 python local_server.py` and update `VITE_API_URL`.

## Screenshots
_Add screenshots here: `docs/screenshots/login.png`, `dashboard.png`, `secret-santa.png`, `payments.png`._
