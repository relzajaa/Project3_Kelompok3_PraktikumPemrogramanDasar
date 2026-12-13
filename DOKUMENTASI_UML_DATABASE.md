# Dokumentasi Korelasi UML dengan Database MySQL

## Sistem Peminjaman Peralatan Laboratorium — Kelompok 3

Dokumen ini menjelaskan hubungan antara diagram UML kelas, implementasi program Python, dan struktur database MySQL pada versi project terbaru.

## 1. Diagram UML yang digunakan

Diagram berikut adalah foto **UML Class Diagram Final — Sistem Peminjaman Peralatan Laboratorium** yang disertakan dalam folder `dokumentasi/`.

![UML Class Diagram Final — Sistem Peminjaman Peralatan Laboratorium](dokumentasi/Diagram%20UML%20Final.png)

Diagram tersebut menggambarkan rancangan berorientasi objek dengan tiga lapisan utama: UI, Manager, dan Domain. Pada keterangan diagram, rancangan awal masih menyebut penyimpanan menggunakan `dict` dan `list` tanpa database. Pada implementasi terbaru, struktur kelas dan aturan bisnis utamanya dipertahankan, sedangkan penyimpanan permanen sudah dipindahkan ke MySQL.

**Penting:** foto UML di atas merupakan diagram kelas, bukan ERD. Diagram tersebut menunjukkan struktur kelas dan hubungan antarkelas. Relasi tabel MySQL dijelaskan secara terpisah pada bagian 4.

## 2. Lapisan sistem dan implementasinya

### 2.1 UI (antarmuka terminal)

- **`MenuApp`** berada di `Sistem_Peminjaman_Lab/menu_app.py`. Kelas ini menampilkan menu, menerima pilihan pengguna, memanggil manager, dan mengatur kapan data dimuat atau disimpan.
- **`tampilan.py`** berada di `Sistem_Peminjaman_Lab/tampilan.py`. Modul ini berisi fungsi tampilan terminal seperti judul, tabel, pesan, pertanyaan, dan pembersihan layar.
- Antarmuka tidak menjalankan query SQL secara langsung. Akses database dilakukan melalui lapisan penyimpanan.

### 2.2 Manager (aturan bisnis dan pengelolaan data)

- **`MahasiswaManager`** mengelola data mahasiswa, validasi, pencarian, serta aturan penghapusan.
- **`AlatManager`** mengelola alat, kategori, pencarian, status, kondisi, dan pemeliharaan.
- **`TransaksiManager`** mengelola peminjaman, pengembalian, riwayat, dan statistik.

Manager masih menggunakan struktur data Python seperti dictionary dan set sebagai data kerja selama aplikasi berjalan. Struktur tersebut bukan lagi penyimpanan permanen; data tetap disimpan ke MySQL.

### 2.3 Domain (objek dan nilai bisnis)

Kelas domain yang digunakan dalam implementasi adalah:

- `Mahasiswa`
- `Alat`
- `Transaksi`
- `DetailPeminjaman`

Enumerasi yang mengatur nilai tetap:

- `StatusTransaksi`
- `KondisiAlat`
- `StatusAlat`

Objek domain merepresentasikan data dan perilaku inti, sedangkan manager mengatur alur dan validasinya.

### 2.4 Lapisan koneksi dan penyimpanan MySQL

Pada migrasi dari CSV ke MySQL, implementasi menambahkan kelas penyimpanan yang tidak digambarkan sebagai kotak terpisah pada foto UML awal:

- `PenyimpananMahasiswa` di `mahasiswa.py`.
- `PenyimpananAlat` di `alat.py`.
- `PenyimpananTransaksi` di `transaksi.py`.
- `database.py` untuk membaca konfigurasi `.env`, membuka koneksi MySQL, dan menangani kesalahan koneksi.

Kelas penyimpanan menjalankan query SQL untuk membaca atau menulis tabel. Pemisahan ini menjaga agar kode menu dan tampilan tidak perlu berisi query SQL.

## 3. Pemetaan kelas dan modul program

| Kelas/modul | Lokasi kode | Tanggung jawab |
|---|---|---|
| `MenuApp` | `Sistem_Peminjaman_Lab/menu_app.py` | Alur menu, input pengguna, pemanggilan manager, dan proses simpan/muat data. |
| `tampilan.py` | `Sistem_Peminjaman_Lab/tampilan.py` | Fungsi untuk menampilkan menu, tabel, pesan, dan input terminal. |
| `Mahasiswa` | `Sistem_Peminjaman_Lab/mahasiswa.py` | Model data mahasiswa dan status transaksi aktifnya. |
| `MahasiswaManager` | `Sistem_Peminjaman_Lab/mahasiswa.py` | Validasi, tambah, edit, hapus, cari, dan daftar mahasiswa. |
| `PenyimpananMahasiswa` | `Sistem_Peminjaman_Lab/mahasiswa.py` | Membaca dan menyimpan data pada tabel `mahasiswa`. |
| `Alat` dan enum alat | `Sistem_Peminjaman_Lab/alat.py` | Model alat, kondisi alat, dan status alat. |
| `AlatManager` | `Sistem_Peminjaman_Lab/alat.py` | Pengelolaan inventaris, kategori, status, pencarian, dan pemeliharaan. |
| `PenyimpananAlat` | `Sistem_Peminjaman_Lab/alat.py` | Membaca dan menyimpan tabel `kategori` dan `alat`. |
| `Transaksi`, `DetailPeminjaman`, `StatusTransaksi` | `Sistem_Peminjaman_Lab/transaksi.py` | Model transaksi, detail per alat, dan status transaksi. |
| `TransaksiManager` | `Sistem_Peminjaman_Lab/transaksi.py` | Aturan peminjaman/pengembalian, riwayat, serta statistik. |
| `PenyimpananTransaksi` | `Sistem_Peminjaman_Lab/transaksi.py` | Membaca dan menyimpan tabel `transaksi` dan `detail_peminjaman`. |
| Koneksi database | `Sistem_Peminjaman_Lab/database.py` | Mengambil konfigurasi dari `.env` dan menyediakan koneksi MySQL. |
| Pemeriksaan koneksi | `cek_koneksi.py` | Menguji koneksi dan menampilkan versi MySQL serta database aktif. |
| Titik awal aplikasi | `main.py` | Membuat dan menjalankan `MenuApp`. |

## 4. Korelasi kelas domain dengan tabel MySQL

Database yang digunakan bernama `db_laboratorium` dan terdiri atas lima tabel.

| Tabel | Kunci utama | Kolom penting | Keterangan |
|---|---|---|---|
| `kategori` | `nama` | `nama` | Menyimpan nama kategori yang digunakan oleh alat. |
| `mahasiswa` | `nim` | `nama`, `no_hp` | Menyimpan identitas mahasiswa. |
| `alat` | `kode` | `nama`, `kategori`, `kondisi`, `status` | Menyimpan inventaris dan kondisi/status terkini setiap alat. |
| `transaksi` | `id` | `nim`, `tgl_pinjam`, `batas_kembali`, `status` | Menyimpan data utama transaksi peminjaman. |
| `detail_peminjaman` | Gabungan `id_trx` dan `kode_alat` | `sudah_kembali`, `tgl_kembali`, `kondisi_kembali`, `hari_terlambat` | Menyimpan setiap alat yang dimasukkan ke transaksi dan catatan pengembaliannya. |

Pemetaan kelas domain:

| Kelas/atribut UML | Implementasi pada MySQL |
|---|---|
| `Mahasiswa.nim` | `mahasiswa.nim` sebagai primary key. |
| `Mahasiswa.nama` | `mahasiswa.nama`. |
| `Mahasiswa.noHp` | `mahasiswa.no_hp`. |
| `Alat.kode` | `alat.kode` sebagai primary key. |
| `Alat.nama` | `alat.nama`. |
| `Alat.kategori` | `alat.kategori` sebagai foreign key ke `kategori.nama`. |
| `Alat.kondisi` | `alat.kondisi` dengan pilihan nilai enum. |
| `Alat.status` | `alat.status` dengan pilihan nilai enum. |
| `Transaksi.id` | `transaksi.id` sebagai primary key. |
| `Transaksi.mahasiswa` | `transaksi.nim` sebagai foreign key ke `mahasiswa.nim`. |
| `Transaksi.tglPinjam` dan `batasKembali` | `transaksi.tgl_pinjam` dan `transaksi.batas_kembali`. |
| `Transaksi.status` | `transaksi.status`. Status dihitung dari detail pengembalian ketika data dimuat dan disimpan kembali. |
| `DetailPeminjaman.alat` | `detail_peminjaman.kode_alat` sebagai foreign key ke `alat.kode`. |
| `DetailPeminjaman` dan transaksi induknya | `detail_peminjaman.id_trx` sebagai foreign key ke `transaksi.id`. |
| Atribut pengembalian detail | `sudah_kembali`, `tgl_kembali`, `kondisi_kembali`, dan `hari_terlambat` pada `detail_peminjaman`. |

Tabel `kategori` tidak memiliki kelas domain terpisah pada diagram. Dalam kode saat ini, kategori dikelola oleh `AlatManager` sebagai kumpulan kategori dan disimpan secara terpisah agar dapat dijadikan referensi foreign key oleh tabel `alat`.

## 5. Relasi antartabel

```text
kategori (1) -------- (N) alat
                          |
                          | (1) ke (N) sepanjang riwayat
                          v
mahasiswa (1) ---- (N) transaksi (1) ---- (N) detail_peminjaman
                                                 ^
                                                 |
                                      alat (1) --+
```

Rincian relasinya:

1. **`kategori` ke `alat` (1:N):** satu kategori dapat digunakan oleh banyak alat, sedangkan satu alat merujuk pada satu kategori.
2. **`mahasiswa` ke `transaksi` (1:N):** satu mahasiswa dapat memiliki banyak transaksi sepanjang waktu, sedangkan satu transaksi dimiliki satu mahasiswa.
3. **`transaksi` ke `detail_peminjaman` (1:N):** satu transaksi dapat berisi beberapa alat. Setiap detail hanya menjadi bagian dari satu transaksi.
4. **`alat` ke `detail_peminjaman` (1:N):** satu alat dapat muncul dalam beberapa detail transaksi sepanjang riwayat peminjaman, tetapi satu detail merujuk pada satu alat.
5. **`detail_peminjaman` menjadi tabel penghubung transaksi dan alat:** tabel ini menyimpan informasi pengembalian untuk setiap alat, bukan hanya status keseluruhan transaksi.

## 6. Primary key, foreign key, dan aturan integritas

- `kategori.nama`, `mahasiswa.nim`, `alat.kode`, dan `transaksi.id` merupakan primary key.
- `detail_peminjaman` menggunakan primary key gabungan `(id_trx, kode_alat)`. Dengan demikian, kode alat yang sama tidak dapat dicatat dua kali dalam satu transaksi.
- `alat.kategori` merujuk ke `kategori.nama`.
- `transaksi.nim` merujuk ke `mahasiswa.nim`.
- `detail_peminjaman.id_trx` merujuk ke `transaksi.id`.
- `detail_peminjaman.kode_alat` merujuk ke `alat.kode`.
- Relasi menggunakan `ON DELETE RESTRICT` agar data mahasiswa, alat, transaksi, atau detail yang masih memiliki riwayat terkait tidak terhapus secara tidak sengaja.
- Semua tabel menggunakan InnoDB agar foreign key serta transaksi `COMMIT` dan `ROLLBACK` dapat digunakan.
- Kolom telepon memiliki batas panjang 10–13 karakter. Kolom tanggal dan status pengembalian detail juga memiliki `CHECK` constraint.

## 7. Nilai enum dan aturan bisnis

### Nilai enum yang digunakan kode dan database saat ini

| Enum Python | Kolom MySQL | Nilai yang digunakan |
|---|---|---|
| `StatusTransaksi` | `transaksi.status` | `Dipinjam`, `Sebagian dikembalikan`, `Selesai` |
| `KondisiAlat` | `alat.kondisi` dan `detail_peminjaman.kondisi_kembali` | `Baik`, `Rusak ringan`, `Rusak berat` |
| `StatusAlat` | `alat.status` | `Tersedia`, `Dipinjam`, `Pemeliharaan` |

**Perbedaan yang perlu dicatat dari foto UML:** diagram menampilkan nilai `TIDAK_TERSEDIA` pada bagian `StatusAlat`, sedangkan enum pada kode Python dan kolom MySQL versi terbaru menggunakan `Tersedia`, `Dipinjam`, dan `Pemeliharaan`. Untuk menjalankan program saat ini, ikuti nilai pada kode dan `schema.sql`.

### Aturan bisnis yang dijalankan aplikasi

1. Satu mahasiswa maksimal memiliki dua transaksi aktif.
2. Alat hanya dapat dipinjam jika statusnya `Tersedia`.
3. Satu transaksi dapat berisi beberapa alat. Kode alat yang sama pada input transaksi akan dihitung satu kali.
4. Lama pinjam dibatasi 1–7 hari. Jika lama pinjam tidak diisi, aplikasi menggunakan nilai maksimum tujuh hari.
5. Pengembalian dilakukan per alat, sehingga satu transaksi dapat berstatus `Sebagian dikembalikan`.
6. Jika seluruh alat pada transaksi sudah dikembalikan, status transaksi menjadi `Selesai`.
7. Alat yang dikembalikan dalam kondisi `Baik` menjadi `Tersedia`; alat dengan kondisi `Rusak ringan` atau `Rusak berat` masuk status `Pemeliharaan`.
8. Alat baru dapat digunakan kembali setelah proses penyelesaian pemeliharaan dijalankan.
9. Mahasiswa dan alat yang sudah memiliki riwayat transaksi tidak dapat dihapus. Validasi aplikasi dan foreign key database sama-sama membantu menjaga riwayat tersebut.

## 8. Alur aplikasi saat memakai MySQL

1. `main.py` membuat objek `MenuApp` dan memanggil `jalankan()`.
2. Saat aplikasi dimulai, `MenuApp._muat()` membuka koneksi melalui `database.py`.
3. Data dimuat berurutan: mahasiswa, alat/kategori, lalu transaksi/detail. Urutan ini mengikuti dependensi foreign key dan kebutuhan objek domain.
4. Manager menyimpan data kerja dalam dictionary/set selama aplikasi berjalan.
5. Ketika suatu aksi menu berhasil, `MenuApp._simpan()` memanggil fungsi simpan setiap manager melalui satu koneksi MySQL.
6. Perubahan di-`COMMIT` bersama-sama. Jika terjadi kesalahan database, proses dibatalkan dengan `ROLLBACK` dan data kerja dimuat ulang dari database.
7. Saat aplikasi dijalankan kembali, data dimuat lagi dari MySQL sehingga tidak hilang ketika terminal ditutup.

## 9. Perbedaan antara foto UML awal dan implementasi terbaru

Foto UML tetap dipertahankan sebagai dokumentasi rancangan kelas final yang diberikan kelompok. Ada beberapa hal yang perlu dibaca dengan konteks migrasi:

- Keterangan pada foto masih menyebut penyimpanan `dict` dan `list` tanpa database. Pada implementasi saat ini, struktur Python tersebut masih digunakan sebagai data kerja di memori, tetapi penyimpanan permanen dilakukan di MySQL.
- Kelas `PenyimpananMahasiswa`, `PenyimpananAlat`, dan `PenyimpananTransaksi`, serta modul `database.py`, merupakan tambahan pada implementasi migrasi dan belum digambar sebagai kelas terpisah pada foto UML.
- Foto UML menunjukkan menu dasar 1–11 dan tantangan A, B, C. Pada aplikasi saat ini, tantangan tersedia pada menu 12–15: pencarian alat (12), statistik (13), daftar pemeliharaan (14), dan penyelesaian pemeliharaan (15).
- Nilai enum `StatusAlat` pada kode/schema terbaru adalah `Tersedia`, `Dipinjam`, dan `Pemeliharaan`; nilai `TIDAK_TERSEDIA` yang tampak pada foto UML tidak digunakan oleh implementasi terbaru.

Karena itu, foto UML menjelaskan rancangan kelas asal, sedangkan tabel dan relasi pada `database/schema.sql` menjelaskan bentuk penyimpanan permanen setelah migrasi.

## 10. File terkait

- Foto diagram kelas: `dokumentasi/Diagram UML Final.png`
- Skema database: `database/schema.sql`
- Konfigurasi dan utilitas koneksi: `Sistem_Peminjaman_Lab/database.py`
- Petunjuk pemasangan dan penggunaan: `README.md`

---

**Kelompok 3 — Sistem Peminjaman Peralatan Laboratorium**
