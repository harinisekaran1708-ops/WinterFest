"""Create WinterFest_Secret_Santa_Planner.zip (no node_modules, venvs, secrets or caches).
Usage: python scripts/create_zip.py"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), "WinterFest_Secret_Santa_Planner.zip")
SKIP_DIRS = {"node_modules", "dist", "__pycache__", ".pytest_cache", ".venv", "venv", ".aws-sam", ".local", ".git"}
SKIP_FILES = {".env", ".env.local", "samconfig.toml", ".DS_Store"}

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f in SKIP_FILES or f.endswith((".pyc", ".zip")):
                continue
            full = os.path.join(base, f)
            z.write(full, os.path.join("WinterFest", os.path.relpath(full, ROOT)))
print("Created", OUT)
