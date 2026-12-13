# Data mahasiswa: model, repository MySQL, dan manager (aturan + pengelolaan data).
from .database import DatabaseError


class Mahasiswa:
    MAKS_TRX_AKTIF = 2
    MIN_HP = 10
    MAX_HP = 13

    def __init__(self, nim, nama, noHp):
        self.nim = nim
        self.nama = nama
        self.noHp = noHp
        self.trxAktif = set()
        self.statusAktif = False
        self.pernahPinjam = False

    def jumlahAktif(self):
        return len(self.trxAktif)

    def bolehPinjam(self):
        return self.jumlahAktif() < self.MAKS_TRX_AKTIF

    def tambahTrx(self, idTrx):
        self.trxAktif.add(idTrx)
        self.statusAktif = True
        self.pernahPinjam = True

    def selesaiTrx(self, idTrx):
        self.trxAktif.discard(idTrx)
        self.statusAktif = len(self.trxAktif) > 0


class PenyimpananMahasiswa:
    """Membaca dan menulis tabel mahasiswa di MySQL."""

    def muat(self, conn):
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT nim, nama, no_hp FROM mahasiswa ORDER BY nim")
        data = {
            row["nim"]: Mahasiswa(row["nim"], row["nama"], row["no_hp"])
            for row in cursor.fetchall()
        }
        cursor.close()
        return data

    def simpan(self, daftar, conn):
        daftar = list(daftar)
        cursor = conn.cursor()
        if daftar:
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
            nims = [m.nim for m in daftar]
            placeholder = ", ".join(["%s"] * len(nims))
            cursor.execute(f"DELETE FROM mahasiswa WHERE nim NOT IN ({placeholder})", nims)
        else:
            cursor.execute("DELETE FROM mahasiswa")
        cursor.close()


class MahasiswaManager:
    """Mengelola data mahasiswa. Cache dictionary memakai NIM sebagai kunci."""

    def __init__(self):
        self._db = PenyimpananMahasiswa()
        self._data = {}

    def muat(self, conn):
        self._data = self._db.muat(conn)

    def simpan(self, conn):
        self._db.simpan(self._data.values(), conn)

    def _periksa(self, nama, noHp):
        if not nama:
            raise ValueError("Nama mahasiswa wajib diisi.")
        if not noHp.isdigit() or not Mahasiswa.MIN_HP <= len(noHp) <= Mahasiswa.MAX_HP:
            raise ValueError(
                f"No. HP wajib diisi, hanya berisi angka, {Mahasiswa.MIN_HP} sampai {Mahasiswa.MAX_HP} digit."
            )

    def tambah(self, nim, nama, noHp):
        nim, nama, noHp = nim.strip(), nama.strip(), noHp.strip()
        if not nim:
            raise ValueError("NIM wajib diisi.")
        if nim in self._data:
            raise ValueError(f"NIM {nim} sudah terdaftar.")
        self._periksa(nama, noHp)
        self._data[nim] = Mahasiswa(nim, nama, noHp)

    def edit(self, nim, nama="", noHp=""):
        mhs = self.ambil(nim)
        nama = nama.strip() or mhs.nama
        noHp = noHp.strip() or mhs.noHp
        self._periksa(nama, noHp)
        mhs.nama = nama
        mhs.noHp = noHp

    def hapus(self, nim):
        mhs = self.ambil(nim)
        if mhs.pernahPinjam:
            raise ValueError(f"{mhs.nama} tidak dapat dihapus karena sudah memiliki riwayat transaksi.")
        del self._data[nim]

    def cari(self, kata):
        kata = kata.lower()
        return [mhs for mhs in self._data.values() if kata in mhs.nim.lower() or kata in mhs.nama.lower()]

    def ambil(self, nim):
        if nim not in self._data:
            raise ValueError(f"Mahasiswa dengan NIM {nim} tidak ditemukan.")
        return self._data[nim]

    def semua(self):
        return list(self._data.values())
