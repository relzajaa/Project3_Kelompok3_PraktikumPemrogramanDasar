"""Konfigurasi dan utilitas koneksi MySQL untuk Sistem Peminjaman Lab."""
# File ini hanya punya satu tugas: menyediakan koneksi ke MySQL.
# Bagian lain program memakainya dengan cara:
#     with koneksi_db() as conn:
#         ...
from contextlib import contextmanager   # untuk membuat fungsi yang bisa dipakai dengan "with"
from pathlib import Path                # untuk mengolah lokasi file/folder
import os                               # untuk membaca pengaturan (environment variable)

# Membaca file .env (berisi host, user, password, dll.) ke dalam pengaturan program.
# Dibungkus try agar program tidak berhenti jika library python-dotenv belum terpasang.
try:
    from dotenv import load_dotenv
    # __file__ = lokasi file ini. .parent pertama = folder Sistem_Peminjaman_Lab,
    # .parent kedua = folder utama proyek, tempat file .env berada.
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass   # tidak ada dotenv: pakai pengaturan sistem atau nilai default di _konfigurasi()

# Mengimpor driver MySQL. Jika belum terpasang, program tidak langsung error di sini,
# tetapi memberi pesan yang jelas nanti di koneksi_db().
try:
    import mysql.connector
    from mysql.connector import Error as MySQLError   # nama pendek untuk semua error MySQL
except ImportError:
    mysql = None               # penanda: driver tidak ada (dicek di koneksi_db)
    MySQLError = Exception     # pengganti agar "except MySQLError" di bawah tetap valid


# Error buatan sendiri untuk masalah database.
# Dengan kelas khusus, MenuApp bisa membedakan "database bermasalah"
# dari kesalahan lain seperti input pengguna yang salah (ValueError).
class DatabaseError(RuntimeError):
    """Kesalahan koneksi atau operasi database yang aman ditampilkan ke pengguna."""


# Mengembalikan pengaturan koneksi dalam bentuk kamus.
# os.getenv("NAMA", "default") = ambil nilai dari .env; jika tidak ada, pakai default.
# Awalan "_" berarti fungsi ini hanya untuk dipakai di dalam file ini.
def _konfigurasi():
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),      # alamat server (127.0.0.1 = komputer sendiri)
        "port": int(os.getenv("DB_PORT", "3306")),      # port MySQL; int() karena getenv selalu mengembalikan teks
        "user": os.getenv("DB_USER", "root"),           # nama pengguna MySQL
        "password": os.getenv("DB_PASSWORD", ""),       # password MySQL
        "database": os.getenv("DB_NAME", "db_laboratorium"),   # database yang langsung dipakai
        "connection_timeout": 8,                        # menyerah setelah 8 detik jika server tidak merespons
        "charset": "utf8mb4",                           # set karakter yang mendukung semua huruf
        "collation": "utf8mb4_0900_ai_ci",              # aturan pencocokan teks, sama dengan schema.sql
    }


# @contextmanager membuat fungsi ini bisa dipakai dengan "with".
# Alurnya:
#   1. Kode sebelum "yield" berjalan saat masuk blok "with" (membuka koneksi).
#   2. Kode milik pemanggil berjalan di titik "yield".
#   3. Setelah selesai (atau error), blok except/finally berjalan (rollback + menutup koneksi).
@contextmanager
def koneksi_db():
    """Buka satu koneksi; rollback otomatis jika terjadi kesalahan."""
    # Jika driver MySQL belum terpasang, hentikan dengan pesan yang jelas.
    if mysql is None:
        raise DatabaseError(
            "Driver MySQL belum terpasang. Jalankan: pip install -r requirements.txt"
        )

    # Diisi None dulu supaya aman diperiksa di except/finally,
    # termasuk jika proses connect() sendiri yang gagal.
    conn = None
    try:
        conn = mysql.connector.connect(**_konfigurasi())   # buka koneksi memakai pengaturan di atas
        yield conn   # serahkan koneksi ke blok "with" milik pemanggil
    except MySQLError as exc:
        # Error dari MySQL (server mati, password salah, query gagal, dll.).
        # rollback = batalkan semua perubahan yang belum di-commit.
        if conn is not None and conn.is_connected():
            conn.rollback()
        # Ubah menjadi DatabaseError dengan pesan yang rapi; "from exc" menyimpan error aslinya.
        raise DatabaseError(f"MySQL: {exc}") from exc
    except Exception:
        # Error lain (misalnya ValueError dari kode pemanggil): rollback juga,
        # lalu lempar ulang apa adanya agar bisa ditangani di tempat lain.
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise
    finally:
        # Selalu dijalankan, berhasil atau gagal: tutup koneksi agar tidak bocor.
        if conn is not None and conn.is_connected():
            conn.close()
    # Catatan: koneksi ini TIDAK commit otomatis. Perubahan baru tersimpan
    # jika pemanggil menjalankan conn.commit() sendiri.


# Fungsi kecil untuk mengetes koneksi (dipakai oleh cek_koneksi.py).
def versi_database():
    """Mengembalikan versi MySQL dan nama database aktif untuk tes koneksi."""
    with koneksi_db() as conn:                           # koneksi otomatis ditutup setelah blok selesai
        cursor = conn.cursor()                           # cursor = alat untuk mengirim perintah SQL
        cursor.execute("SELECT VERSION(), DATABASE()")   # tanya versi MySQL dan nama database aktif
        hasil = cursor.fetchone()                        # ambil satu baris hasil: (versi, nama_database)
        cursor.close()
        return hasil   # koneksi tetap ditutup oleh finally di koneksi_db() meski return ada di dalam "with"