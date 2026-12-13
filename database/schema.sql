-- Skema MySQL 8.4 untuk Sistem Peminjaman Peralatan Laboratorium.
-- Jalankan file ini sekali pada MySQL Server sebelum menjalankan aplikasi.
-- CREATE IF NOT EXISTS menjaga agar eksekusi ulang tidak menghapus data.

CREATE DATABASE IF NOT EXISTS db_laboratorium
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE db_laboratorium;

-- Daftar kategori yang menjadi referensi bagi tabel alat.
CREATE TABLE IF NOT EXISTS kategori (
    nama VARCHAR(100) NOT NULL,
    PRIMARY KEY (nama)
) ENGINE=InnoDB;

-- Identitas mahasiswa yang dapat melakukan peminjaman.
CREATE TABLE IF NOT EXISTS mahasiswa (
    nim VARCHAR(20) NOT NULL,
    nama VARCHAR(120) NOT NULL,
    no_hp VARCHAR(13) NOT NULL,
    PRIMARY KEY (nim),
    CONSTRAINT chk_mahasiswa_no_hp
        CHECK (CHAR_LENGTH(no_hp) BETWEEN 10 AND 13)
) ENGINE=InnoDB;

-- Data inventaris. Kategori, kondisi, dan status mengikuti nilai pada kode Python.
CREATE TABLE IF NOT EXISTS alat (
    kode VARCHAR(40) NOT NULL,
    nama VARCHAR(150) NOT NULL,
    kategori VARCHAR(100) NOT NULL,
    kondisi ENUM('Baik', 'Rusak ringan', 'Rusak berat') NOT NULL DEFAULT 'Baik',
    status ENUM('Tersedia', 'Dipinjam', 'Pemeliharaan') NOT NULL DEFAULT 'Tersedia',
    PRIMARY KEY (kode),
    INDEX idx_alat_kategori (kategori),
    INDEX idx_alat_status (status),
    CONSTRAINT fk_alat_kategori
        FOREIGN KEY (kategori) REFERENCES kategori (nama)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Satu transaksi dimiliki oleh satu mahasiswa.
CREATE TABLE IF NOT EXISTS transaksi (
    id VARCHAR(20) NOT NULL,
    nim VARCHAR(20) NOT NULL,
    tgl_pinjam DATE NOT NULL,
    batas_kembali DATE NOT NULL,
    status ENUM('Dipinjam', 'Sebagian dikembalikan', 'Selesai') NOT NULL DEFAULT 'Dipinjam',
    PRIMARY KEY (id),
    INDEX idx_transaksi_mahasiswa_tanggal (nim, tgl_pinjam),
    CONSTRAINT chk_transaksi_tanggal
        CHECK (batas_kembali >= tgl_pinjam),
    CONSTRAINT fk_transaksi_mahasiswa
        FOREIGN KEY (nim) REFERENCES mahasiswa (nim)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Satu baris mewakili satu alat di dalam satu transaksi.
-- Primary key gabungan mencegah kode alat yang sama tercatat dua kali pada transaksi yang sama.
CREATE TABLE IF NOT EXISTS detail_peminjaman (
    id_trx VARCHAR(20) NOT NULL,
    kode_alat VARCHAR(40) NOT NULL,
    sudah_kembali BOOLEAN NOT NULL DEFAULT FALSE,
    tgl_kembali DATE NULL,
    kondisi_kembali ENUM('Baik', 'Rusak ringan', 'Rusak berat') NULL,
    hari_terlambat INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (id_trx, kode_alat),
    INDEX idx_detail_kode_alat (kode_alat),
    CONSTRAINT chk_detail_pengembalian
        CHECK (
            (sudah_kembali = FALSE AND tgl_kembali IS NULL AND kondisi_kembali IS NULL)
            OR
            (sudah_kembali = TRUE AND tgl_kembali IS NOT NULL AND kondisi_kembali IS NOT NULL)
        ),
    CONSTRAINT fk_detail_transaksi
        FOREIGN KEY (id_trx) REFERENCES transaksi (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_detail_alat
        FOREIGN KEY (kode_alat) REFERENCES alat (kode)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Tabel dibuat kosong. Data awal dimasukkan melalui menu aplikasi.
