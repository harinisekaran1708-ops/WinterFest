# Project overview

WinterFest is a multi-group planner. A **super admin** creates groups; each **group admin** runs one group; **participants** join with an invitation code (or by email invitation).

## Roles
* **Super admin** (Cognito group `SuperAdmins`): creates/deletes groups, assigns admins, manages every group, runs matching. Cannot read assignments.
* **Group admin**: manages members, budgets, events, UPI settings, payments review, announcements, trips; may run matching (can be disabled per group by the super admin). Limited to their own group(s).
* **Participant**: own budget, wishlist, diet, expenses, payments, potluck, votes; sees only their own recipient.

## Privacy design for Secret Santa
Assignments are stored as `GROUP#<id> / ASSIGN#<giver>`. The only endpoint that reads them is `GET /groups/{gid}/secret-santa/me` (and the recipient wishlist), keyed to the *caller's* id from the verified JWT, and only after the draw is **finalized**. Admin status/audit endpoints return counts only. The emergency "audited admin reveal" described in the brief is **deliberately not implemented**.

## Known limitations (read before demoing)
1. **Payment verification is manual.** UPI links/QRs cannot prove payment; no payment-gateway integration exists. This is by design for v1.
2. **SNS email needs subscription confirmation.** SNS can only email confirmed subscribers, so each user gets one "confirm subscription" email first; messages sent before confirming are not delivered. Amazon SES would remove this step (not implemented).
3. **Finalized draws are permanent** in the UI. There is no "authorized reset workflow" after finalization; that needs direct database access.
4. **Wishlist images are links**, not uploads (payment screenshots *do* use S3 uploads).
5. **Changing a member's email** updates the notification/contact email only; the Cognito login email is unchanged.
6. **Matching algorithm** draws uniformly among single-cycle arrangements (nobody can end up in a closed 2-person swap in groups of 3+). Every derangement is not equally likely.
7. **Settlement suggestions** use a greedy algorithm: balances are preserved exactly and at most (people − 1) transfers are produced, but this is not guaranteed to be the global minimum (that problem is NP-hard).
8. **Upload size limit (5 MB)** is enforced in the browser; S3 pre-signed PUT cannot enforce it server-side (use a pre-signed POST policy to harden).
9. **Not tested here:** an actual AWS deployment (no AWS account in the build environment), real SNS delivery, Amplify hosting, Cognito sign-up UI flow, and browser/UI automation. The AWS-facing code is covered by moto-based DynamoDB tests and a `cfn-lint`-clean template, but you must run the first real deploy yourself.
10. Local mode uses a JSON file as the database (single process, demo scale) and a demo-only HMAC token login. Never expose it publicly.
11. Rate limiting is API Gateway stage throttling only (no per-user limits / WAF).
12. Deleting a group does not delete its S3 proof files (they expire after 180 days via lifecycle rule).
