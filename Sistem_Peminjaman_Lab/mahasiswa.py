# Data mahasiswa: model, repository MySQL, dan manager (aturan + pengelolaan data).
#
# File ini berisi 3 bagian:
# 1. Mahasiswa            : model, yaitu data + perilaku satu mahasiswa
# 2. PenyimpananMahasiswa : khusus mengurus SQL (baca/tulis tabel di MySQL)
# 3. MahasiswaManager     : menyimpan semua mahasiswa di memori + aturan bisnis
from .database import DatabaseError


# Model: mewakili SATU mahasiswa peminjam.
class Mahasiswa:
    MAKS_TRX_AKTIF = 2   # batas transaksi aktif yang boleh dimiliki bersamaan
    MIN_HP = 10          # panjang minimal nomor HP
    MAX_HP = 13          # panjang maksimal nomor HP

    # Dipanggil otomatis saat membuat mahasiswa baru: Mahasiswa(nim, nama, noHp)
    def __init__(self, nim, nama, noHp):
        self.nim = nim
        self.nama = nama
        self.noHp = noHp
        self.trxAktif = set()       # ID transaksi yang masih berjalan (set = tanpa duplikat)
        self.statusAktif = False    # True jika sedang meminjam
        self.pernahPinjam = False   # penanda riwayat; yang pernah meminjam tidak boleh dihapus

    # Jumlah transaksi yang masih berjalan.
    def jumlahAktif(self):
        return len(self.trxAktif)

    # True jika mahasiswa belum mencapai batas transaksi aktif.
    def bolehPinjam(self):
        return self.jumlahAktif() < self.MAKS_TRX_AKTIF

    # Dipanggil saat mahasiswa membuat transaksi peminjaman.
    def tambahTrx(self, idTrx):
        self.trxAktif.add(idTrx)
        self.statusAktif = True
        self.pernahPinjam = True    # mahasiswa ini sekarang punya riwayat

    # Dipanggil saat semua alat dalam sebuah transaksi sudah kembali.
    def selesaiTrx(self, idTrx):
        # discard() tidak error walaupun ID-nya tidak ada di dalam set.
        self.trxAktif.discard(idTrx)
        # Tetap aktif jika masih ada transaksi lain yang berjalan.
        self.statusAktif = len(self.trxAktif) > 0


# Repository: satu-satunya kelas yang berisi SQL untuk tabel `mahasiswa`.
# Kelas ini tidak membuka koneksi sendiri; koneksi (`conn`) dikirim dari luar.
class PenyimpananMahasiswa:
    """Membaca dan menulis tabel mahasiswa di MySQL."""

    # Membaca semua mahasiswa dari database.
    # Mengembalikan kamus mahasiswa dengan kunci NIM.
    def muat(self, conn):
        # dictionary=True -> tiap baris hasil berupa kamus, jadi bisa ditulis row["nama"]
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT nim, nama, no_hp FROM mahasiswa ORDER BY nim")
        # Ubah tiap baris menjadi objek Mahasiswa.
        data = {
            row["nim"]: Mahasiswa(row["nim"], row["nama"], row["no_hp"])
            for row in cursor.fetchall()
        }
        cursor.close()
        return data

    # Menulis isi memori ke database.
    def simpan(self, daftar, conn):
        daftar = list(daftar)   # ubah ke list biasa agar bisa dipakai berulang
        cursor = conn.cursor()
        if daftar:
            # Upsert: NIM baru -> ditambahkan, NIM lama -> datanya diperbarui.
            cursor.executemany(
                """
                INSERT INTO mahasiswa (nim, nama, no_hp)
                VALUES (%s, %s, %s) AS data_baru
                ON DUPLICATE KEY UPDATE
                    nama = data_baru.nama,
                    no_hp = data_baru.no_hp
                """,
                [(m.nim, m.nama, m.noHp) for m in daftar],
            )
            # Hapus dari database mahasiswa yang sudah tidak ada di memori.
            # Placeholder dibuat sebanyak jumlah NIM, misalnya "%s, %s, %s".
            # Nilainya tetap dikirim sebagai parameter (aman dari SQL injection).
            nims = [m.nim for m in daftar]
            placeholder = ", ".join(["%s"] * len(nims))
            cursor.execute(f"DELETE FROM mahasiswa WHERE nim NOT IN ({placeholder})", nims)
        else:
            # Tidak ada mahasiswa di memori -> kosongkan tabel.
            # (Cabang ini perlu karena "NOT IN ()" dengan daftar kosong bukan SQL yang valid.)
            cursor.execute("DELETE FROM mahasiswa")
        cursor.close()
        # Tidak ada commit di sini; commit dilakukan dari luar, lewat MenuApp._simpan().


# Manager: menyimpan semua mahasiswa di memori (kamus `_data`) dan menjalankan aturan bisnis.
# Untuk bicara dengan database, manager memakai PenyimpananMahasiswa.
class MahasiswaManager:
    """Mengelola data mahasiswa. Cache dictionary memakai NIM sebagai kunci."""

    def __init__(self):
        self._db = PenyimpananMahasiswa()   # objek yang mengurus SQL
        self._data = {}                     # semua mahasiswa: {nim: objek Mahasiswa}

    # Mengisi memori dari database.
    def muat(self, conn):
        self._data = self._db.muat(conn)

    # Menulis isi memori ke database.
    def simpan(self, conn):
        self._db.simpan(self._data.values(), conn)

    # Validasi nama dan nomor HP, dipakai oleh tambah() dan edit().
    def _periksa(self, nama, noHp):
        if not nama:
            raise ValueError("Nama mahasiswa wajib diisi.")
        # Ditolak jika ada karakter selain angka, atau panjangnya di luar MIN_HP sampai MAX_HP.
        if not noHp.isdigit() or not Mahasiswa.MIN_HP <= len(noHp) <= Mahasiswa.MAX_HP:
            raise ValueError(
                f"No. HP wajib diisi, hanya berisi angka, {Mahasiswa.MIN_HP} sampai {Mahasiswa.MAX_HP} digit."
            )

    # Mendaftarkan mahasiswa baru.
    def tambah(self, nim, nama, noHp):
        # Rapikan input: buang spasi di tepi.
        nim, nama, noHp = nim.strip(), nama.strip(), noHp.strip()
        if not nim:
            raise ValueError("NIM wajib diisi.")
        if nim in self._data:
            raise ValueError(f"NIM {nim} sudah terdaftar.")
        self._periksa(nama, noHp)
        self._data[nim] = Mahasiswa(nim, nama, noHp)

    # Mengubah nama dan/atau nomor HP. Isian kosong berarti "tidak diubah".
    def edit(self, nim, nama="", noHp=""):
        mhs = self.ambil(nim)   # error otomatis jika NIM tidak ditemukan
        # "or": jika input kosong (False), pakai nilai lama.
        nama = nama.strip() or mhs.nama
        noHp = noHp.strip() or mhs.noHp
        self._periksa(nama, noHp)   # diperiksa dulu sebelum data diubah
        mhs.nama = nama
        mhs.noHp = noHp

    # Menghapus mahasiswa dari memori.
    def hapus(self, nim):
        mhs = self.ambil(nim)
        # Aturan bisnis: mahasiswa yang punya riwayat transaksi tidak boleh dihapus.
        if mhs.pernahPinjam:
            raise ValueError(f"{mhs.nama} tidak dapat dihapus karena sudah memiliki riwayat transaksi.")
        # Baris di database ikut terhapus nanti saat simpan() dijalankan.
        del self._data[nim]

    # Mencari mahasiswa berdasarkan NIM atau nama (pencocokan sebagian, huruf besar/kecil diabaikan).
    def cari(self, kata):
        kata = kata.lower()
        return [mhs for mhs in self._data.values() if kata in mhs.nim.lower() or kata in mhs.nama.lower()]

    # Mengambil satu mahasiswa berdasarkan NIM. Jika tidak ada, lempar error.
    def ambil(self, nim):
        if nim not in self._data:
            raise ValueError(f"Mahasiswa dengan NIM {nim} tidak ditemukan.")
        return self._data[nim]

    # Mengembalikan semua mahasiswa sebagai list.
    def semua(self):
        return list(self._data.values())