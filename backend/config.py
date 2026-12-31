import os

DB_HOST = os.getenv("MATERP_DB_HOST") or os.getenv("MYSQLHOST") or "127.0.0.1"
DB_PORT = int(os.getenv("MATERP_DB_PORT") or os.getenv("MYSQLPORT") or "3306")
DB_USER = os.getenv("MATERP_DB_USER") or os.getenv("MYSQLUSER") or "root"
DB_PASSWORD = os.getenv("MATERP_DB_PASSWORD") or os.getenv("MYSQLPASSWORD") or ""
DB_NAME = os.getenv("MATERP_DB_NAME") or os.getenv("MYSQLDATABASE") or "materp_db"

SECRET_KEY = os.getenv("MATERP_SECRET_KEY", "materp-pamekasan-madura-tobacco-erp-2026-secret")
TOKEN_EXPIRE_HOURS = int(os.getenv("MATERP_TOKEN_EXPIRE_HOURS", "24"))
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_DIR = os.path.join(APP_DIR, "backups")
