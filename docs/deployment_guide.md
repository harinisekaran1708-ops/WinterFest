# Deployment guide

## 1. Backend (SAM)
```bash
cd infrastructure
sam validate --lint
sam build                         # add --use-container if you lack Python 3.13
sam deploy --guided
```
If you add or change routes, run `python scripts/gen_template.py` first.

## 2. Test the deployed API
```bash
API=<ApiUrl>
curl -s $API/groups                      # 401 Unauthorized without a token: authorizer works
```
Note: the app client enables SRP only (more secure). For quick curl tests, sign in through the web app, copy the ID token from browser storage, and call `curl -H "Authorization: Bearer <token>" $API/users/me`.

## 3. Frontend on AWS Amplify Hosting
**Option A – drag and drop (fastest for a hackathon)**
```bash
cd frontend && npm install && npm run build      # produces dist/
```
Amplify console → *Create new app* → *Deploy without Git* → upload a ZIP of the **contents** of `dist/`. Note the URL (`https://<branch>.<id>.amplifyapp.com`).

**Option B – Git**: push this repo, Amplify → *Host web app* → connect repo, set app root `frontend`, build command `npm run build`, output `dist`, add the four `VITE_*` variables under *Environment variables*. Add a rewrite rule `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|woff2|ttf|map|json)$)([^.]+$)/>` → `/index.html` (200) so React Router routes work.

## 4. Lock down CORS and emails
Redeploy the backend with your Amplify URL:
```bash
sam deploy --parameter-overrides AppUrl=https://main.xxxx.amplifyapp.com AllowedOrigin=https://main.xxxx.amplifyapp.com
```
Also change `AllowedOrigins: ['*']` in the S3 CORS rule in `scripts/gen_template.py`, regenerate, and redeploy.

## 5. Go-live checklist
* First super admin created (aws_setup §3) and signed in.
* Create a group, add admin email, share the invite code.
* Each member confirms the SNS subscription email.
* Admin sets UPI details and sends a ₹1 test payment request; verify the full proof → verify flow.
* Run a draw on a test group and confirm emails go only to the right person.
