import os

DB_HOST = os.getenv("MATERP_DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("MATERP_DB_PORT", "3306"))
DB_USER = os.getenv("MATERP_DB_USER", "root")
DB_PASSWORD = os.getenv("MATERP_DB_PASSWORD", "")
DB_NAME = os.getenv("MATERP_DB_NAME", "materp_db")

SECRET_KEY = os.getenv("MATERP_SECRET_KEY", "materp-pamekasan-madura-tobacco-erp-2026-secret")
TOKEN_EXPIRE_HOURS = int(os.getenv("MATERP_TOKEN_EXPIRE_HOURS", "24"))
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_DIR = os.path.join(APP_DIR, "backups")
