
import os

os.environ["APP_MODE"] = "local"

from common.database import get_repo

repo = get_repo()

user_id = "u-daksha"

# Update Zoya's user profile
repo.set_attrs(
    f"USER#{user_id}",
    "PROFILE",
    {"name": "Zoya"}
)

# Update her name in every group
groups = repo.query(f"USER#{user_id}", "GROUP#")

for group in groups:
    group_id = group["group_id"]

    repo.set_attrs(
        f"GROUP#{group_id}",
        f"MEMBER#{user_id}",
        {"name": "Zoya"}
    )

print("Successfully updated Daksha to Zoya!")
