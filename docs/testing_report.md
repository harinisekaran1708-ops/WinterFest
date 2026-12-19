# Test report

Run date: 2026-12-16 · Python 3.12.3 (build sandbox; project targets 3.13) · pytest + moto

Result: **30 passed, 0 failed**

```
tests/test_authorization.py::test_unauthenticated_and_bad_token PASSED
tests/test_authorization.py::test_participant_cannot_use_admin_apis PASSED
tests/test_authorization.py::test_group_admin_cannot_touch_other_group PASSED
tests/test_authorization.py::test_only_super_admin_assigns_admin_and_deletes PASSED
tests/test_authorization.py::test_join_with_invite_code_and_pending_invite PASSED
tests/test_authorization.py::test_csv_export_neutralises_formulas PASSED
tests/test_authorization.py::test_potluck_trips_announcements PASSED
tests/test_budget.py::test_individual_budget_within_limits PASSED
tests/test_budget.py::test_invalid_budgets PASSED
tests/test_budget.py::test_admin_limit_validation PASSED
tests/test_budget.py::test_budget_not_exposed_in_member_lists PASSED
tests/test_budget.py::test_wishlist_over_budget_warning PASSED
tests/test_dynamo_repo.py::test_contract PASSED
tests/test_dynamo_repo.py::test_full_api_on_dynamo PASSED
tests/test_expenses.py::test_equal_split_exact PASSED
tests/test_expenses.py::test_custom_and_percent PASSED
tests/test_expenses.py::test_settlements_preserve_balances PASSED
tests/test_expenses.py::test_api_balances_and_duplicates PASSED
tests/test_expenses.py::test_invalid_expenses PASSED
tests/test_expenses.py::test_unauthorized_modification PASSED
tests/test_payments.py::test_upi_config_validation_and_qr PASSED
tests/test_payments.py::test_submit_verify_reject PASSED
tests/test_payments.py::test_duplicate_transaction_id_and_isolation PASSED
tests/test_payments.py::test_admin_cannot_verify_own_payment PASSED
tests/test_payments.py::test_screenshot_reference_must_belong_to_user PASSED
tests/test_secret_santa.py::test_matching_properties_many_sizes PASSED
tests/test_secret_santa.py::test_two_participants_swap PASSED
tests/test_secret_santa.py::test_full_flow_privacy PASSED
tests/test_secret_santa.py::test_individual_notifications PASSED
tests/test_secret_santa.py::test_wishlist_visible_only_to_giver PASSED
============================== 30 passed in 7.15s ==============================
```

## Also verified
* `npm run build` (Vite production build) succeeds.
* `cfn-lint infrastructure/template.yaml` reports no errors (62 → 60 deployed API routes; the 2 `/auth/*` routes exist only in local mode).
* Local server smoke test: seeded demo data, demo login, `GET /groups` returned the seeded group.

* HTTP end-to-end run against the unzipped package's local server: login, pending payment, screenshot upload (PUT) and download (bytes identical), proof submission, a different participant blocked from the screenshot (404), admin verification, Secret Santa draw and finalise, recipient reveal, recipient wishlist, CSV export and UPI URI generation all behaved as expected.

## Not verified (honest list)
* No real AWS deployment, Cognito sign-up/verification email, SNS delivery, S3 pre-signed upload, or Amplify hosting was exercised: there is no AWS account in the build environment.
* No browser/UI automation or visual QA was run; the React UI compiles but has not been clicked through.
* Python 3.13 runtime not tested (3.12 used).
