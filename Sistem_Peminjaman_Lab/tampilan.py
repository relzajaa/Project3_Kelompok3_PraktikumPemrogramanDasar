# Fungsi bantu mencetak tampilan di terminal: teks rata tengah, warna, kotak, dan tabel.
# File ini hanya mengatur tampilan, tidak menyimpan data.
# Contoh pemakaian: import tampilan; tampilan.judulHalaman("Menu Utama", utama=True)
import os      # perintah sistem (hapus layar, aktifkan warna)
import re      # mencari pola di dalam teks (regex)
import shutil  # membaca ukuran terminal

LEBAR_KOTAK = 68  # lebar standar kotak dan judul (karakter)
SIMBOL = "♦"      # simbol hiasan judul utama (ganti di sini jika ingin simbol lain)

# Kode warna dan gaya teks di terminal.
# Tidak tampil di layar; mengubah warna/gaya teks yang dicetak sesudahnya.
RESET = "\033[0m"         # kembalikan warna dan gaya ke normal
PUTIH = "\033[97m"        # putih terang
KUNING = "\033[93m"       # kuning terang
HIJAU = "\033[92m"        # hijau terang (pesan sukses)
MERAH = "\033[91m"        # merah terang (pesan error)
TEBAL = "\033[1m"         # mulai teks tebal
TIDAK_TEBAL = "\033[22m"  # matikan tebal saja (warna tetap)

# Garis kotak dan simbol selalu dicetak kuning
POLA_KUNING = re.compile("[┌┐└┘┬┴─│╔╗╚╝═║╞╡╪" + SIMBOL + "]+")  # cocok dengan deretan karakter garis/simbol
# Kode warna di atas, dipakai untuk menghitung panjang teks yang benar-benar tampil
POLA_KODE = re.compile(r"\033\[[0-9;]*m")  # cocok dengan semua kode warna/gaya

# Ikon dan warna untuk tiap jenis pesan
JENIS_PESAN = {                  # jenis pesan -> (ikon, warna)
    "sukses": ("[OK] ", HIJAU),  # berhasil: hijau
    "error": ("[!] ", MERAH),    # gagal: merah
    "info": ("[i] ", PUTIH),     # biasa: putih
}                                # akhir kamus

os.system("")  # trik agar warna tampil di terminal Windows

# Lebar terminal saat ini (jumlah karakter).
def lebarLayar():                                       # tanpa parameter
    return shutil.get_terminal_size((100, 30)).columns  # jumlah kolom terminal (cadangan: 100)

# Hapus isi layar.
def bersihkan():                                      # tanpa parameter
    os.system("cls" if os.name == "nt" else "clear")  # Windows: cls, Linux/Mac: clear

# Buat teks menjadi tebal.
def tebal(teks):                       # teks = tulisan yang ditebalkan
    return TEBAL + teks + TIDAK_TEBAL  # apit teks dengan kode tebal

# Panjang teks yang tampil di layar (kode warna tidak dihitung).
def panjang(teks):                       # teks = tulisan yang dihitung
    return len(POLA_KODE.sub("", teks))  # buang kode warna, lalu hitung sisanya

# Letakkan teks di tengah ruang selebar `lebar` dengan spasi kiri-kanan.
def tengahkan(teks, lebar):                         # teks = tulisan, lebar = lebar ruang
    sisa = max(0, lebar - panjang(teks))            # ruang kosong (minimal 0)
    kiri = sisa // 2                                # separuh untuk spasi kiri
    return " " * kiri + teks + " " * (sisa - kiri)  # sisanya di kanan (pas walau ganjil)

# Spasi di kiri agar blok selebar `lebarBlok` berada di tengah layar.
def margin(lebarBlok):                                    # lebarBlok = lebar blok
    return " " * max(0, (lebarLayar() - lebarBlok) // 2)  # separuh sisa lebar layar (minimal 0)

# Beri warna pada teks; garis dan simbol tetap kuning.
def warnai(teks, warna=PUTIH):  # warna bawaan putih
    teks = POLA_KUNING.sub(KUNING + r"\g<0>" + warna, teks)  # \g<0> = karakter yang cocok
    return warna + teks + RESET  # beri warna, RESET di akhir agar tidak menempel

# Cetak satu baris teks tepat di tengah layar.
def tengah(teks, warna=PUTIH):                           # teks = tulisan, warna = warna teks
    print(warnai(tengahkan(teks, lebarLayar()), warna))  # tengahkan, beri warna, cetak

# Cetak beberapa baris sebagai satu blok yang berada di tengah layar.
def blok(baris):                                          # baris = daftar teks
    spasi = margin(max(panjang(teks) for teks in baris))  # margin dari baris terpanjang agar sejajar
    for teks in baris:                                    # tiap baris
        print(spasi + warnai(teks))                       # margin + teks berwarna

# Bersihkan layar lalu cetak judul halaman. Simbol hanya dipakai pada judul utama.
def judulHalaman(teks, utama=False):                  # utama=True: judul dengan simbol
    bersihkan()                                       # mulai dari layar kosong
    if utama:                                         # jika judul utama
        teks = f"{SIMBOL}  {teks}  {SIMBOL}"          # apit judul dengan simbol
    lebar = LEBAR_KOTAK - 2                           # lebar dalam kotak (tanpa 2 garis tepi)
    print()                                           # baris kosong di atas
    blok(["╔" + "═" * lebar + "╗",                    # garis atas
          "║" + tengahkan(tebal(teks), lebar) + "║",  # judul tebal di tengah
          "╚" + "═" * lebar + "╝"])                   # garis bawah
    print()                                           # baris kosong di bawah

# Cetak judul bagian (tebal dan rata tengah).
def subjudul(teks):      # teks = judul bagian
    tengah(tebal(teks))  # tebalkan, cetak di tengah

# Cetak kotak berisi daftar teks. Judul boleh dikosongkan.
def kotak(judul, isi):   # judul = judul kotak (boleh kosong), isi = daftar baris
    lebar = LEBAR_KOTAK  # mulai dari lebar standar
    for teks in isi:  # lebarkan kotak jika ada baris yang terlalu panjang
        lebar = max(lebar, len(teks) + 4)                             # +4 = 2 garis tepi + 2 spasi pinggir
    baris = ["┌" + "─" * (lebar - 2) + "┐"]                           # garis atas
    if judul:                                                         # jika ada judul
        baris.append("│" + tengahkan(tebal(judul), lebar - 2) + "│")  # judul tebal di tengah
        baris.append("╞" + "═" * (lebar - 2) + "╡")                   # garis pemisah judul
    for teks in isi:                                                  # tiap baris isi
        baris.append("│ " + teks.ljust(lebar - 4) + " │")             # ljust = isi spasi kanan agar garis lurus
    baris.append("└" + "─" * (lebar - 2) + "┘")                       # garis bawah
    blok(baris)                                                       # cetak di tengah layar
    print()                                                           # baris kosong di bawah

# Garis mendatar tabel, misalnya garis atas, garis bawah, atau pemisah judul.
def garisTabel(lebar, kiri, sambung, kanan, isi="─"):                                     # lebar = lebar kolom; kiri/sambung/kanan = karakter ujung dan persimpangan
    return kiri + sambung.join([isi * (lebarKolom + 2) for lebarKolom in lebar]) + kanan  # tiap kolom selebar lebar + 2 (ruang spasi pinggir)

# Satu baris tabel. Teks yang terlalu panjang dipotong; judul kolom dibuat tebal.
def barisTabel(isiBaris, lebar, judul=False):          # judul=True: baris judul kolom
    hasil = []                                         # wadah teks tiap kolom
    for teks, lebarKolom in zip(isiBaris, lebar):      # pasangkan isi dengan lebar kolomnya
        if len(teks) > lebarKolom:                     # jika terlalu panjang
            teks = teks[:lebarKolom - 1] + "…"         # potong, akhiri "…" (panjang pas kolom)
        if judul:                                      # baris judul
            teks = tebal(tengahkan(teks, lebarKolom))  # tengah dan tebal
        else:                                          # baris data
            teks = teks.ljust(lebarKolom)              # rata kiri
        hasil.append(teks)                             # simpan
    return "│ " + " │ ".join(hasil) + " │"             # gabung kolom dengan garis tegak

# Cetak tabel. `header` = daftar judul kolom, `baris` = daftar baris data.
def tabel(header, baris):                                             # header = judul kolom, baris = data
    if not baris:                                                     # jika data kosong
        pesan("Tidak ada data untuk ditampilkan.")                    # beri tahu pengguna
        return                                                        # berhenti
    baris = [[str(isi) for isi in satuBaris] for satuBaris in baris]  # ubah semua isi jadi teks

    # lebar tiap kolom = teks terpanjang di kolom itu
    lebar = [len(judul) for judul in header]    # mulai dari panjang judul
    for satuBaris in baris:                     # tiap baris data
        for i, isi in enumerate(satuBaris):     # i = nomor kolom
            lebar[i] = max(lebar[i], len(isi))  # simpan yang terpanjang

    # jika tabel lebih lebar dari layar, kolom terlebar dipersempit
    lebihan = sum(lebar) + 3 * len(lebar) + 1 - lebarLayar()           # lebar tabel (kolom + 3 per kolom + 1) dikurangi layar
    if lebihan > 0:                                                    # jika kelebihan
        kolomTerlebar = lebar.index(max(lebar))                        # cari kolom terlebar
        lebar[kolomTerlebar] = max(8, lebar[kolomTerlebar] - lebihan)  # kecilkan, minimal 8

    tampil = [garisTabel(lebar, "┌", "┬", "┐"),       # garis atas
              barisTabel(header, lebar, judul=True),  # judul kolom
              garisTabel(lebar, "╞", "╪", "╡", "═")]  # garis ganda pemisah judul
    for satuBaris in baris:                           # tiap baris data
        tampil.append(barisTabel(satuBaris, lebar))   # tambahkan baris
    tampil.append(garisTabel(lebar, "└", "┴", "┘"))   # garis bawah
    blok(tampil)                                      # cetak di tengah layar
    print()                                           # baris kosong di bawah

# Cetak pesan berwarna. Jenis: "info" (putih), "sukses" (hijau), "error" (merah).
def pesan(teks, jenis="info"):        # jenis bawaan "info"
    ikon, warna = JENIS_PESAN[jenis]  # ambil ikon dan warna jenisnya
    tengah(ikon + teks, warna)        # cetak di tengah dengan warna
    print()                           # baris kosong di bawah

# Tampilkan pertanyaan dan kembalikan jawaban pengguna (tanpa spasi di pinggir).
def tanya(pertanyaan):                                                # pertanyaan = teks prompt
    jawaban = input(margin(LEBAR_KOTAK) + PUTIH + pertanyaan + ": ")  # tampilkan prompt sejajar kotak, tunggu ketikan
    print(RESET, end="")                                              # kembalikan warna normal (tanpa baris baru)
    return jawaban.strip()                                            # buang spasi di pinggir jawaban

# Tahan layar sampai pengguna menekan Enter.
def tekanEnter():                                                            # tanpa parameter
    input(margin(LEBAR_KOTAK) + PUTIH + "Tekan Enter untuk melanjutkan...")  # tunggu Enter
    print(RESET, end="")                                                     # kembalikan warna normal
