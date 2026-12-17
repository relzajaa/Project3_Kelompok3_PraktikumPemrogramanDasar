# Data alat: enum, model, repository MySQL, dan manager.
#
# File ini berisi 4 bagian:
# 1. KondisiAlat & StatusAlat : pilihan nilai yang tetap (enum)
# 2. Alat                     : model, yaitu data + perilaku satu unit alat
# 3. PenyimpananAlat          : khusus mengurus SQL (baca/tulis tabel di MySQL)
# 4. AlatManager              : menyimpan semua alat di memori + aturan bisnis
from enum import Enum


# Enum = daftar nilai tetap yang punya nama.
# Dengan enum, kita tidak bisa salah ketik teks seperti "baik" atau "Baik ".
# Nilainya sama persis dengan isi ENUM di kolom `kondisi` pada schema.sql.
class KondisiAlat(Enum):
    BAIK = "Baik"
    RUSAK_RINGAN = "Rusak ringan"
    RUSAK_BERAT = "Rusak berat"


# Status alat saat ini (sama dengan ENUM kolom `status` di schema.sql).
class StatusAlat(Enum):
    TERSEDIA = "Tersedia"          # boleh dipinjam
    DIPINJAM = "Dipinjam"          # sedang dipakai mahasiswa
    PEMELIHARAAN = "Pemeliharaan"  # sedang diperbaiki/diperiksa


# Model: mewakili SATU unit alat fisik di laboratorium.
class Alat:
    # Dipanggil otomatis saat membuat alat baru: Alat("LAP-01", "Laptop", "Elektronik")
    def __init__(self, kode, nama, kategori):
        self.kode = kode
        self.nama = nama
        self.kategori = kategori
        self.kondisi = KondisiAlat.BAIK      # alat baru pasti kondisinya baik
        self.status = StatusAlat.TERSEDIA    # alat baru pasti tersedia
        self.trxAktif = None                 # ID transaksi yang sedang memakai alat ini (None = tidak ada)
        self.pernahDipinjam = False          # penanda riwayat; alat yang pernah dipinjam tidak boleh dihapus

    # True jika alat boleh dipinjam sekarang.
    def tersedia(self):
        return self.status == StatusAlat.TERSEDIA

    # Dipanggil saat alat dimasukkan ke sebuah transaksi peminjaman.
    def tandaiDipinjam(self, idTrx):
        self.status = StatusAlat.DIPINJAM
        self.trxAktif = idTrx        # catat transaksi mana yang memakainya
        self.pernahDipinjam = True   # alat ini sekarang punya riwayat

    # Dipanggil saat alat dikembalikan. `kondisi` diisi petugas (baik / rusak ringan / rusak berat).
    def terimaKembali(self, kondisi):
        self.kondisi = kondisi
        # Kondisi baik -> langsung tersedia lagi.
        # Kondisi rusak -> masuk pemeliharaan dulu, belum boleh dipinjam.
        self.status = StatusAlat.TERSEDIA if kondisi == KondisiAlat.BAIK else StatusAlat.PEMELIHARAAN

    # Melepas alat dari transaksi yang sudah selesai.
    def selesaiTrx(self, idTrx):
        # Dikosongkan hanya jika ID-nya cocok, supaya tidak menghapus
        # catatan transaksi lain yang lebih baru.
        if self.trxAktif == idTrx:
            self.trxAktif = None

    # Dipanggil saat perbaikan selesai (menu 15).
    def selesaiPemeliharaan(self):
        # Alat yang tidak sedang dipelihara tidak boleh "diselesaikan".
        if self.status != StatusAlat.PEMELIHARAAN:
            raise ValueError(f"Alat {self.kode} tidak sedang dalam pemeliharaan.")
        # Setelah diperbaiki, alat dianggap baik dan bisa dipinjam lagi.
        self.kondisi = KondisiAlat.BAIK
        self.status = StatusAlat.TERSEDIA


# Repository: satu-satunya kelas yang berisi SQL untuk tabel `kategori` dan `alat`.
# Kelas ini tidak membuka koneksi sendiri; koneksi (`conn`) dikirim dari luar.
class PenyimpananAlat:
    """Membaca dan menulis tabel kategori serta alat di MySQL."""

    # Membaca semua kategori dan alat dari database.
    # Mengembalikan 2 hal: (kamus alat dengan kunci kode, himpunan kategori).
    def muat(self, conn):
        # dictionary=True -> tiap baris hasil berupa kamus, jadi bisa ditulis row["nama"]
        cursor = conn.cursor(dictionary=True)

        # 1) Ambil semua nama kategori, simpan sebagai set (tanpa duplikat).
        cursor.execute("SELECT nama FROM kategori ORDER BY nama")
        kategori = {row["nama"] for row in cursor.fetchall()}

        # 2) Ambil semua alat, lalu ubah tiap baris menjadi objek Alat.
        cursor.execute("SELECT kode, nama, kategori, kondisi, status FROM alat ORDER BY kode")
        data = {}
        for row in cursor.fetchall():
            alat = Alat(row["kode"], row["nama"], row["kategori"])
            # Teks dari database (misal "Baik") diubah kembali menjadi enum.
            alat.kondisi = KondisiAlat(row["kondisi"])
            alat.status = StatusAlat(row["status"])
            data[alat.kode] = alat   # kunci kamus = kode alat
        cursor.close()
        return data, kategori

    # Menulis isi memori ke database (kategori dulu, baru alat).
    def simpan(self, daftarAlat, kategori, conn):
        daftarAlat = list(daftarAlat)   # ubah ke list biasa agar bisa dipakai berulang
        kategori = sorted(kategori)     # ubah set menjadi list terurut
        cursor = conn.cursor()

        # Kategori disimpan lebih dulu karena tabel `alat` punya foreign key ke `kategori`.
        if kategori:
            # INSERT ... ON DUPLICATE KEY UPDATE = "upsert":
            # kalau kategori belum ada -> ditambahkan,
            # kalau sudah ada -> tidak error (diperbarui dengan nilai yang sama).
            cursor.executemany(
                """
                INSERT INTO kategori (nama) VALUES (%s) AS data_baru
                ON DUPLICATE KEY UPDATE nama = data_baru.nama
                """,
                [(nama,) for nama in kategori],   # satu tuple per baris yang disimpan
            )

        if daftarAlat:
            # Upsert alat: kode baru -> ditambahkan, kode lama -> datanya diperbarui.
            # .value mengubah enum menjadi teks yang bisa disimpan di MySQL.
            cursor.executemany(
                """
                INSERT INTO alat (kode, nama, kategori, kondisi, status)
                VALUES (%s, %s, %s, %s, %s) AS data_baru
                ON DUPLICATE KEY UPDATE
                    nama = data_baru.nama,
                    kategori = data_baru.kategori,
                    kondisi = data_baru.kondisi,
                    status = data_baru.status
                """,
                [(a.kode, a.nama, a.kategori, a.kondisi.value, a.status.value) for a in daftarAlat],
            )
            # Hapus dari database alat yang sudah tidak ada di memori
            # (alat yang dihapus lewat menu). Placeholder dibuat sebanyak jumlah kode,
            # misalnya "%s, %s, %s". Nilai kodenya tetap dikirim sebagai parameter (aman dari SQL injection).
            kode = [a.kode for a in daftarAlat]
            placeholder = ", ".join(["%s"] * len(kode))
            cursor.execute(f"DELETE FROM alat WHERE kode NOT IN ({placeholder})", kode)
        else:
            # Tidak ada alat di memori -> kosongkan tabel alat.
            # (Cabang ini perlu karena "NOT IN ()" dengan daftar kosong bukan SQL yang valid.)
            cursor.execute("DELETE FROM alat")
        cursor.close()
        # Tidak ada commit di sini; commit dilakukan oleh MenuApp._simpan().


# Manager: menyimpan semua alat di memori (kamus `_data`) dan menjalankan aturan bisnis.
# Untuk bicara dengan database, manager memakai PenyimpananAlat.
class AlatManager:
    MAKS_TAMBAH = 100   # batas jumlah unit yang boleh ditambah sekali input

    def __init__(self):
        self._db = PenyimpananAlat()   # objek yang mengurus SQL
        self._data = {}                # semua alat: {kode: objek Alat}
        self.kategori = set()          # semua kategori (set = otomatis tanpa duplikat)

    # Mengisi memori dari database (dipanggil saat aplikasi mulai atau saat pemulihan).
    def muat(self, conn):
        self._data, self.kategori = self._db.muat(conn)

    # Menulis isi memori ke database.
    def simpan(self, conn):
        self._db.simpan(self._data.values(), self.kategori, conn)

    # Menambah satu objek Alat yang sudah jadi.
    # (Menu aplikasi saat ini memakai tambahBanyak(), bukan fungsi ini.)
    def tambah(self, alat):
        # Rapikan input: buang spasi di tepi, kode jadi huruf besar,
        # kategori jadi huruf kapital di awal tiap kata (title case).
        alat.kode = alat.kode.strip().upper()
        alat.nama = alat.nama.strip()
        alat.kategori = alat.kategori.strip().title()
        # Teks kosong dianggap False, jadi salah satu kosong akan ditolak.
        if not (alat.kode and alat.nama and alat.kategori):
            raise ValueError("Kode, nama, dan kategori alat wajib diisi.")
        if alat.kode in self._data:
            raise ValueError(f"Kode alat {alat.kode} sudah terdaftar.")
        self._data[alat.kode] = alat
        self.kategori.add(alat.kategori)

    # Mencari nomor urut berikutnya untuk sebuah awalan kode.
    # Contoh: jika LAP-01 dan LAP-02 sudah ada, hasil untuk awalan "LAP" adalah 3.
    def _nomorBerikut(self, awalan):
        terbesar = 0
        awalanKode = awalan + "-"   # "LAP" menjadi "LAP-"
        for kode in self._data:
            angka = kode[len(awalanKode):]   # bagian setelah awalan, calon nomor
            # Hanya hitung kode yang benar-benar berawalan sama dan sisanya berupa angka.
            if kode.startswith(awalanKode) and angka.isdecimal():
                terbesar = max(terbesar, int(angka))
        return terbesar + 1

    # Menambah satu atau banyak unit alat sekaligus (dipakai menu "Tambah alat").
    # Contoh: kode "LAP", jumlah 3 -> LAP-01, LAP-02, LAP-03.
    def tambahBanyak(self, kode, nama, kategori, jumlah):
        # Rapikan input. rstrip("-") membuang tanda minus di ujung ("LAP-" menjadi "LAP").
        kode = kode.strip().upper().rstrip("-")
        nama = nama.strip()
        kategori = kategori.strip().title()
        if not (kode and nama and kategori):
            raise ValueError("Kode, nama, dan kategori alat wajib diisi.")
        # Perbandingan berantai: jumlah harus di antara 1 dan MAKS_TAMBAH.
        if not 1 <= jumlah <= self.MAKS_TAMBAH:
            raise ValueError(f"Jumlah unit harus 1 sampai {self.MAKS_TAMBAH}.")

        # Tentukan daftar kode yang akan dibuat.
        if jumlah == 1:
            daftarKode = [kode]   # satu unit: kode dipakai apa adanya
        else:
            # Banyak unit: lanjutkan nomor terakhir. {nomor:02d} = dua digit, contoh 01, 02, ...
            nomorAwal = self._nomorBerikut(kode)
            daftarKode = [f"{kode}-{nomor:02d}" for nomor in range(nomorAwal, nomorAwal + jumlah)]

        # Validasi seluruh kode lebih dahulu agar kegagalan tidak menyisakan data parsial.
        # Dua hal diperiksa: ada kode kembar di dalam daftar itu sendiri,
        # atau ada kode yang sudah terdaftar. Jika ada, seluruh penambahan dibatalkan.
        if len(set(daftarKode)) != len(daftarKode) or any(k in self._data for k in daftarKode):
            # Cari kode pertama yang bentrok untuk ditampilkan di pesan error.
            duplikat = next((k for k in daftarKode if k in self._data), daftarKode[0])
            raise ValueError(f"Kode alat {duplikat} sudah terdaftar.")

        # Semua aman: buat objek Alat untuk tiap kode, lalu masukkan ke memori.
        daftarAlat = [Alat(kodeBaru, nama, kategori) for kodeBaru in daftarKode]
        for alat in daftarAlat:
            self._data[alat.kode] = alat
        self.kategori.add(kategori)
        return daftarAlat   # dikembalikan agar menu bisa menampilkan "LAP-01 s/d LAP-03"

    # Mengubah nama dan/atau kategori. Isian kosong berarti "tidak diubah".
    def edit(self, kode, nama="", kategori=""):
        alat = self.ambil(kode)   # error otomatis jika kode tidak ditemukan
        # "or": jika input kosong (False), pakai nilai lama.
        alat.nama = nama.strip() or alat.nama
        alat.kategori = kategori.strip().title() or alat.kategori
        self.kategori.add(alat.kategori)

    # Menghapus alat dari memori.
    def hapus(self, kode):
        alat = self.ambil(kode)
        # Aturan bisnis: alat yang pernah dipinjam tidak boleh dihapus (riwayatnya harus tetap ada).
        if alat.pernahDipinjam:
            raise ValueError(f"Alat {kode} tidak dapat dihapus karena sudah memiliki riwayat peminjaman.")
        # Baris di database ikut terhapus nanti saat simpan() dijalankan.
        del self._data[kode]

    # Mencari alat berdasarkan kode, nama, atau kategori (pencocokan sebagian, huruf besar/kecil diabaikan).
    def cari(self, kriteria, kata):
        if kriteria not in ("kode", "nama", "kategori"):
            raise ValueError("Kriteria pencarian harus kode, nama, atau kategori.")
        kata = kata.lower()
        # getattr(alat, "nama") sama dengan alat.nama, tetapi nama atributnya bisa berupa variabel.
        return [alat for alat in self._data.values() if kata in getattr(alat, kriteria).lower()]

    # Mengambil satu alat berdasarkan kode. Jika tidak ada, lempar error.
    def ambil(self, kode):
        if kode not in self._data:
            raise ValueError(f"Alat dengan kode {kode} tidak ditemukan.")
        return self._data[kode]

    # Mengembalikan semua alat sebagai list (salinan, jadi kamus aslinya aman dari perubahan).
    def semua(self):
        return list(self._data.values())

    # Menambah kategori baru tanpa harus menambah alat.
    def tambahKategori(self, nama):
        nama = nama.strip().title()
        if not nama:
            raise ValueError("Nama kategori wajib diisi.")
        if nama in self.kategori:
            raise ValueError(f"Kategori {nama} sudah ada.")
        self.kategori.add(nama)   # baru masuk database saat simpan() dijalankan

    # Menyaring alat berdasarkan status (Tersedia / Dipinjam / Pemeliharaan).
    def filterStatus(self, status):
        return [alat for alat in self._data.values() if alat.status == status]

    # Alat yang kondisinya tidak baik. Yang dicek adalah KONDISI (bukan status),
    # jadi alat rusak yang sedang dipelihara juga ikut muncul.
    def alatRusak(self):
        return [alat for alat in self._data.values() if alat.kondisi != KondisiAlat.BAIK]

    # Jumlah alat yang bisa dipinjam sekarang.
    def jumlahTersedia(self):
        return len(self.filterStatus(StatusAlat.TERSEDIA))

    # Daftar alat yang sedang dalam pemeliharaan.
    def daftarPemeliharaan(self):
        return self.filterStatus(StatusAlat.PEMELIHARAAN)