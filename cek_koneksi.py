# Skrip kecil untuk mengetes apakah program bisa terhubung ke MySQL.
# Cara pakai: jalankan file ini langsung (python cek_koneksi.py).
# DatabaseError = error khusus database; versi_database = fungsi tes koneksi (keduanya dari database.py)
from Sistem_Peminjaman_Lab.database import DatabaseError, versi_database

if __name__ == "__main__":              # blok ini hanya jalan jika file dijalankan langsung, bukan saat di-import
    try:                               # coba jalankan tes koneksi
        versi, nama_database = versi_database()    # ambil 2 nilai sekaligus: versi MySQL dan nama database aktif
        print(f"Koneksi berhasil. MySQL Server: {versi}")   # tampilkan versi MySQL
        print(f"Database aktif: {nama_database}")         # tampilkan nama database yang dipakai
    except DatabaseError as exc:                       # jika koneksi gagal, tangkap error-nya ke variabel exc
        print(f"Koneksi gagal: {exc}")                # tampilkan penyebab gagal
        print("Periksa layanan MySQL, file .env, dan apakah database/schema.sql sudah dijalankan.")  # petunjuk langkah pengecekan
        raise SystemExit(1)                # hentikan program dengan kode 1 (tanda ada kegagalan)