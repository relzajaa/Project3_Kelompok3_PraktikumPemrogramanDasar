# Data transaksi: model, repository MySQL, dan manager.
from collections import Counter
from datetime import date, timedelta
from enum import Enum

from .alat import KondisiAlat
from .mahasiswa import Mahasiswa


class StatusTransaksi(Enum):
    DIPINJAM = "Dipinjam"
    SEBAGIAN_DIKEMBALIKAN = "Sebagian dikembalikan"
    SELESAI = "Selesai"


class DetailPeminjaman:
    def __init__(self, alat):
        self.alat = alat
        self.sudahKembali = False
        self.tglKembali = None
        self.kondisiKembali = None
        self.hariTerlambat = 0

    def prosesKembali(self, kondisi, tgl, batas):
        self.sudahKembali = True
        self.tglKembali = tgl
        self.kondisiKembali = kondisi
        self.hariTerlambat = max(0, (tgl - batas).days)

    def isKembali(self):
        return self.sudahKembali


class Transaksi:
    MAKS_HARI = 7

    def __init__(self, idTrx, mahasiswa, hari=MAKS_HARI, tglPinjam=None):
        self.id = idTrx
        self.mahasiswa = mahasiswa
        self.daftarDetail = []
        self.tglPinjam = tglPinjam or date.today()
        self.batasKembali = self.tglPinjam + timedelta(days=hari)
        self.status = StatusTransaksi.DIPINJAM

    def tambahAlat(self, alat):
        self.daftarDetail.append(DetailPeminjaman(alat))
        alat.tandaiDipinjam(self.id)

    def kembalikanAlat(self, kode, kondisi, tgl):
        if tgl < self.tglPinjam:
            raise ValueError("Tanggal kembali tidak boleh sebelum tanggal pinjam.")
        for detail in self.daftarDetail:
            if detail.alat.kode == kode and not detail.isKembali():
                detail.prosesKembali(kondisi, tgl, self.batasKembali)
                detail.alat.terimaKembali(kondisi)
                detail.alat.selesaiTrx(self.id)
                self.hitungStatus()
                return
        raise ValueError(f"Alat {kode} tidak ada di transaksi {self.id} atau sudah dikembalikan.")

    def hitungStatus(self):
        kembali = [detail.isKembali() for detail in self.daftarDetail]
        if kembali and all(kembali):
            self.status = StatusTransaksi.SELESAI
        elif any(kembali):
            self.status = StatusTransaksi.SEBAGIAN_DIKEMBALIKAN
        else:
            self.status = StatusTransaksi.DIPINJAM

    def aktif(self):
        return self.status != StatusTransaksi.SELESAI

    def daftarAlat(self):
        return [detail.alat for detail in self.daftarDetail]

    def alatBelumKembali(self):
        return [detail.alat for detail in self.daftarDetail if not detail.isKembali()]

    def terlambat(self, tgl):
        return tgl > self.batasKembali


class PenyimpananTransaksi:
    """Membaca dan menulis transaksi serta detail_peminjaman di MySQL."""

    def muat(self, mgrMahasiswa, mgrAlat, conn):
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, nim, tgl_pinjam, batas_kembali FROM transaksi ORDER BY tgl_pinjam, id"
        )
        data = {}
        for row in cursor.fetchall():
            mahasiswa = mgrMahasiswa.ambil(row["nim"])
            hari = (row["batas_kembali"] - row["tgl_pinjam"]).days
            trx = Transaksi(row["id"], mahasiswa, hari, row["tgl_pinjam"])
            trx.batasKembali = row["batas_kembali"]
            data[trx.id] = trx
            mahasiswa.tambahTrx(trx.id)

        cursor.execute(
            """
            SELECT id_trx, kode_alat, sudah_kembali, tgl_kembali,
                   kondisi_kembali, hari_terlambat
            FROM detail_peminjaman
            ORDER BY id_trx, kode_alat
            """
        )
        for row in cursor.fetchall():
            trx = data.get(row["id_trx"])
            if trx is None:
                raise ValueError(f"Detail peminjaman merujuk transaksi {row['id_trx']} yang tidak ditemukan.")
            alat = mgrAlat.ambil(row["kode_alat"])
            detail = DetailPeminjaman(alat)
            alat.pernahDipinjam = True
            if row["sudah_kembali"]:
                detail.prosesKembali(
                    KondisiAlat(row["kondisi_kembali"]),
                    row["tgl_kembali"],
                    trx.batasKembali,
                )
                # Kondisi/status alat terkini dibaca dari tabel alat, bukan ditimpa riwayat lama.
                detail.hariTerlambat = row["hari_terlambat"]
            else:
                alat.tandaiDipinjam(trx.id)
            trx.daftarDetail.append(detail)

        for trx in data.values():
            trx.hitungStatus()
            if not trx.aktif():
                trx.mahasiswa.selesaiTrx(trx.id)
        cursor.close()
        return data

    def simpan(self, daftarTrx, conn):
        daftarTrx = list(daftarTrx)
        cursor = conn.cursor()
        if daftarTrx:
            cursor.executemany(
                """
                INSERT INTO transaksi (id, nim, tgl_pinjam, batas_kembali, status)
                VALUES (%s, %s, %s, %s, %s) AS data_baru
                ON DUPLICATE KEY UPDATE
                    nim = data_baru.nim,
                    tgl_pinjam = data_baru.tgl_pinjam,
                    batas_kembali = data_baru.batas_kembali,
                    status = data_baru.status
                """,
                [
                    (t.id, t.mahasiswa.nim, t.tglPinjam, t.batasKembali, t.status.value)
                    for t in daftarTrx
                ],
            )

            barisDetail = []
            for trx in daftarTrx:
                for detail in trx.daftarDetail:
                    barisDetail.append((
                        trx.id,
                        detail.alat.kode,
                        detail.sudahKembali,
                        detail.tglKembali,
                        detail.kondisiKembali.value if detail.kondisiKembali else None,
                        detail.hariTerlambat,
                    ))
            if barisDetail:
                cursor.executemany(
                    """
                    INSERT INTO detail_peminjaman
                        (id_trx, kode_alat, sudah_kembali, tgl_kembali, kondisi_kembali, hari_terlambat)
                    VALUES (%s, %s, %s, %s, %s, %s) AS data_baru
                    ON DUPLICATE KEY UPDATE
                        sudah_kembali = data_baru.sudah_kembali,
                        tgl_kembali = data_baru.tgl_kembali,
                        kondisi_kembali = data_baru.kondisi_kembali,
                        hari_terlambat = data_baru.hari_terlambat
                    """,
                    barisDetail,
                )
        cursor.close()


class TransaksiManager:
    def __init__(self, mgrMahasiswa, mgrAlat):
        self._db = PenyimpananTransaksi()
        self._data = {}
        self._counter = 0
        self._mgrMahasiswa = mgrMahasiswa
        self._mgrAlat = mgrAlat

    def muat(self, conn):
        self._data = self._db.muat(self._mgrMahasiswa, self._mgrAlat, conn)
        self._counter = 0
        for idTrx in self._data:
            angka = idTrx[3:] if idTrx.upper().startswith("TRX") else ""
            if angka.isdigit():
                self._counter = max(self._counter, int(angka))

    def simpan(self, conn):
        self._db.simpan(self._data.values(), conn)

    def buat(self, nim, listKode, hari=Transaksi.MAKS_HARI):
        mahasiswa = self._mgrMahasiswa.ambil(nim)
        if not mahasiswa.bolehPinjam():
            raise ValueError(
                f"{mahasiswa.nama} sudah memiliki {Mahasiswa.MAKS_TRX_AKTIF} transaksi aktif (batas maksimum)."
            )
        if not listKode:
            raise ValueError("Pilih minimal satu alat untuk dipinjam.")

        daftarAlat = []
        for kode in listKode:
            alat = self._mgrAlat.ambil(kode)
            if alat not in daftarAlat:
                daftarAlat.append(alat)
        for alat in daftarAlat:
            if not alat.tersedia():
                raise ValueError(f"Alat {alat.kode} ({alat.nama}) tidak tersedia, status: {alat.status.value}.")
        if not 1 <= hari <= Transaksi.MAKS_HARI:
            raise ValueError(f"Lama pinjam harus 1 sampai {Transaksi.MAKS_HARI} hari.")

        self._counter += 1
        trx = Transaksi(f"TRX{self._counter:03d}", mahasiswa, hari)
        for alat in daftarAlat:
            trx.tambahAlat(alat)
        self._data[trx.id] = trx
        mahasiswa.tambahTrx(trx.id)
        return trx

    def kembalikan(self, idTrx, kode, kondisi, tgl):
        if idTrx not in self._data:
            raise ValueError(f"Transaksi {idTrx} tidak ditemukan.")
        trx = self._data[idTrx]
        trx.kembalikanAlat(kode, kondisi, tgl)
        if not trx.aktif():
            trx.mahasiswa.selesaiTrx(idTrx)

    def semua(self):
        return list(self._data.values())

    def cariByMahasiswa(self, nim):
        self._mgrMahasiswa.ambil(nim)
        return [trx for trx in self._data.values() if trx.mahasiswa.nim == nim]

    def riwayat(self, nim):
        selesai = [trx for trx in self.cariByMahasiswa(nim) if not trx.aktif()]
        return sorted(selesai, key=lambda trx: trx.tglPinjam, reverse=True)

    def alatTerpopuler(self):
        hitung = Counter()
        for trx in self._data.values():
            for detail in trx.daftarDetail:
                hitung[detail.alat.nama] += 1
        return hitung.most_common()

    def mahasiswaTerAktif(self):
        return Counter(
            f"{trx.mahasiswa.nama} ({trx.mahasiswa.nim})" for trx in self._data.values()
        ).most_common()

    def jumlahAktif(self):
        return len([trx for trx in self._data.values() if trx.aktif()])

    def jumlahSelesai(self):
        return len(self._data) - self.jumlahAktif()

    def statistik(self):
        return {
            "alatTerpopuler": self.alatTerpopuler(),
            "mahasiswaTerAktif": self.mahasiswaTerAktif(),
            "jumlahSelesai": self.jumlahSelesai(),
            "jumlahAktif": self.jumlahAktif(),
        }
