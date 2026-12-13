# Sistem Peminjaman Peralatan Laboratorium

Aplikasi terminal berbasis **Python OOP** untuk mengelola peminjaman peralatan laboratorium oleh mahasiswa. Versi terbaru menggunakan **MySQL 8.4** sebagai penyimpanan permanen dan tidak lagi menggunakan CSV.

## Anggota Kelompok 3

| No. | Nama | NIM |
|:--:|---|---|
| 1 | Farrel Muflif Muzzaki | K3525024 |
| 2 | Gisma Dian Utami | K3525026 |
| 3 | Nourin Akbar Pratama | K3525067 |
| 4 | Azzahra Hendar Asafira | K3525081 |

## Fitur aplikasi

1. Mengelola data mahasiswa: tambah, edit, hapus, cari, dan tampilkan daftar.
2. Mengelola inventaris alat: tambah satu atau beberapa unit, edit, hapus, cari, tampilkan daftar, dan menambah kategori.
3. Membuat transaksi peminjaman yang dapat berisi beberapa alat.
4. Menampilkan transaksi beserta detail dan penanda keterlambatan.
5. Memproses pengembalian per alat, termasuk tanggal dan kondisi pengembalian.
6. Mencari transaksi berdasarkan mahasiswa.
7. Menampilkan alat yang tersedia, sedang dipinjam, atau rusak.
8. Menampilkan riwayat peminjaman mahasiswa.
9. Menampilkan statistik alat terpopuler, mahasiswa teraktif, transaksi aktif, dan transaksi selesai.
10. Mengelola alat dalam pemeliharaan dan menyelesaikan proses pemeliharaan.

## Aturan bisnis

- Satu mahasiswa maksimal memiliki 2 transaksi aktif.
- Alat hanya dapat dipinjam jika statusnya `Tersedia`.
- Satu transaksi dapat berisi beberapa alat. Kode alat ganda pada input dihitung satu kali.
- Lama peminjaman adalah 1–7 hari. Jika tidak diisi, aplikasi menggunakan 7 hari.
- Pengembalian dilakukan per alat. Status transaksi dapat berupa `Dipinjam`, `Sebagian dikembalikan`, atau `Selesai`.
- Alat yang kembali dalam kondisi `Baik` menjadi `Tersedia`.
- Alat yang kembali dengan kondisi `Rusak ringan` atau `Rusak berat` masuk status `Pemeliharaan`.
- Alat dalam pemeliharaan baru menjadi tersedia kembali setelah menu penyelesaian pemeliharaan dijalankan.
- Mahasiswa dan alat yang memiliki riwayat transaksi tidak dapat dihapus.

## Teknologi

- Python 3.10 atau lebih baru (project dikembangkan menggunakan Python 3.13).
- MySQL Community Server 8.4.13.
- `mysql-connector-python` untuk koneksi Python ke MySQL.
- `python-dotenv` untuk membaca konfigurasi dari file `.env`.
- Visual Studio Code atau editor Python lainnya.
- MySQL Command Line Client, DBeaver, atau MySQL Workbench untuk mengelola database secara visual/terminal.


## Struktur project saat ini

```text
Project3_Kelompok3_PraktikumPemrogramanDasar/
├── .env                         # Konfigurasi koneksi kelompok; diabaikan oleh Git
├── .gitignore                   # Daftar file/folder yang tidak dilacak Git
├── requirements.txt             # Daftar library Python
├── README.md                    # Petunjuk project
├── DOKUMENTASI_UML_DATABASE.md  # Korelasi UML, kode, dan database
├── cek_koneksi.py               # Pengujian koneksi MySQL
├── main.py                      # Titik awal aplikasi
├── database/
│   └── schema.sql               # Pembuatan database dan lima tabel
├── dokumentasi/
│   └── Diagram UML Final.png    # Foto UML Class Diagram Final
└── Sistem_Peminjaman_Lab/
    ├── __init__.py
    ├── database.py              # Konfigurasi dan koneksi MySQL
    ├── mahasiswa.py             # Model, manager, dan penyimpanan mahasiswa
    ├── alat.py                  # Model, enum, manager, dan penyimpanan alat
    ├── transaksi.py             # Model, manager, dan penyimpanan transaksi
    ├── menu_app.py              # Menu dan alur utama aplikasi
    └── tampilan.py              # Fungsi tampilan terminal
```

Folder `.venv/` dapat ada pada komputer pengembang, tetapi merupakan lingkungan Python lokal dan tidak diperlukan untuk dibagikan melalui Git. Setiap anggota dapat membuat virtual environment sendiri.

## Persiapan pertama kali di Windows

Lakukan langkah berikut pada setiap komputer anggota yang akan menjalankan aplikasi.

### 1. Siapkan MySQL Server

Pastikan MySQL Community Server 8.4.13 sudah terpasang dan berjalan pada:

- Host: `127.0.0.1`
- Port: `3306`
- Database: `db_laboratorium`

Pastikan tidak ada dua service MySQL yang berjalan bersamaan pada port `3306`.

### 2. Buat database dan tabel

Buka **MySQL 8.4 Command Line Client**, login, lalu jalankan file `database/schema.sql` menggunakan perintah `SOURCE`. Contoh jika project berada di `D:\VSCode\Project3_Kelompok3_PraktikumPemrogramanDasar`:

```sql
SOURCE D:/VSCode/Project3_Kelompok3_PraktikumPemrogramanDasar/database/schema.sql;
```

Setelah selesai, periksa database dan tabel:

```sql
USE db_laboratorium;
SHOW TABLES;
```

Lima tabel yang seharusnya muncul:

- `kategori`
- `mahasiswa`
- `alat`
- `transaksi`
- `detail_peminjaman`

File `schema.sql` menggunakan `CREATE DATABASE IF NOT EXISTS` dan `CREATE TABLE IF NOT EXISTS`. Menjalankannya kembali tidak menghapus tabel atau data yang sudah ada.

### 3. Siapkan virtual environment Python

Buka folder utama `Project3_Kelompok3_PraktikumPemrogramanDasar` di VS Code, lalu buka terminal pada folder tersebut.

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Jika PowerShell menolak aktivasi karena kebijakan eksekusi, gunakan Command Prompt:

```bat
.venv\Scripts\activate.bat
```

Setiap anggota sebaiknya membuat virtual environment sendiri. Folder `.venv/` tidak perlu di-push ke GitHub.

### 4. Periksa konfigurasi `.env`

File `.env` sudah disertakan pada paket project ini dan berisi konfigurasi database yang disepakati kelompok. Karena kredensial MySQL kelompok sama, anggota tidak perlu mengganti password selama akun MySQL lokal masing-masing menggunakan pengaturan yang sama.

File tersebut berisi lima pengaturan berikut: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, dan `DB_NAME`. Pada konfigurasi kelompok saat ini, host, port, username, dan nama database sudah disiapkan untuk MySQL lokal. Nilai `DB_PASSWORD` adalah password bersama yang sudah disepakati kelompok.

Karena password kelompok sama, anggota tidak perlu mengganti nilai `DB_PASSWORD` selama akun MySQL lokal masing-masing memakai password tersebut. Jangan menyalin atau menuliskan password ke README maupun source code.

Jika MySQL pada komputer anggota menggunakan kredensial berbeda, sesuaikan file `.env` pada komputer tersebut saja.

**Keamanan:** `.env` sengaja tercantum dalam `.gitignore`, sehingga tidak ikut di-push ke repository Git. File ini boleh dibagikan secara terbatas kepada anggota kelompok, tetapi jangan diunggah ke repository publik atau dibagikan di luar kelompok.

### 5. Tes koneksi Python ke MySQL

Pastikan virtual environment aktif, kemudian jalankan:

```powershell
python cek_koneksi.py
```

Jika berhasil, program menampilkan versi MySQL Server dan nama database aktif. Jika gagal, periksa service MySQL, port, nilai `.env`, serta apakah `database/schema.sql` sudah dijalankan.

### 6. Jalankan aplikasi

```powershell
python main.py
```

Menu utama aplikasi akan tampil pada terminal. Data dimuat dari MySQL ketika aplikasi dimulai dan perubahan disimpan ke MySQL setelah aksi menu berhasil.

## Pembagian menu aplikasi

| Nomor menu | Fungsi |
|---|---|
| 1 | Kelola Data Mahasiswa |
| 2 | Kelola Data Alat |
| 3 | Buat Transaksi Peminjaman |
| 4 | Tampilkan Transaksi |
| 5 | Proses Pengembalian Alat |
| 6 | Cari Transaksi Berdasarkan Mahasiswa |
| 7 | Tampilkan Alat yang Tersedia |
| 8 | Tampilkan Alat yang Sedang Dipinjam |
| 9 | Tampilkan Alat yang Rusak |
| 10 | Tampilkan Riwayat Peminjaman Mahasiswa |
| 11 | Keluar dari Program |
| 12 | Pencarian Alat |
| 13 | Statistik Peminjaman |
| 14 | Lihat Alat dalam Pemeliharaan |
| 15 | Selesaikan Pemeliharaan Alat |

## Struktur database dan relasi

Database `db_laboratorium` terdiri dari lima tabel berikut:

| Tabel | Fungsi |
|---|---|
| `kategori` | Menyimpan kategori alat. |
| `mahasiswa` | Menyimpan data mahasiswa. |
| `alat` | Menyimpan identitas, kategori, kondisi, dan status alat. |
| `transaksi` | Menyimpan transaksi peminjaman dan mahasiswa peminjam. |
| `detail_peminjaman` | Menyimpan alat pada setiap transaksi dan informasi pengembaliannya. |

Relasi tabel:

```text
kategori (1) -------- (N) alat
mahasiswa (1) ------- (N) transaksi
transaksi (1) ------- (N) detail_peminjaman
alat (1) ------------ (N) detail_peminjaman
```

Untuk pemetaan kelas UML ke tabel dan pembahasan perbedaan diagram kelas awal dengan implementasi MySQL, baca `DOKUMENTASI_UML_DATABASE.md`.

## File Git yang dibagikan

File dan folder berikut merupakan bagian dari source project dan dokumentasi yang perlu dipertahankan di repository:

- Seluruh file `.py` di root dan `Sistem_Peminjaman_Lab/`.
- `database/schema.sql`.
- `dokumentasi/Diagram UML Final.png`.
- `README.md` dan `DOKUMENTASI_UML_DATABASE.md`.
- `requirements.txt` dan `.gitignore`.

File `.env`, `.venv/`, cache Python, dan konfigurasi editor lokal diabaikan oleh `.gitignore`. File `.env` tidak boleh di-commit ke Git.

## Backup database

Untuk membuat cadangan database dari Command Prompt atau PowerShell yang memiliki akses ke `mysqldump`, jalankan:

```powershell
mysqldump -u root -p db_laboratorium > backup_db_laboratorium.sql
```

Masukkan password MySQL ketika diminta. Simpan file backup di lokasi aman dan jangan menimpa satu-satunya salinan database.

## Catatan teknis

- Skema database utama berada di `database/schema.sql`.
- Konfigurasi koneksi dibaca oleh `Sistem_Peminjaman_Lab/database.py` dari file `.env`.
- `main.py` menjalankan `MenuApp`.
- `MenuApp` memuat data dari MySQL ketika aplikasi dimulai. Setelah aksi menu berhasil, manager menyimpan perubahan melalui kelas `Penyimpanan*` dalam satu transaksi MySQL.
- Kode menggunakan parameter query `%s` untuk mengirim nilai ke MySQL.
- Seluruh tabel menggunakan InnoDB dan foreign key untuk menjaga konsistensi relasi.
- Project tidak lagi menggunakan file CSV sebagai penyimpanan utama.

---

<div align="center">

**Sistem Peminjaman Peralatan Laboratorium — Created by Kelompok 3**

</div>