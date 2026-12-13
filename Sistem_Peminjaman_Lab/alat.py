# Data alat: enum, model, repository MySQL, dan manager.
from enum import Enum


class KondisiAlat(Enum):
    BAIK = "Baik"
    RUSAK_RINGAN = "Rusak ringan"
    RUSAK_BERAT = "Rusak berat"


class StatusAlat(Enum):
    TERSEDIA = "Tersedia"
    DIPINJAM = "Dipinjam"
    PEMELIHARAAN = "Pemeliharaan"


class Alat:
    def __init__(self, kode, nama, kategori):
        self.kode = kode
        self.nama = nama
        self.kategori = kategori
        self.kondisi = KondisiAlat.BAIK
        self.status = StatusAlat.TERSEDIA
        self.trxAktif = None
        self.pernahDipinjam = False

    def tersedia(self):
        return self.status == StatusAlat.TERSEDIA

    def tandaiDipinjam(self, idTrx):
        self.status = StatusAlat.DIPINJAM
        self.trxAktif = idTrx
        self.pernahDipinjam = True

    def terimaKembali(self, kondisi):
        self.kondisi = kondisi
        self.status = StatusAlat.TERSEDIA if kondisi == KondisiAlat.BAIK else StatusAlat.PEMELIHARAAN

    def selesaiTrx(self, idTrx):
        if self.trxAktif == idTrx:
            self.trxAktif = None

    def selesaiPemeliharaan(self):
        if self.status != StatusAlat.PEMELIHARAAN:
            raise ValueError(f"Alat {self.kode} tidak sedang dalam pemeliharaan.")
        self.kondisi = KondisiAlat.BAIK
        self.status = StatusAlat.TERSEDIA


class PenyimpananAlat:
    """Membaca dan menulis tabel kategori serta alat di MySQL."""

    def muat(self, conn):
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT nama FROM kategori ORDER BY nama")
        kategori = {row["nama"] for row in cursor.fetchall()}

        cursor.execute("SELECT kode, nama, kategori, kondisi, status FROM alat ORDER BY kode")
        data = {}
        for row in cursor.fetchall():
            alat = Alat(row["kode"], row["nama"], row["kategori"])
            alat.kondisi = KondisiAlat(row["kondisi"])
            alat.status = StatusAlat(row["status"])
            data[alat.kode] = alat
        cursor.close()
        return data, kategori

    def simpan(self, daftarAlat, kategori, conn):
        daftarAlat = list(daftarAlat)
        kategori = sorted(kategori)
        cursor = conn.cursor()

        if kategori:
            cursor.executemany(
                """
                INSERT INTO kategori (nama) VALUES (%s) AS data_baru
                ON DUPLICATE KEY UPDATE nama = data_baru.nama
                """,
                [(nama,) for nama in kategori],
            )

        if daftarAlat:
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
            kode = [a.kode for a in daftarAlat]
            placeholder = ", ".join(["%s"] * len(kode))
            cursor.execute(f"DELETE FROM alat WHERE kode NOT IN ({placeholder})", kode)
        else:
            cursor.execute("DELETE FROM alat")
        cursor.close()


class AlatManager:
    MAKS_TAMBAH = 100

    def __init__(self):
        self._db = PenyimpananAlat()
        self._data = {}
        self.kategori = set()

    def muat(self, conn):
        self._data, self.kategori = self._db.muat(conn)

    def simpan(self, conn):
        self._db.simpan(self._data.values(), self.kategori, conn)

    def tambah(self, alat):
        alat.kode = alat.kode.strip().upper()
        alat.nama = alat.nama.strip()
        alat.kategori = alat.kategori.strip().title()
        if not (alat.kode and alat.nama and alat.kategori):
            raise ValueError("Kode, nama, dan kategori alat wajib diisi.")
        if alat.kode in self._data:
            raise ValueError(f"Kode alat {alat.kode} sudah terdaftar.")
        self._data[alat.kode] = alat
        self.kategori.add(alat.kategori)

    def _nomorBerikut(self, awalan):
        terbesar = 0
        awalanKode = awalan + "-"
        for kode in self._data:
            angka = kode[len(awalanKode):]
            if kode.startswith(awalanKode) and angka.isdecimal():
                terbesar = max(terbesar, int(angka))
        return terbesar + 1

    def tambahBanyak(self, kode, nama, kategori, jumlah):
        kode = kode.strip().upper().rstrip("-")
        nama = nama.strip()
        kategori = kategori.strip().title()
        if not (kode and nama and kategori):
            raise ValueError("Kode, nama, dan kategori alat wajib diisi.")
        if not 1 <= jumlah <= self.MAKS_TAMBAH:
            raise ValueError(f"Jumlah unit harus 1 sampai {self.MAKS_TAMBAH}.")

        if jumlah == 1:
            daftarKode = [kode]
        else:
            nomorAwal = self._nomorBerikut(kode)
            daftarKode = [f"{kode}-{nomor:02d}" for nomor in range(nomorAwal, nomorAwal + jumlah)]

        # Validasi seluruh kode lebih dahulu agar kegagalan tidak menyisakan data parsial.
        if len(set(daftarKode)) != len(daftarKode) or any(k in self._data for k in daftarKode):
            duplikat = next((k for k in daftarKode if k in self._data), daftarKode[0])
            raise ValueError(f"Kode alat {duplikat} sudah terdaftar.")

        daftarAlat = [Alat(kodeBaru, nama, kategori) for kodeBaru in daftarKode]
        for alat in daftarAlat:
            self._data[alat.kode] = alat
        self.kategori.add(kategori)
        return daftarAlat

    def edit(self, kode, nama="", kategori=""):
        alat = self.ambil(kode)
        alat.nama = nama.strip() or alat.nama
        alat.kategori = kategori.strip().title() or alat.kategori
        self.kategori.add(alat.kategori)

    def hapus(self, kode):
        alat = self.ambil(kode)
        if alat.pernahDipinjam:
            raise ValueError(f"Alat {kode} tidak dapat dihapus karena sudah memiliki riwayat peminjaman.")
        del self._data[kode]

    def cari(self, kriteria, kata):
        if kriteria not in ("kode", "nama", "kategori"):
            raise ValueError("Kriteria pencarian harus kode, nama, atau kategori.")
        kata = kata.lower()
        return [alat for alat in self._data.values() if kata in getattr(alat, kriteria).lower()]

    def ambil(self, kode):
        if kode not in self._data:
            raise ValueError(f"Alat dengan kode {kode} tidak ditemukan.")
        return self._data[kode]

    def semua(self):
        return list(self._data.values())

    def tambahKategori(self, nama):
        nama = nama.strip().title()
        if not nama:
            raise ValueError("Nama kategori wajib diisi.")
        if nama in self.kategori:
            raise ValueError(f"Kategori {nama} sudah ada.")
        self.kategori.add(nama)

    def filterStatus(self, status):
        return [alat for alat in self._data.values() if alat.status == status]

    def alatRusak(self):
        return [alat for alat in self._data.values() if alat.kondisi != KondisiAlat.BAIK]

    def jumlahTersedia(self):
        return len(self.filterStatus(StatusAlat.TERSEDIA))

    def daftarPemeliharaan(self):
        return self.filterStatus(StatusAlat.PEMELIHARAAN)