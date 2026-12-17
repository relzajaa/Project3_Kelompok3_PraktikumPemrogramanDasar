# Data transaksi: model, repository MySQL, dan manager.
#
# File ini berisi 4 bagian:
# 1. StatusTransaksi                : pilihan status transaksi yang tetap (enum)
# 2. DetailPeminjaman & Transaksi   : model, yaitu data + perilaku sebuah peminjaman
# 3. PenyimpananTransaksi           : khusus mengurus SQL (baca/tulis tabel di MySQL)
# 4. TransaksiManager               : menyimpan semua transaksi di memori + aturan bisnis
from collections import Counter  # untuk menghitung jumlah kemunculan (dipakai di statistik)
from datetime import date, timedelta  # date = tanggal, timedelta = selisih hari
from enum import Enum

from .alat import KondisiAlat
from .mahasiswa import Mahasiswa


# Status sebuah transaksi peminjaman.
class StatusTransaksi(Enum):
    DIPINJAM = "Dipinjam"  # belum ada alat yang kembali
    SEBAGIAN_DIKEMBALIKAN = "Sebagian dikembalikan"  # baru sebagian alat yang kembali
    SELESAI = "Selesai"  # semua alat sudah kembali


# Model: catatan untuk SATU alat di dalam sebuah transaksi.
# Satu transaksi bisa punya banyak DetailPeminjaman.
class DetailPeminjaman:
    # Saat baru dibuat, alat dianggap belum kembali, jadi data pengembaliannya masih kosong.
    def __init__(self, alat):
        self.alat = alat
        self.sudahKembali = False
        self.tglKembali = None  # None = belum dikembalikan
        self.kondisiKembali = None
        self.hariTerlambat = 0  # jumlah hari lewat dari batas kembali

    # Mencatat pengembalian alat. `batas` adalah tanggal paling lambat untuk mengembalikan.
    def prosesKembali(self, kondisi, tgl, batas):
        self.sudahKembali = True
        self.tglKembali = tgl
        self.kondisiKembali = kondisi
        # (tgl - batas).days = selisih hari. max(0, ...) agar kembali lebih awal tidak bernilai negatif.
        self.hariTerlambat = max(0, (tgl - batas).days)

    # True jika alat ini sudah dikembalikan.
    def isKembali(self):
        return self.sudahKembali


# Model: mewakili SATU transaksi peminjaman oleh seorang mahasiswa.
class Transaksi:
    MAKS_HARI = 7  # batas maksimal lama peminjaman

    # Contoh: Transaksi("TRX001", mahasiswa, 3) -> dipinjam hari ini, harus kembali 3 hari lagi.
    def __init__(self, idTrx, mahasiswa, hari=MAKS_HARI, tglPinjam=None):
        self.id = idTrx
        self.mahasiswa = mahasiswa
        self.daftarDetail = []  # berisi objek DetailPeminjaman
        # "or": jika tglPinjam kosong (None), pakai tanggal hari ini.
        self.tglPinjam = tglPinjam or date.today()
        self.batasKembali = self.tglPinjam + timedelta(days=hari)
        self.status = StatusTransaksi.DIPINJAM

    # Memasukkan satu alat ke transaksi ini.
    def tambahAlat(self, alat):
        self.daftarDetail.append(DetailPeminjaman(alat))
        alat.tandaiDipinjam(self.id)  # status alat berubah menjadi Dipinjam

    # Mengembalikan satu alat berdasarkan kodenya.
    def kembalikanAlat(self, kode, kondisi, tgl):
        # Tanggal yang tidak masuk akal langsung ditolak.
        if tgl < self.tglPinjam:
            raise ValueError("Tanggal kembali tidak boleh sebelum tanggal pinjam.")
        # Cari alat yang kodenya cocok dan belum dikembalikan.
        for detail in self.daftarDetail:
            if detail.alat.kode == kode and not detail.isKembali():
                detail.prosesKembali(kondisi, tgl, self.batasKembali)
                detail.alat.terimaKembali(kondisi)  # kondisi & status alat diperbarui
                detail.alat.selesaiTrx(self.id)  # alat dilepas dari transaksi ini
                self.hitungStatus()  # status transaksi ikut diperbarui
                return  # selesai, hentikan fungsi
        # Baris ini hanya tercapai jika alatnya tidak ditemukan di perulangan.
        raise ValueError(f"Alat {kode} tidak ada di transaksi {self.id} atau sudah dikembalikan.")

    # Menentukan status transaksi berdasarkan alat mana saja yang sudah kembali.
    def hitungStatus(self):
        kembali = [detail.isKembali() for detail in self.daftarDetail]  # contoh: [True, False]
        # "kembali and" penting karena all([]) bernilai True, padahal daftar kosong belum selesai.
        if kembali and all(kembali):
            self.status = StatusTransaksi.SELESAI
        elif any(kembali):
            self.status = StatusTransaksi.SEBAGIAN_DIKEMBALIKAN
        else:
            self.status = StatusTransaksi.DIPINJAM

    # True jika transaksi belum selesai (masih ada alat yang dipinjam).
    def aktif(self):
        return self.status != StatusTransaksi.SELESAI

    # Semua alat dalam transaksi, baik sudah maupun belum kembali.
    def daftarAlat(self):
        return [detail.alat for detail in self.daftarDetail]

    # Hanya alat yang masih dipegang peminjam.
    def alatBelumKembali(self):
        return [detail.alat for detail in self.daftarDetail if not detail.isKembali()]

    # True jika tanggal `tgl` sudah melewati batas kembali.
    def terlambat(self, tgl):
        return tgl > self.batasKembali


# Repository: satu-satunya kelas yang berisi SQL untuk tabel `transaksi` dan `detail_peminjaman`.
# Kelas ini tidak membuka koneksi sendiri; koneksi (`conn`) dikirim dari luar.
class PenyimpananTransaksi:
    """Membaca dan menulis transaksi serta detail_peminjaman di MySQL."""

    # Membaca semua transaksi dari database.
    # Mengembalikan kamus transaksi dengan kunci ID transaksi.
    def muat(self, mgrMahasiswa, mgrAlat, conn):
        # dictionary=True -> tiap baris hasil berupa kamus, jadi bisa ditulis row["nim"]
        cursor = conn.cursor(dictionary=True)
        # 1) Ambil data utama semua transaksi, lalu ubah tiap baris menjadi objek Transaksi.
        cursor.execute(
            "SELECT id, nim, tgl_pinjam, batas_kembali FROM transaksi ORDER BY tgl_pinjam, id"
        )
        data = {}
        for row in cursor.fetchall():
            mahasiswa = mgrMahasiswa.ambil(row["nim"])  # cari objek mahasiswa berdasarkan NIM
            hari = (row["batas_kembali"] - row["tgl_pinjam"]).days  # lama pinjam dalam hari
            trx = Transaksi(row["id"], mahasiswa, hari, row["tgl_pinjam"])
            trx.batasKembali = row["batas_kembali"]
            data[trx.id] = trx  # kunci kamus = ID transaksi
            mahasiswa.tambahTrx(trx.id)  # catat transaksi ini pada mahasiswanya

        # 2) Ambil rincian alat, lalu pasangkan ke transaksinya masing-masing.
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
            # Detail tanpa transaksi induk berarti datanya tidak konsisten.
            if trx is None:
                raise ValueError(f"Detail peminjaman merujuk transaksi {row['id_trx']} yang tidak ditemukan.")
            alat = mgrAlat.ambil(row["kode_alat"])
            detail = DetailPeminjaman(alat)
            alat.pernahDipinjam = True  # alat ini punya riwayat peminjaman
            if row["sudah_kembali"]:
                detail.prosesKembali(
                    # Teks dari database (misal "Baik") diubah kembali menjadi enum.
                    KondisiAlat(row["kondisi_kembali"]),
                    row["tgl_kembali"],
                    trx.batasKembali,
                )
                # Kondisi/status alat terkini dibaca dari tabel alat, bukan ditimpa riwayat lama.
                # Pakai jumlah hari terlambat yang tersimpan di database.
                detail.hariTerlambat = row["hari_terlambat"]
            # Belum kembali -> alat ditandai masih dipinjam.
            else:
                alat.tandaiDipinjam(trx.id)
            trx.daftarDetail.append(detail)

        # 3) Hitung status tiap transaksi. Yang sudah selesai dilepas dari transaksi aktif mahasiswa.
        for trx in data.values():
            trx.hitungStatus()
            if not trx.aktif():
                trx.mahasiswa.selesaiTrx(trx.id)
        cursor.close()
        return data

    # Menulis isi memori ke database (transaksi dulu, baru detailnya).
    def simpan(self, daftarTrx, conn):
        daftarTrx = list(daftarTrx)  # ubah ke list biasa agar bisa dipakai berulang
        cursor = conn.cursor()
        if daftarTrx:
            # INSERT ... ON DUPLICATE KEY UPDATE = "upsert":
            # transaksi baru -> ditambahkan, transaksi lama -> datanya diperbarui.
            # .value mengubah enum menjadi teks yang bisa disimpan di MySQL.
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

            # Kumpulkan semua detail menjadi satu daftar agar bisa disimpan sekaligus.
            # Satu tuple = satu baris di tabel detail_peminjaman.
            barisDetail = []
            for trx in daftarTrx:
                for detail in trx.daftarDetail:
                    barisDetail.append((
                        trx.id,
                        detail.alat.kode,
                        detail.sudahKembali,
                        detail.tglKembali,
                        # Alat yang belum kembali tidak punya kondisi, jadi disimpan sebagai NULL (None).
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
        # Tidak ada commit di sini; commit dilakukan dari luar, lewat MenuApp._simpan().


# Manager: menyimpan semua transaksi di memori (kamus `_data`) dan menjalankan aturan bisnis.
# Untuk bicara dengan database, manager memakai PenyimpananTransaksi.
class TransaksiManager:
    def __init__(self, mgrMahasiswa, mgrAlat):
        self._db = PenyimpananTransaksi()  # objek yang mengurus SQL
        self._data = {}  # semua transaksi: {id: objek Transaksi}
        self._counter = 0  # nomor urut ID terakhir
        self._mgrMahasiswa = mgrMahasiswa  # untuk mencari data mahasiswa
        self._mgrAlat = mgrAlat  # untuk mencari data alat

    # Mengisi memori dari database, lalu melanjutkan penomoran ID.
    def muat(self, conn):
        self._data = self._db.muat(self._mgrMahasiswa, self._mgrAlat, conn)
        self._counter = 0
        for idTrx in self._data:
            # Ambil bagian setelah "TRX", contoh: "TRX012" menjadi "012".
            angka = idTrx[3:] if idTrx.upper().startswith("TRX") else ""
            if angka.isdigit():
                self._counter = max(self._counter, int(angka))

    # Menulis isi memori ke database.
    def simpan(self, conn):
        self._db.simpan(self._data.values(), conn)

    # Membuat transaksi peminjaman baru. Semua syarat diperiksa dulu sebelum ada data yang diubah.
    # Contoh: buat(nim, ["LAP-01", "LAP-02"], 3)
    def buat(self, nim, listKode, hari=Transaksi.MAKS_HARI):
        # Syarat 1: mahasiswa belum mencapai batas transaksi aktif.
        mahasiswa = self._mgrMahasiswa.ambil(nim)
        if not mahasiswa.bolehPinjam():
            raise ValueError(
                f"{mahasiswa.nama} sudah memiliki {Mahasiswa.MAKS_TRX_AKTIF} transaksi aktif (batas maksimum)."
            )
        # Syarat 2: minimal satu alat dipilih.
        if not listKode:
            raise ValueError("Pilih minimal satu alat untuk dipinjam.")

        # Ambil objek alat dari tiap kode; kode yang diketik dua kali hanya dihitung sekali.
        daftarAlat = []
        for kode in listKode:
            alat = self._mgrAlat.ambil(kode)
            if alat not in daftarAlat:
                daftarAlat.append(alat)
        # Syarat 3: semua alat harus tersedia. Satu saja tidak tersedia, seluruh peminjaman batal.
        for alat in daftarAlat:
            if not alat.tersedia():
                raise ValueError(f"Alat {alat.kode} ({alat.nama}) tidak tersedia, status: {alat.status.value}.")
        # Syarat 4: perbandingan berantai, lama pinjam harus di antara 1 dan MAKS_HARI.
        if not 1 <= hari <= Transaksi.MAKS_HARI:
            raise ValueError(f"Lama pinjam harus 1 sampai {Transaksi.MAKS_HARI} hari.")

        # Semua aman: buat ID baru. {self._counter:03d} = tiga digit, contoh TRX001, TRX002, ...
        self._counter += 1
        trx = Transaksi(f"TRX{self._counter:03d}", mahasiswa, hari)
        for alat in daftarAlat:
            trx.tambahAlat(alat)
        self._data[trx.id] = trx
        mahasiswa.tambahTrx(trx.id)
        return trx  # dikembalikan agar menu bisa menampilkan hasilnya

    # Memproses pengembalian satu alat dari sebuah transaksi.
    def kembalikan(self, idTrx, kode, kondisi, tgl):
        if idTrx not in self._data:
            raise ValueError(f"Transaksi {idTrx} tidak ditemukan.")
        trx = self._data[idTrx]
        trx.kembalikanAlat(kode, kondisi, tgl)
        # Jika semua alat sudah kembali, transaksi aktif mahasiswa berkurang.
        if not trx.aktif():
            trx.mahasiswa.selesaiTrx(idTrx)

    # Mengembalikan semua transaksi sebagai list.
    def semua(self):
        return list(self._data.values())

    # Semua transaksi milik satu mahasiswa.
    def cariByMahasiswa(self, nim):
        self._mgrMahasiswa.ambil(nim)  # error otomatis jika NIM tidak ditemukan
        return [trx for trx in self._data.values() if trx.mahasiswa.nim == nim]

    # Transaksi yang sudah selesai, diurutkan dari yang terbaru.
    def riwayat(self, nim):
        selesai = [trx for trx in self.cariByMahasiswa(nim) if not trx.aktif()]
        return sorted(selesai, key=lambda trx: trx.tglPinjam, reverse=True)  # reverse=True: tanggal terbaru di atas

    # Menghitung berapa kali tiap nama alat dipinjam, diurutkan dari yang terbanyak.
    def alatTerpopuler(self):
        hitung = Counter()
        for trx in self._data.values():
            for detail in trx.daftarDetail:
                hitung[detail.alat.nama] += 1
        return hitung.most_common()

    # Menghitung jumlah transaksi tiap mahasiswa, diurutkan dari yang terbanyak.
    def mahasiswaTerAktif(self):
        return Counter(
            f"{trx.mahasiswa.nama} ({trx.mahasiswa.nim})" for trx in self._data.values()
        ).most_common()

    # Jumlah transaksi yang belum selesai.
    def jumlahAktif(self):
        return len([trx for trx in self._data.values() if trx.aktif()])

    # Jumlah transaksi selesai = total dikurangi yang aktif.
    def jumlahSelesai(self):
        return len(self._data) - self.jumlahAktif()

    # Merangkum semua statistik dalam satu kamus.
    def statistik(self):
        return {
            "alatTerpopuler": self.alatTerpopuler(),
            "mahasiswaTerAktif": self.mahasiswaTerAktif(),
            "jumlahSelesai": self.jumlahSelesai(),
            "jumlahAktif": self.jumlahAktif(),
        }