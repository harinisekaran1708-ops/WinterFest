
import os
os.environ["APP_MODE"] = "local"

from common.database import get_repo
from common import config

repo = get_repo()

user_id = "u-daksha"
new_name = "Zoya"

print("Database:", config.LOCAL_DB_PATH)

# 1. Find and update the user profile
profile = repo.get(f"USER#{user_id}", "PROFILE")

if not profile:
    print("ERROR: Daksha's user profile was not found.")
    raise SystemExit(1)

repo.set_attrs(
    f"USER#{user_id}",
    "PROFILE",
    {"name": new_name}
)

print("User profile updated.")

# 2. Find all groups and update membership records
group_rows = repo.query_gsi1("GROUP")
updated = 0

for group in group_rows:
    group_id = group["id"]
    member_key = f"MEMBER#{user_id}"

    member = repo.get(f"GROUP#{group_id}", member_key)

    if member:
        repo.set_attrs(
            f"GROUP#{group_id}",
            member_key,
            {"name": new_name}
        )
        updated += 1
        print("Updated group:", group.get("name", group_id))

print("Updated group memberships:", updated)

# 3. Verify profile
check = repo.get(f"USER#{user_id}", "PROFILE")

print("\nFinal verification:")
print("User name:", check["name"])
print("Email:", check["email"])

print("\nZoya database update completed!")
