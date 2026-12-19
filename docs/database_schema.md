# DynamoDB schema (single table `PK`/`SK`, index `GSI1`)

Money is stored as 2-decimal **strings** (converted with `Decimal`). IDs are UUIDv4. Timestamps are ISO 8601 UTC.

| Entity | PK | SK | Notes |
|---|---|---|---|
| Users | `USER#<sub>` | `PROFILE` | name, email, diet, diet_notes |
| User→Group link (GroupMembers, user side) | `USER#<sub>` | `GROUP#<gid>` | "my groups" |
| Email lookup | `EMAIL#<email>` | `USER` | find user by email |
| Groups | `GROUP#<gid>` | `META` | budgets, UPI config, `ss_status`, invite code. `GSI1PK=GROUP` lists all groups |
| GroupMembers | `GROUP#<gid>` | `MEMBER#<uid>` | role, active, personal budget |
| Pending invites | `GROUP#<gid>` / `PENDING#<email>` and `PENDING#<email>` / `GROUP#<gid>` | | converted on first sign-in |
| Invite code | `INVITE#<code>` | `META` | → group id |
| Events | `GROUP#<gid>` | `EVENT#<id>` | |
| SecretSantaAssignments | `GROUP#<gid>` | `ASSIGN#<giver>` | `receiver_id`; readable only by giver after finalize |
| Wishlists | `GROUP#<gid>` | `WISH#<owner>#<itemid>` | prefix query = one person's list |
| Expenses (+ExpenseSplits) | `GROUP#<gid>` | `EXP#<id>` | `shares` map holds the splits |
| Idempotency keys | `GROUP#<gid>` | `EXPKEY#<request_id>` | blocks double submit |
| Payments | `GROUP#<gid>` | `PAY#<id>` | status machine |
| Txn uniqueness | `GROUP#<gid>` | `TXN#<TXNID>` | conditional put |
| PotluckItems | `GROUP#<gid>` | `POT#<id>` | |
| Trips | `GROUP#<gid>` | `TRIP#<id>` | |
| TripVotes | `GROUP#<gid>` | `VOTE#<tripid>#<uid>` | one vote per user |
| Announcements | `GROUP#<gid>` | `ANN#<id>` | |
| Audit log | `GROUP#<gid>` | `AUDIT#<ts>#<id>` | |

## Access patterns
List my groups → query `USER#<me>`/`GROUP#`. List members → query `GROUP#<gid>`/`MEMBER#`. A person's wishlist → `WISH#<uid>#`. All groups (super admin, reminders) → GSI1 `GROUP`. Every group-scoped list is a single partition query, so deleting a group is one partition sweep.
