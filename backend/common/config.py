"""Runtime configuration. Everything comes from environment variables."""
import os

APP_MODE = os.environ.get("APP_MODE", "aws").lower()  # "local" or "aws"
LOCAL = APP_MODE == "local"
TABLE_NAME = os.environ.get("TABLE_NAME", "WinterFest")
BUCKET_NAME = os.environ.get("BUCKET_NAME", "")
TOPIC_ARN = os.environ.get("TOPIC_ARN", "")
APP_URL = os.environ.get("APP_URL", "http://localhost:5173")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
NOTIFICATIONS_ENABLED = os.environ.get("NOTIFICATIONS_ENABLED", "true").lower() == "true"
# Local mode only
LOCAL_DB_PATH = os.environ.get("LOCAL_DB_PATH", os.path.join(os.path.dirname(__file__), "..", ".local", "db.json"))
LOCAL_AUTH_SECRET = os.environ.get("LOCAL_AUTH_SECRET", "dev-only-secret-change-me")
LOCAL_BASE_URL = os.environ.get("LOCAL_BASE_URL", "http://localhost:8000")
LOCAL_FILES_DIR = os.environ.get("LOCAL_FILES_DIR", os.path.join(os.path.dirname(__file__), "..", ".local", "files"))
