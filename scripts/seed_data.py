"""Seed demo data into the LOCAL database.  Usage: cd backend && python ../scripts/seed_data.py
Demo accounts (password Winter@2026 for all, LOCAL MODE ONLY):
  admin@winterfest.local (super admin), harini@ (group admin), ananya@, daksha@, vithula@  (@winterfest.local)"""
import os
import sys

os.environ.setdefault("APP_MODE", "local")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))
from common import localutil  # noqa: E402

print("Seeded." if localutil.seed() else "Demo data already exists; nothing to do.")
