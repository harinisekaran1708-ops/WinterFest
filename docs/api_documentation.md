# API documentation

Base URL: `https://<api-id>.execute-api.<region>.amazonaws.com/Prod` (AWS) or `http://localhost:8000` (local).
All routes need `Authorization: Bearer <token>` except `/auth/*` (local mode only). Errors return `{"error": "message"}` with 400/401/403/404/409.
Money values are strings with 2 decimals. Group-scoped routes enforce membership; `admin` routes need group admin or super admin (see `docs/project_overview.md`).

| Lambda | Method | Path | Handler | Auth |
|---|---|---|---|---|
| users | GET | `/users/me` | `get_me` | JWT |
| users | PUT | `/users/me` | `update_me` | JWT |
| users | POST | `/auth/login` | `local_login` | public |
| users | POST | `/auth/register` | `local_register` | public |
| groups | GET | `/groups` | `list_groups` | JWT |
| groups | POST | `/groups` | `create_group` | JWT |
| groups | POST | `/groups/join` | `join_group` | JWT |
| groups | GET | `/groups/{gid}` | `get_group` | JWT |
| groups | PUT | `/groups/{gid}` | `update_group` | JWT |
| groups | DELETE | `/groups/{gid}` | `delete_group` | JWT |
| groups | POST | `/groups/{gid}/invite/rotate` | `rotate_invite` | JWT |
| groups | GET | `/groups/{gid}/members` | `list_members` | JWT |
| groups | POST | `/groups/{gid}/members` | `add_member` | JWT |
| groups | PUT | `/groups/{gid}/members/{uid}` | `update_member` | JWT |
| groups | DELETE | `/groups/{gid}/members/{uid}` | `remove_member` | JWT |
| groups | DELETE | `/groups/{gid}/pending/{email}` | `remove_pending` | JWT |
| groups | PUT | `/groups/{gid}/me/budget` | `set_my_budget` | JWT |
| groups | GET | `/groups/{gid}/events` | `list_events` | JWT |
| groups | POST | `/groups/{gid}/events` | `create_event` | JWT |
| groups | DELETE | `/groups/{gid}/events/{eid}` | `delete_event` | JWT |
| groups | GET | `/groups/{gid}/summary` | `summary` | JWT |
| groups | GET | `/groups/{gid}/export/{kind}` | `export_csv` | JWT |
| groups | GET | `/groups/{gid}/audit` | `list_audit` | JWT |
| secret_santa | POST | `/groups/{gid}/secret-santa/generate` | `generate` | JWT |
| secret_santa | POST | `/groups/{gid}/secret-santa/reset` | `reset` | JWT |
| secret_santa | POST | `/groups/{gid}/secret-santa/finalize` | `finalize` | JWT |
| secret_santa | GET | `/groups/{gid}/secret-santa/status` | `status` | JWT |
| secret_santa | GET | `/groups/{gid}/secret-santa/me` | `my_assignment` | JWT |
| wishlists | GET | `/groups/{gid}/wishlist` | `list_mine` | JWT |
| wishlists | POST | `/groups/{gid}/wishlist` | `add` | JWT |
| wishlists | GET | `/groups/{gid}/wishlist/recipient` | `recipient_list` | JWT |
| wishlists | PUT | `/groups/{gid}/wishlist/{iid}` | `update` | JWT |
| wishlists | DELETE | `/groups/{gid}/wishlist/{iid}` | `delete` | JWT |
| expenses | GET | `/groups/{gid}/expenses` | `list_expenses` | JWT |
| expenses | POST | `/groups/{gid}/expenses` | `create` | JWT |
| expenses | PUT | `/groups/{gid}/expenses/{eid}` | `update` | JWT |
| expenses | DELETE | `/groups/{gid}/expenses/{eid}` | `delete` | JWT |
| expenses | GET | `/groups/{gid}/balances` | `balances` | JWT |
| expenses | GET | `/groups/{gid}/settlements` | `settle` | JWT |
| payments | GET | `/groups/{gid}/upi` | `get_upi` | JWT |
| payments | PUT | `/groups/{gid}/upi` | `set_upi` | JWT |
| payments | GET | `/groups/{gid}/payments` | `list_payments` | JWT |
| payments | POST | `/groups/{gid}/payments` | `create_payment` | JWT |
| payments | POST | `/groups/{gid}/payments/request-all` | `request_all` | JWT |
| payments | POST | `/groups/{gid}/payments/upload-url` | `upload_url` | JWT |
| payments | POST | `/groups/{gid}/payments/remind` | `remind` | JWT |
| payments | POST | `/groups/{gid}/payments/{pid}/proof` | `submit_proof` | JWT |
| payments | POST | `/groups/{gid}/payments/{pid}/verify` | `verify` | JWT |
| payments | GET | `/groups/{gid}/payments/{pid}/proof-url` | `proof_url` | JWT |
| potluck | GET | `/groups/{gid}/potluck` | `list_items` | JWT |
| potluck | POST | `/groups/{gid}/potluck` | `add` | JWT |
| potluck | PUT | `/groups/{gid}/potluck/{pid}` | `update` | JWT |
| potluck | DELETE | `/groups/{gid}/potluck/{pid}` | `delete` | JWT |
| trips | GET | `/groups/{gid}/trips` | `list_trips` | JWT |
| trips | POST | `/groups/{gid}/trips` | `create` | JWT |
| trips | PUT | `/groups/{gid}/trips/{tid}` | `update` | JWT |
| trips | DELETE | `/groups/{gid}/trips/{tid}` | `delete` | JWT |
| trips | POST | `/groups/{gid}/trips/{tid}/vote` | `vote` | JWT |
| trips | POST | `/groups/{gid}/trips/{tid}/join` | `join` | JWT |
| notifications | GET | `/groups/{gid}/announcements` | `list_announcements` | JWT |
| notifications | POST | `/groups/{gid}/announcements` | `create` | JWT |
| notifications | DELETE | `/groups/{gid}/announcements/{aid}` | `delete` | JWT |

## Spec-to-route map
RegisterUser → Cognito sign-up + `GET /users/me` · CreateGroup → `POST /groups` · JoinGroup → `POST /groups/join` · AddParticipant/RemoveParticipant/UpdateParticipant → members routes · CreateEvent → `POST /groups/{gid}/events` · GenerateSecretSanta → `…/secret-santa/generate` · GetMySecretSantaAssignment → `…/secret-santa/me` · Wishlist routes · GetRecipientWishlist → `…/wishlist/recipient` · AddExpense → `POST …/expenses` · CalculateExpenseBalances → `GET …/balances` · GenerateSettlements → `GET …/settlements` · CreatePayment → `POST …/payments` · SubmitPaymentProof → `…/payments/{pid}/proof` · VerifyPayment → `…/payments/{pid}/verify` · GenerateUPIQRCode → `GET …/upi?amount=` · AddPotluckItem · CreateTrip · SendAnnouncement.

## Example
```bash
curl -H "Authorization: Bearer $TOKEN" "$API/groups/$GID/upi?amount=500"
```
Returns `{configured, upi_id, receiver_name, amount, uri, qr}` where `uri` is `upi://pay?pa=…&pn=…&am=500.00&cu=INR&tn=…` and `qr` is a PNG data URI.
