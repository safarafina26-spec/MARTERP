-- =============================================================================
-- MATERP (Madura Tobacco Enterprise Resource Planning)
-- Database Schema: materp_db
-- =============================================================================

CREATE DATABASE IF NOT EXISTS materp_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE materp_db;

-- 1. Tabel users (Autentikasi & RBAC)
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  nama_lengkap VARCHAR(120) NOT NULL,
  role ENUM('admin', 'ketua', 'petani') NOT NULL DEFAULT 'petani',
  petani_id INT NULL,
  aktif TINYINT(1) NOT NULL DEFAULT 1,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  diperbarui_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Tabel petani
CREATE TABLE IF NOT EXISTS petani (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_petani VARCHAR(30) NOT NULL UNIQUE,
  nama VARCHAR(120) NOT NULL,
  nik VARCHAR(20) NOT NULL UNIQUE,
  no_hp VARCHAR(25) NOT NULL,
  alamat TEXT NOT NULL,
  desa VARCHAR(80) NOT NULL,
  kecamatan VARCHAR(80) NOT NULL,
  kelompok_tani VARCHAR(100) NOT NULL DEFAULT 'Poktan Tembakau Sejahtera Pamekasan',
  luas_lahan_ha DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  status ENUM('aktif', 'nonaktif') NOT NULL DEFAULT 'aktif',
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  diperbarui_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

ALTER TABLE users
  ADD CONSTRAINT fk_users_petani
  FOREIGN KEY (petani_id) REFERENCES petani(id)
  ON DELETE SET NULL ON UPDATE CASCADE;

-- 3. Tabel pemasok
CREATE TABLE IF NOT EXISTS pemasok (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_pemasok VARCHAR(30) NOT NULL UNIQUE,
  nama_pemasok VARCHAR(150) NOT NULL,
  kategori ENUM('bibit', 'pupuk', 'pestisida', 'alat', 'campuran') NOT NULL DEFAULT 'campuran',
  kontak_person VARCHAR(100) NOT NULL,
  no_hp VARCHAR(25) NOT NULL,
  email VARCHAR(120) NULL,
  alamat TEXT NOT NULL,
  kota VARCHAR(80) NOT NULL DEFAULT 'Pamekasan',
  status ENUM('aktif', 'nonaktif') NOT NULL DEFAULT 'aktif',
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 4. Tabel barang (Master barang kebutuhan pertanian & hasil panen tembakau)
CREATE TABLE IF NOT EXISTS barang (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_barang VARCHAR(30) NOT NULL UNIQUE,
  nama_barang VARCHAR(150) NOT NULL,
  kategori ENUM('bibit', 'pupuk', 'pestisida', 'alat', 'tembakau') NOT NULL,
  satuan VARCHAR(30) NOT NULL,
  stok DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  stok_minimum DECIMAL(12,2) NOT NULL DEFAULT 10.00,
  harga_satuan DECIMAL(14,2) NOT NULL DEFAULT 0.00,
  keterangan TEXT NULL,
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  diperbarui_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT chk_barang_stok_non_negatif CHECK (stok >= 0)
) ENGINE=InnoDB;

-- 5. Tabel pengadaan
CREATE TABLE IF NOT EXISTS pengadaan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_pengadaan VARCHAR(40) NOT NULL UNIQUE,
  pemasok_id INT NOT NULL,
  user_id INT NOT NULL,
  tanggal_pengadaan DATE NOT NULL,
  status ENUM('draft', 'dipesan', 'diterima', 'batal') NOT NULL DEFAULT 'dipesan',
  total_biaya DECIMAL(15,2) NOT NULL DEFAULT 0.00,
  catatan TEXT NULL,
  diterima_pada DATETIME NULL,
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_pengadaan_pemasok FOREIGN KEY (pemasok_id) REFERENCES pemasok(id) ON UPDATE CASCADE,
  CONSTRAINT fk_pengadaan_user FOREIGN KEY (user_id) REFERENCES users(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 6. Tabel detail_pengadaan
CREATE TABLE IF NOT EXISTS detail_pengadaan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  pengadaan_id INT NOT NULL,
  barang_id INT NOT NULL,
  jumlah DECIMAL(12,2) NOT NULL,
  harga_satuan DECIMAL(14,2) NOT NULL,
  subtotal DECIMAL(15,2) NOT NULL,
  CONSTRAINT fk_det_pengadaan_header FOREIGN KEY (pengadaan_id) REFERENCES pengadaan(id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_det_pengadaan_barang FOREIGN KEY (barang_id) REFERENCES barang(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 7. Tabel lahan
CREATE TABLE IF NOT EXISTS lahan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_lahan VARCHAR(30) NOT NULL UNIQUE,
  petani_id INT NOT NULL,
  nama_lahan VARCHAR(120) NOT NULL,
  lokasi_desa VARCHAR(100) NOT NULL,
  kecamatan VARCHAR(80) NOT NULL,
  luas_ha DECIMAL(10,2) NOT NULL,
  jenis_tanah VARCHAR(80) NOT NULL DEFAULT 'Litosol / Mediteran',
  status_lahan ENUM('siap_tanam', 'sedang_tanam', 'panen', 'istirahat') NOT NULL DEFAULT 'siap_tanam',
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_lahan_petani FOREIGN KEY (petani_id) REFERENCES petani(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 8. Tabel budidaya
CREATE TABLE IF NOT EXISTS budidaya (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_budidaya VARCHAR(40) NOT NULL UNIQUE,
  lahan_id INT NOT NULL,
  petani_id INT NOT NULL,
  varietas VARCHAR(100) NOT NULL,
  tanggal_tanam DATE NOT NULL,
  fase ENUM('penanaman', 'pemupukan', 'perawatan', 'siap_panen', 'selesai') NOT NULL DEFAULT 'penanaman',
  tanggal_aktivitas DATE NOT NULL,
  barang_id INT NULL,
  jumlah_barang DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  biaya_operasional DECIMAL(14,2) NOT NULL DEFAULT 0.00,
  catatan_perawatan TEXT NULL,
  user_id INT NOT NULL,
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_budidaya_lahan FOREIGN KEY (lahan_id) REFERENCES lahan(id) ON UPDATE CASCADE,
  CONSTRAINT fk_budidaya_petani FOREIGN KEY (petani_id) REFERENCES petani(id) ON UPDATE CASCADE,
  CONSTRAINT fk_budidaya_barang FOREIGN KEY (barang_id) REFERENCES barang(id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_budidaya_user FOREIGN KEY (user_id) REFERENCES users(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 9. Tabel produksi
CREATE TABLE IF NOT EXISTS produksi (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_produksi VARCHAR(40) NOT NULL UNIQUE,
  budidaya_id INT NOT NULL,
  lahan_id INT NOT NULL,
  petani_id INT NOT NULL,
  barang_tembakau_id INT NOT NULL,
  tanggal_panen DATE NOT NULL,
  jumlah_kg DECIMAL(12,2) NOT NULL,
  kualitas ENUM('Grade A - Daun Atas', 'Grade B - Daun Tengah', 'Grade C - Daun Bawah') NOT NULL DEFAULT 'Grade A - Daun Atas',
  kadar_air_persen DECIMAL(5,2) NOT NULL DEFAULT 14.00,
  lokasi_lahan VARCHAR(150) NOT NULL,
  catatan TEXT NULL,
  user_id INT NOT NULL,
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_produksi_budidaya FOREIGN KEY (budidaya_id) REFERENCES budidaya(id) ON UPDATE CASCADE,
  CONSTRAINT fk_produksi_lahan FOREIGN KEY (lahan_id) REFERENCES lahan(id) ON UPDATE CASCADE,
  CONSTRAINT fk_produksi_petani FOREIGN KEY (petani_id) REFERENCES petani(id) ON UPDATE CASCADE,
  CONSTRAINT fk_produksi_barang FOREIGN KEY (barang_tembakau_id) REFERENCES barang(id) ON UPDATE CASCADE,
  CONSTRAINT fk_produksi_user FOREIGN KEY (user_id) REFERENCES users(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 10. Tabel persediaan (Mutasi stok masuk/keluar)
CREATE TABLE IF NOT EXISTS persediaan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_mutasi VARCHAR(40) NOT NULL UNIQUE,
  barang_id INT NOT NULL,
  jenis_mutasi ENUM('masuk', 'keluar') NOT NULL,
  sumber_modul ENUM('pengadaan', 'budidaya', 'produksi', 'penjualan', 'penyesuaian') NOT NULL,
  referensi_kode VARCHAR(40) NULL,
  jumlah DECIMAL(12,2) NOT NULL,
  stok_sebelum DECIMAL(12,2) NOT NULL,
  stok_sesudah DECIMAL(12,2) NOT NULL,
  tanggal_mutasi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  keterangan TEXT NULL,
  user_id INT NOT NULL,
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  CONSTRAINT fk_persediaan_barang FOREIGN KEY (barang_id) REFERENCES barang(id) ON UPDATE CASCADE,
  CONSTRAINT fk_persediaan_user FOREIGN KEY (user_id) REFERENCES users(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 11. Tabel pelanggan
CREATE TABLE IF NOT EXISTS pelanggan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_pelanggan VARCHAR(30) NOT NULL UNIQUE,
  nama_pelanggan VARCHAR(150) NOT NULL,
  jenis ENUM('pabrik_rokok', 'pengepul', 'pedagang_besar', 'ekspor') NOT NULL DEFAULT 'pengepul',
  kontak_person VARCHAR(100) NOT NULL,
  no_hp VARCHAR(25) NOT NULL,
  alamat TEXT NOT NULL,
  kota VARCHAR(80) NOT NULL DEFAULT 'Pamekasan',
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 12. Tabel penjualan
CREATE TABLE IF NOT EXISTS penjualan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_penjualan VARCHAR(40) NOT NULL UNIQUE,
  pelanggan_id INT NOT NULL,
  user_id INT NOT NULL,
  tanggal_penjualan DATE NOT NULL,
  total_jumlah_kg DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  total_harga DECIMAL(15,2) NOT NULL DEFAULT 0.00,
  metode_pembayaran ENUM('tunai', 'transfer', 'tempo') NOT NULL DEFAULT 'transfer',
  status_pembayaran ENUM('belum_lunas', 'lunas') NOT NULL DEFAULT 'lunas',
  status_transaksi ENUM('draft', 'selesai', 'batal') NOT NULL DEFAULT 'selesai',
  catatan TEXT NULL,
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_penjualan_pelanggan FOREIGN KEY (pelanggan_id) REFERENCES pelanggan(id) ON UPDATE CASCADE,
  CONSTRAINT fk_penjualan_user FOREIGN KEY (user_id) REFERENCES users(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 13. Tabel detail_penjualan
CREATE TABLE IF NOT EXISTS detail_penjualan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  penjualan_id INT NOT NULL,
  barang_id INT NOT NULL,
  jumlah_kg DECIMAL(12,2) NOT NULL,
  harga_per_kg DECIMAL(14,2) NOT NULL,
  subtotal DECIMAL(15,2) NOT NULL,
  CONSTRAINT fk_det_penjualan_header FOREIGN KEY (penjualan_id) REFERENCES penjualan(id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_det_penjualan_barang FOREIGN KEY (barang_id) REFERENCES barang(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 14. Tabel keuangan
CREATE TABLE IF NOT EXISTS keuangan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode_transaksi VARCHAR(40) NOT NULL UNIQUE,
  tanggal DATE NOT NULL,
  jenis ENUM('pemasukan', 'pengeluaran') NOT NULL,
  kategori ENUM('penjualan_tembakau', 'pengadaan_barang', 'biaya_operasional', 'iuran_anggota', 'lainnya') NOT NULL,
  jumlah DECIMAL(15,2) NOT NULL,
  referensi_modul VARCHAR(30) NULL,
  referensi_kode VARCHAR(40) NULL,
  keterangan TEXT NOT NULL,
  user_id INT NOT NULL,
  is_simulasi TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_keuangan_user FOREIGN KEY (user_id) REFERENCES users(id) ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 15. Tabel audit_log (Riwayat transaksi & aktivitas keamanan)
CREATE TABLE IF NOT EXISTS audit_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  username VARCHAR(50) NOT NULL,
  role VARCHAR(20) NOT NULL,
  aksi VARCHAR(60) NOT NULL,
  modul VARCHAR(40) NOT NULL,
  referensi_kode VARCHAR(50) NULL,
  detail TEXT NULL,
  ip_address VARCHAR(50) NULL,
  dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
