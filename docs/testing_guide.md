# Testing guide

```bash
cd backend
pip install -r requirements-dev.txt
pytest -v
```
Tests run the real handlers in-process against the local repository; `test_dynamo_repo.py` runs the repository contract and a full flow against **moto**-mocked DynamoDB (skipped if moto is not installed).

| File | Covers |
|---|---|
| `test_secret_santa.py` | 2…25 participants, no self-assignment, no duplicate recipients, everyone assigned, one-time generation, reset/finalize rules, privacy from super admin and audit log, one private email per person, wishlist visible only to giver |
| `test_budget.py` | personal budget vs admin default, min/max limits, invalid values (negative, zero, NaN, >2dp, bool), no budget leakage in member lists, over-budget wishlist warning, URL scheme validation |
| `test_expenses.py` | equal/custom/percent split exactness, settlement preserves balances, duplicate-submission protection, invalid amounts/payers/participants/categories, unauthorised edit/delete |
| `test_payments.py` | UPI ID validation, URI/QR output, submit/verify/reject/resubmit, duplicate txn ids, access isolation, admin cannot self-verify, screenshot key ownership |
| `test_authorization.py` | 401s, participant vs admin APIs, cross-group isolation, admin-assignment rules, invite code and pending invite, CSV injection guard, potluck duplicates, trips and announcements |
| `test_dynamo_repo.py` | DynamoDB repository contract, conditional writes, GSI, end-to-end flow on DynamoDB |

Manual UI checklist: sign in as each demo role; Admin Panel hidden for participants; draw → finalize → reveal as two different users; add expense with each split type; create a payment request, submit proof as a participant, review as an admin; vote in a trip; resize to phone width.
