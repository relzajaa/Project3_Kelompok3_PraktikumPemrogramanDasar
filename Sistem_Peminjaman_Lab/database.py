"""Konfigurasi dan utilitas koneksi MySQL untuk Sistem Peminjaman Lab."""
from contextlib import contextmanager
from pathlib import Path
import os

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
except ImportError:
    mysql = None
    MySQLError = Exception


class DatabaseError(RuntimeError):
    """Kesalahan koneksi atau operasi database yang aman ditampilkan ke pengguna."""


def _konfigurasi():
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "db_laboratorium"),
        "connection_timeout": 8,
        "charset": "utf8mb4",
        "collation": "utf8mb4_0900_ai_ci",
    }


@contextmanager
def koneksi_db():
    """Buka satu koneksi; rollback otomatis jika terjadi kesalahan."""
    if mysql is None:
        raise DatabaseError(
            "Driver MySQL belum terpasang. Jalankan: pip install -r requirements.txt"
        )

    conn = None
    try:
        conn = mysql.connector.connect(**_konfigurasi())
        yield conn
    except MySQLError as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise DatabaseError(f"MySQL: {exc}") from exc
    except Exception:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise
    finally:
        if conn is not None and conn.is_connected():
            conn.close()


def versi_database():
    """Mengembalikan versi MySQL dan nama database aktif untuk tes koneksi."""
    with koneksi_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION(), DATABASE()")
        hasil = cursor.fetchone()
        cursor.close()
        return hasil