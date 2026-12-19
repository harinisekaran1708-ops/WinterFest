# WinterFest: Detailed AWS Integration Steps

Follow these in order. Every command is copy-paste ready. Total time: about 30-45 minutes.
The project already contains the AWS code and the infrastructure template; these steps connect it to **your** AWS account.

Services used: **IAM, Cognito, DynamoDB, Lambda, API Gateway, S3, SNS, EventBridge, Amplify Hosting** (all created by one SAM template, except Amplify).

---------------------------------------------------------------------

## PART 0: What you need

| Tool | Check it works | Install |
|---|---|---|
| AWS account | can sign in to console.aws.amazon.com | https://aws.amazon.com/free |
| AWS CLI v2 | `aws --version` | https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html |
| SAM CLI | `sam --version` | https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html |
| Python 3.13 (or Docker) | `python3 --version` | python.org (Docker lets you use `sam build --use-container` instead) |
| Node.js 18+ | `node --version` | nodejs.org |

---------------------------------------------------------------------

## PART 1: AWS account and credentials

1. Sign in to the AWS Console as the root user once, then open **IAM**.
2. **Turn on MFA** for the root user (Security credentials), then stop using root.
3. Create a deployment user: IAM → Users → Create user → name `winterfest-deployer`.
   * Hackathon / sandbox account: attach `AdministratorAccess`.
   * Stricter: attach CloudFormation, Lambda, API Gateway, Cognito, DynamoDB, S3, SNS, EventBridge, IAM (role creation), Amplify full-access policies.
4. Open the user → Security credentials → **Create access key** → "Command Line Interface".
5. On your computer:
   ```bash
   aws configure
   # AWS Access Key ID:     <paste>
   # AWS Secret Access Key: <paste>
   # Default region name:   ap-south-1      (Mumbai. Pick one region and use it everywhere)
   # Default output format: json
   aws sts get-caller-identity       # must print your account id
   ```
6. NEVER commit these keys or paste them in code. The project does not need them in any file.

---------------------------------------------------------------------

## PART 2: Deploy the backend (creates 8 services at once)

```bash
cd WinterFest/infrastructure
sam validate --lint
sam build                    # no Python 3.13? use:  sam build --use-container
sam deploy --guided
```
Answer the prompts:
* Stack Name: `winterfest`
* AWS Region: same region as Part 1
* Parameter AppUrl: press Enter for now (you will set it in Part 8)
* Parameter AllowedOrigin: press Enter (`*` for now, locked down in Part 8)
* Parameter NotificationsEnabled: `true`
* Confirm changes before deploy: `y`
* Allow SAM CLI IAM role creation: `y`
* Save arguments to samconfig.toml: `y`

When it finishes it prints **Outputs**. Copy these into a notepad:

| Output | You will use it for |
|---|---|
| `ApiUrl` | `VITE_API_URL` |
| `UserPoolId` | `VITE_COGNITO_USER_POOL_ID` and admin commands |
| `UserPoolClientId` | `VITE_COGNITO_CLIENT_ID` |
| `ProofsBucketName` | payment screenshots (already wired in) |
| `TopicArn` | SNS emails (already wired in) |
| `TableName` | DynamoDB (already wired in) |

Get them again any time:
```bash
aws cloudformation describe-stacks --stack-name winterfest --query "Stacks[0].Outputs" --output table
```

What was created for you (and how the code uses it):

| Service | Resource | How WinterFest uses it |
|---|---|---|
| Cognito | User pool + app client (no secret) + `SuperAdmins` group | sign-up, email verification, JWT tokens |
| API Gateway | REST API, stage `Prod`, Cognito authorizer, throttling 25 req/s | every `/groups/...` and `/users/...` call |
| Lambda | 9 functions + 1 reminder function, Python 3.13 | all business logic; env vars `TABLE_NAME`, `BUCKET_NAME`, `TOPIC_ARN`, `APP_URL`, `ALLOWED_ORIGIN` are injected automatically |
| DynamoDB | one table `PK`/`SK` + index `GSI1` | all data (see docs/database_schema.md) |
| S3 | private bucket | payment screenshots through 5-minute pre-signed URLs |
| SNS | topic `WinterFest` | per-person emails (Secret Santa, announcements, reminders) |
| EventBridge | daily schedule 03:30 UTC | event reminders the day before |

---------------------------------------------------------------------

## PART 3: Test the API is protected (Lambda + API Gateway + Cognito authorizer)

```bash
API=<ApiUrl from outputs>
curl -i $API/groups
```
Expected: `401 Unauthorized`. That proves the Cognito authorizer is guarding the API.
If you get `403 Missing Authentication Token`, your URL is missing `/Prod` or the path is wrong.

---------------------------------------------------------------------

## PART 4: Create your first Super Admin (Cognito)

```bash
POOL=<UserPoolId>
EMAIL=you@example.com          # use a real inbox you can read
aws cognito-idp admin-create-user --user-pool-id $POOL --username $EMAIL \
  --user-attributes Name=email,Value=$EMAIL Name=email_verified,Value=true Name=name,Value="Your Name" \
  --message-action SUPPRESS
aws cognito-idp admin-set-user-password --user-pool-id $POOL --username $EMAIL \
  --password 'ChangeMe-12345' --permanent
aws cognito-idp admin-add-user-to-group --user-pool-id $POOL --username $EMAIL --group-name SuperAdmins
```
Notes:
* Password policy: 10+ characters, upper, lower, number.
* Anyone in the `SuperAdmins` group is a super admin. Add more with the last command.
* Everyone else just clicks **Create an account** in the app and verifies by email code.
* If you add the group AFTER you already signed in, sign out and back in so the token contains the group.

Console alternative: Cognito → User pools → your pool → Users → Create user; then Groups → SuperAdmins → Add user to group.

---------------------------------------------------------------------

## PART 5: Connect the frontend to AWS

```bash
cd ../frontend
cp .env.example .env
```
Edit `frontend/.env` so it contains ONLY this (replace the values):
```
VITE_AUTH_MODE=cognito
VITE_API_URL=https://xxxxxxxx.execute-api.ap-south-1.amazonaws.com/Prod
VITE_COGNITO_USER_POOL_ID=ap-south-1_XXXXXXXXX
VITE_COGNITO_CLIENT_ID=xxxxxxxxxxxxxxxxxxxxxxxxxx
```
* No trailing slash on `VITE_API_URL`.
* These are public identifiers, not secrets. There is no secret in the frontend.

Test locally against real AWS:
```bash
npm install
npm run dev          # open http://localhost:5173
```
Sign in with the super admin from Part 4. Because the default `AllowedOrigin` is `*`, localhost works for now.
Create a group (My Groups → Create a group). Check DynamoDB: AWS Console → DynamoDB → Tables → your table → **Explore items**; you should see `GROUP#...` and `USER#...` items.

---------------------------------------------------------------------

## PART 6: Amazon SNS email notifications

How it works here: each user is auto-subscribed to the topic the first time they sign in, with a filter so they only receive messages addressed to them (Secret Santa privacy).

**You must do this, or no emails arrive:**
1. Every user receives an email from AWS Notifications: "AWS Notification - Subscription Confirmation".
2. They click **Confirm subscription** (check spam).
3. Verify: SNS console → Topics → WinterFest → Subscriptions → Status should be `Confirmed`.

Test it:
* Admin Panel → Announcements → post with "Also email every member" ticked. A confirmed user gets the email.
* Turn all email off any time: redeploy with `NotificationsEnabled=false`.

Limits: messages sent before someone confirms are NOT delivered. For hackathon demos, confirm all demo users first.

### Optional upgrade: Amazon SES (no confirmation step, nicer emails)
1. SES console → Verified identities → verify your sender email (and, while in the SES sandbox, each recipient email too).
2. In `backend/common/notify.py`, replace the body of `send()` for AWS mode with:
   ```python
   import boto3
   boto3.client("ses").send_email(
       Source="winterfest@yourdomain.com",
       Destination={"ToAddresses": [email]},
       Message={"Subject": {"Data": subject[:99]}, "Body": {"Text": {"Data": message}}})
   return True
   ```
3. Add to each function's `Policies` in `scripts/gen_template.py`:
   `- Statement: [{Effect: Allow, Action: ses:SendEmail, Resource: '*'}]`, then run `python scripts/gen_template.py` and `sam build && sam deploy`.

---------------------------------------------------------------------

## PART 7: UPI payments (no AWS service needed)

1. Sign in as group admin or super admin → **Payments → UPI settings**.
2. Enter receiver name, **your real UPI ID** (`name@bank`), purpose and default amount.
3. Test with a small amount (Rs 1): open Payments on your phone, tap **Pay via UPI** or scan the QR.
4. After paying, submit the transaction ID (and optional screenshot) as a participant, then verify as an admin.
Remember: the app never marks a payment verified automatically. An admin must check their bank/UPI app first.

Screenshot uploads use S3: the browser asks the API for a 5-minute pre-signed URL and uploads straight to the private bucket. If uploads fail, check Part 9 (S3 CORS).

---------------------------------------------------------------------

## PART 8: Host the frontend on AWS Amplify, then lock down CORS

### 8A. Build and upload (fastest)
```bash
cd frontend
npm run build                         # creates the dist/ folder
```
1. AWS Console → **AWS Amplify** → Create new app → **Deploy without Git**.
2. App name `winterfest`, branch `main`, method "Drag and drop".
3. ZIP the **contents** of `dist/` (so `index.html` is at the top level of the zip) and upload it.
4. Copy the URL, like `https://main.d1a2b3c4d5.amplifyapp.com`.
5. Amplify console → Hosting → **Rewrites and redirects** → Manage → add:
   * Source: `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|woff2|ttf|map|json)$)([^.]+$)/>`
   * Target: `/index.html`
   * Type: `200 (Rewrite)`
   (This makes page refreshes on `/payments` etc. work.)

### 8B. Git-based alternative
Push the repo to GitHub → Amplify → Host web app → pick repo → App root `frontend`, build command `npm run build`, output directory `dist` → add the four `VITE_*` environment variables → Save and deploy. Add the same rewrite rule.

### 8C. Lock down CORS and email links (do this once you have the Amplify URL)
```bash
cd infrastructure
sam deploy --parameter-overrides \
  AppUrl=https://main.d1a2b3c4d5.amplifyapp.com \
  AllowedOrigin=https://main.d1a2b3c4d5.amplifyapp.com \
  NotificationsEnabled=true
```
(No trailing slash.) `AppUrl` is the link placed in every email; `AllowedOrigin` is the only website allowed to call the API.

---------------------------------------------------------------------

## PART 9: Lock down S3 CORS (screenshots)

In `scripts/gen_template.py` find the line `AllowedOrigins: ['*']` and change it to your Amplify URL, e.g. `AllowedOrigins: ['https://main.d1a2b3c4d5.amplifyapp.com']`. Then:
```bash
python scripts/gen_template.py      # re-run from the project root
cd infrastructure && sam build && sam deploy
```
Symptoms of wrong CORS: the browser console shows a CORS error on the upload step of "Submit payment proof".

---------------------------------------------------------------------

## PART 10: Final acceptance test (about 10 minutes)

| # | Do this | Expected |
|---|---|---|
| 1 | Open the Amplify URL, sign in as super admin | Dashboard loads, no errors |
| 2 | My Groups → Create a group with a group-admin email | Group appears |
| 3 | Admin Panel → copy invitation code | 8-character code |
| 4 | Second browser/incognito: create an account, verify email code, join with the code | Joined |
| 5 | Add 2 more test members | Member list shows 3+ people |
| 6 | Each user confirms their SNS email | Subscriptions `Confirmed` |
| 7 | Secret Santa → Draw names → Finalise | Each person gets ONLY their own email |
| 8 | As a member: Secret Santa → Tap to reveal | Shows only their recipient |
| 9 | Payments → UPI settings → Request from everyone (Rs 1) | Each member sees a pending payment |
| 10 | Member submits transaction ID + screenshot; admin verifies | Status moves Submitted → Verified |
| 11 | Expenses → add a shared expense | Balances and "Who pays whom" update |
| 12 | Admin Panel → export CSV | File downloads |

---------------------------------------------------------------------

## PART 11: Troubleshooting

| Problem | Cause and fix |
|---|---|
| `401` on every call after signing in | `VITE_API_URL` wrong (needs `/Prod`, no trailing slash) or `VITE_COGNITO_*` values mixed up. Restart `npm run dev` after editing `.env`. |
| CORS error in browser | Part 8C: set `AllowedOrigin` to your exact site URL (scheme included, no trailing slash). |
| "Not a super admin" behaviour | Add user to `SuperAdmins` (Part 4), then sign out and in. |
| Verification email never arrives | Cognito default email sender is limited (about 50/day) and can land in spam. Check spam; for more volume configure SES in the User Pool. |
| No SNS emails | Subscription not confirmed (Part 6), or `NotificationsEnabled=false`. |
| `sam build` fails | Use `sam build --use-container` (needs Docker) or install Python 3.13. |
| Lambda `Internal server error` | Read logs: `sam logs --stack-name winterfest --name GroupsFunction --tail` or CloudWatch → Log groups → `/aws/lambda/winterfest-...`. |
| Refreshing a page gives 404 on Amplify | Add the rewrite rule from Part 8A. |
| Added a new API route | Run `python scripts/gen_template.py`, then `sam build && sam deploy`. |
| `AccessDenied` on deploy | Your IAM user lacks a permission (Part 1). |

---------------------------------------------------------------------

## PART 12: Cost control and cleanup

* Everything is pay-per-use. A hackathon-scale demo should stay inside the AWS Free Tier.
* Create a budget alert: Billing → Budgets → Create budget → Rs/USD 5.
* To delete everything:
  ```bash
  aws s3 rm s3://<ProofsBucketName> --recursive
  sam delete --stack-name winterfest
  ```
  Then delete the Amplify app in its console.

---------------------------------------------------------------------

## Security reminders for your submission
* Never commit `.env`, `samconfig.toml` or AWS keys (already in `.gitignore`).
* Demo accounts (`*@winterfest.local`, password `Winter@2026`) exist ONLY in local mode. They do not exist on AWS.
* Say honestly in your demo: payments are verified manually by an admin, not by the bank.
