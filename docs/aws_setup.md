# AWS setup, step by step (beginner friendly)

You need an AWS account, the **AWS CLI**, the **SAM CLI** and Python 3.13 (or Docker for `--use-container`).
Everything below is created for you by `infrastructure/template.yaml`; this guide explains each piece so you can integrate or debug it.

## 1. Prepare your machine
1. Create an IAM user (or use IAM Identity Center) for deployment with permission to manage CloudFormation, Lambda, API Gateway, Cognito, DynamoDB, S3, SNS, IAM roles and EventBridge. For a hackathon account, `AdministratorAccess` on a *sandbox* account is simplest; do not use it in production.
2. `aws configure` → paste the access key, choose a region close to your users (e.g. `ap-south-1` Mumbai). Never commit keys.
3. Install SAM CLI: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html

## 2. Deploy the backend
```bash
cd infrastructure
sam build
sam deploy --guided      # stack name: winterfest, accept defaults, save to samconfig.toml
```
Keep the **Outputs**: `ApiUrl`, `UserPoolId`, `UserPoolClientId`, `TopicArn`, `ProofsBucketName`.

## 3. Cognito: create the first super admin
Users normally self-register in the app (email code verification). Make yourself super admin:
```bash
POOL=<UserPoolId>; EMAIL=you@example.com
aws cognito-idp admin-create-user --user-pool-id $POOL --username $EMAIL \
  --user-attributes Name=email,Value=$EMAIL Name=email_verified,Value=true Name=name,Value="Your Name" \
  --message-action SUPPRESS
aws cognito-idp admin-set-user-password --user-pool-id $POOL --username $EMAIL --password 'ChangeMe-12345' --permanent
aws cognito-idp admin-add-user-to-group --user-pool-id $POOL --username $EMAIL --group-name SuperAdmins
```
Sign out and in again so the new token contains `cognito:groups`. Anyone in `SuperAdmins` is a super admin.

## 4. DynamoDB, S3, API Gateway
Created automatically: table (on-demand, encrypted, point-in-time recovery), private S3 bucket (public access blocked, 180-day expiry), REST API stage `Prod` with Cognito authorizer and throttling (25 req/s, burst 50). After you know your Amplify URL, redeploy with it (step 6) so CORS is locked down; also edit the bucket CORS `AllowedOrigins` in the template to the same URL.

## 5. SNS email notifications
* The topic is created for you. Each user is subscribed automatically (with a per-user filter policy) the first time they sign in.
* **AWS requirement:** SNS emails each new subscriber a *Confirm subscription* link. Until they click it they receive nothing. Tell your group to confirm (check spam).
* SNS sandbox/limits: standard email via SNS has no sandbox, but sending quotas apply. For production-grade, templated mail use **Amazon SES** instead: replace `notify.send()` in `backend/common/notify.py` with an `ses.send_email` call (verify the sender, and in the SES sandbox verify recipient addresses too).
* Turn all notifications off with the `NotificationsEnabled=false` stack parameter.

## 6. UPI configuration
No AWS service is needed. Group admins open **Payments → UPI settings**, enter receiver name and UPI ID (format `name@bank`), purpose and default amount. The app builds `upi://pay?...` links and QR codes from that. Use a real UPI ID you control and test with a small amount. Verification is manual by design.

## 7. Frontend environment
Create `frontend/.env`:
```
VITE_AUTH_MODE=cognito
VITE_API_URL=<ApiUrl>
VITE_COGNITO_USER_POOL_ID=<UserPoolId>
VITE_COGNITO_CLIENT_ID=<UserPoolClientId>
```

## 8. Costs and cleanup
Everything is pay-per-use and fits the free tier for a hackathon. Remove it all with `sam delete` (empty the S3 bucket first) and delete the Amplify app.
