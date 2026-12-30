# Panduan UAT (User Acceptance Testing) MATERP

**Aplikasi:** MATERP (Madura Tobacco Enterprise Resource Planning)  
**URL Lokal:** `http://127.0.0.1:8000`  
**Akun Uji [SIMULASI]** (kata sandi semua akun: `password123`):
- **Admin:** `admin`
- **Ketua Kelompok Tani:** `ketua`
- **Petani Anggota:** `petani1` (H. Moh. Sahlan)

## Skenario Uji UAT

| ID | Modul | Langkah Uji | Hasil Diharapkan |
|---|---|---|---|
| UAT-01 | Autentikasi & RBAC | Login sebagai `petani1`, coba akses menu Keuangan / Pengadaan | Menu Keuangan/Pengadaan tersembunyi; API `/api/keuangan` mengembalikan HTTP 403. |
| UAT-02 | Dashboard ERP | Login sebagai `admin`, buka Dashboard | Tampil KPI jumlah petani, stok tembakau, pengadaan, penjualan, kas, serta 2 grafik Chart.js. |
| UAT-03 | Data Petani | Tambah, cari, ubah, dan hapus data petani baru | Data tersimpan di MySQL `petani`, muncul di pencarian, dan tercatat di `audit_log`. |
| UAT-04 | Data Pemasok | Tambah dan ubah data pemasok | Data tersimpan di tabel `pemasok`. |
| UAT-05 | Pengadaan & Stok | Buat pengadaan berstatus `dipesan`, lalu klik **Terima Barang** | Stok barang di `barang` & `persediaan` bertambah; pengeluaran tercatat di `keuangan`. |
| UAT-06 | Budidaya & Validasi | Catat budidaya memakai pupuk melebihi stok gudang | Sistem menolak dengan pesan stok tidak mencukupi (HTTP 400), stok tidak menjadi negatif. |
| UAT-07 | Produksi & Stok | Catat hasil panen 100 kg Grade A | Stok tembakau Grade A bertambah 100 kg dan muncul mutasi `masuk` di `persediaan`. |
| UAT-08 | Penjualan & Kas | Jual 50 kg tembakau Grade A status `selesai` & `lunas` | Stok tembakau berkurang 50 kg; pemasukan otomatis tercatat di `keuangan`. |
| UAT-09 | Laporan | Buka 6 jenis laporan (Pengadaan, Persediaan, Budidaya, Produksi, Penjualan, Keuangan) | Semua tabel laporan tampil akurat sesuai transaksi terbaru. |
| UAT-10 | Backup & Audit | Klik **Buat Backup Sekarang** di menu Audit & Backup | File JSON backup terbentuk di folder `backups/` dan dapat diunduh. |
