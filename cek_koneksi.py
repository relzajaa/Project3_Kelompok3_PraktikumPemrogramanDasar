from Sistem_Peminjaman_Lab.database import DatabaseError, versi_database

if __name__ == "__main__":
    try:
        versi, nama_database = versi_database()
        print(f"Koneksi berhasil. MySQL Server: {versi}")
        print(f"Database aktif: {nama_database}")
    except DatabaseError as exc:
        print(f"Koneksi gagal: {exc}")
        print("Periksa layanan MySQL, file .env, dan apakah database/schema.sql sudah dijalankan.")
        raise SystemExit(1)
    