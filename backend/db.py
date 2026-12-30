from contextlib import contextmanager
import pymysql
from pymysql.cursors import DictCursor
from .config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME


def get_connection(use_db: bool = True):
    kwargs = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "autocommit": False,
    }
    if use_db:
        kwargs["database"] = DB_NAME
    return pymysql.connect(**kwargs)


@contextmanager
def get_db_tx():
    """Context manager untuk transaksi database atomik (commit/rollback otomatis)."""
    conn = get_connection(use_db=True)
    try:
        conn.begin()
        with conn.cursor() as cur:
            yield conn, cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def get_db_read():
    """Context manager untuk operasi baca database."""
    conn = get_connection(use_db=True)
    try:
        with conn.cursor() as cur:
            yield conn, cur
    finally:
        conn.close()
