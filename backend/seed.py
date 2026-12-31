import os
from datetime import date, timedelta
from .config import APP_DIR, DB_NAME
from .db import get_connection
from .security import hash_password


def init_schema_and_seed(reset: bool = False):
    schema_path = os.path.join(APP_DIR, "database", "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = get_connection(use_db=False)
    try:
        with conn.cursor() as cur:
            if reset:
                cur.execute(f"DROP DATABASE IF EXISTS `{DB_NAME}`")
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(use_db=True)
    try:
        with conn.cursor() as cur:
            for stmt in [s.strip() for s in schema_sql.split(";") if s.strip()]:
                upper_stmt = stmt.upper()
                if upper_stmt.startswith("CREATE DATABASE") or upper_stmt.startswith("USE "):
                    continue
                cur.execute(stmt)
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(use_db=True)
    try:
        conn.begin()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM users")
            if cur.fetchone()["cnt"] > 0 and not reset:
                conn.commit()
                return

            # 1. Seed Petani (SIMULASI - Pamekasan, Madura)
            petani_data = [
                ("PTN-001", "H. Moh. Sahlan [SIMULASI]", "3528011205750001", "081234560101", "Dusun Tengah RT 02/RW 01", "Samatan", "Proppo", "Poktan Tembakau Sejahtera", 1.80, "aktif", 1),
                ("PTN-002", "Hj. Siti Aminah [SIMULASI]", "3528024508800002", "081234560102", "Dusun Barat RT 04/RW 02", "Pademawu Timur", "Pademawu", "Poktan Tembakau Sejahtera", 1.25, "aktif", 1),
                ("PTN-003", "Ahmad Fauzi [SIMULASI]", "3528031803850003", "081234560103", "Dusun Krajan RT 01/RW 03", "Larangan Luar", "Larangan", "Poktan Tembakau Sejahtera", 2.10, "aktif", 1),
                ("PTN-004", "Slamet Riyadi [SIMULASI]", "3528042209820004", "081234560104", "Dusun Timur RT 03/RW 01", "Kertagena Tengah", "Kadur", "Poktan Tembakau Sejahtera", 1.50, "aktif", 1),
                ("PTN-005", "M. Zainal Abidin [SIMULASI]", "3528051011880005", "081234560105", "Dusun Selatan RT 02/RW 04", "Pegantenan", "Pegantenan", "Poktan Tembakau Sejahtera", 0.95, "aktif", 1),
            ]
            cur.executemany(
                """
                INSERT INTO petani (kode_petani, nama, nik, no_hp, alamat, desa, kecamatan, kelompok_tani, luas_lahan_ha, status, is_simulasi)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                petani_data,
            )

            cur.execute("SELECT id, kode_petani FROM petani ORDER BY id")
            petani_map = {r["kode_petani"]: r["id"] for r in cur.fetchall()}

            # 2. Seed Users (Password semua akun simulasi: password123)
            pwd_hash = hash_password("password123")
            users_data = [
                ("admin", pwd_hash, "Administrator MATERP [SIMULASI]", "admin", None, 1),
                ("ketua", pwd_hash, "H. Abdul Ghofur (Ketua Poktan) [SIMULASI]", "ketua", None, 1),
                ("petani1", pwd_hash, "H. Moh. Sahlan [SIMULASI]", "petani", petani_map["PTN-001"], 1),
                ("petani2", pwd_hash, "Hj. Siti Aminah [SIMULASI]", "petani", petani_map["PTN-002"], 1),
            ]
            cur.executemany(
                """
                INSERT INTO users (username, password_hash, nama_lengkap, role, petani_id, aktif)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                users_data,
            )
            cur.execute("SELECT id, username FROM users")
            user_map = {r["username"]: r["id"] for r in cur.fetchall()}
            admin_id = user_map["admin"]

            # 3. Seed Pemasok (SIMULASI)
            pemasok_data = [
                ("PMS-001", "UD Tani Makmur Madura [SIMULASI]", "pupuk", "Bpk. Hasyim", "081330011221", "hasyim@tanimakmur.id", "Jl. Jokotole No. 45", "Pamekasan", "aktif", 1),
                ("PMS-002", "CV Bibit Unggul Prancak [SIMULASI]", "bibit", "Ibu Nurul", "081330011222", "nurul@bibitprancak.id", "Jl. Raya Sumenep KM 4", "Pamekasan", "aktif", 1),
                ("PMS-003", "Toko Agro Proteksi [SIMULASI]", "pestisida", "Bpk. Hendra", "081330011223", "hendra@agroproteksi.id", "Jl. Diponegoro No. 18", "Pamekasan", "aktif", 1),
                ("PMS-004", "Koperasi Sarana Tani [SIMULASI]", "alat", "Bpk. Mansur", "081330011224", "mansur@kopsaranatani.id", "Jl. Trunojoyo No. 88", "Pamekasan", "aktif", 1),
            ]
            cur.executemany(
                """
                INSERT INTO pemasok (kode_pemasok, nama_pemasok, kategori, kontak_person, no_hp, email, alamat, kota, status, is_simulasi)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                pemasok_data,
            )
            cur.execute("SELECT id, kode_pemasok FROM pemasok")
            pemasok_map = {r["kode_pemasok"]: r["id"] for r in cur.fetchall()}

            # 4. Seed Barang (Kebutuhan Pertanian & Hasil Panen Tembakau)
            barang_data = [
                ("BRG-001", "Bibit Tembakau Prancak 95 [SIMULASI]", "bibit", "paket", 40.00, 10.00, 175000.00, "Bibit unggul khas Pamekasan tahan kering", 1),
                ("BRG-002", "Pupuk NPK Phonska 50kg [SIMULASI]", "pupuk", "sak", 55.00, 15.00, 145000.00, "Pupuk majemuk fase vegetatif", 1),
                ("BRG-003", "Pupuk ZA Petro 50kg [SIMULASI]", "pupuk", "sak", 42.00, 12.00, 120000.00, "Pupuk nitrogen & sulfur untuk kualitas daun", 1),
                ("BRG-004", "Pestisida Decis 25EC 500ml [SIMULASI]", "pestisida", "botol", 28.00, 8.00, 95000.00, "Pengendali ulat grayak daun tembakau", 1),
                ("BRG-005", "Mulsa Plastik Perak Hitam [SIMULASI]", "alat", "roll", 15.00, 5.00, 320000.00, "Penutup bedengan lahan tembakau", 1),
                ("TBK-001", "Tembakau Rajangan Madura Grade A [SIMULASI]", "tembakau", "kg", 480.00, 50.00, 78000.00, "Daun atas kualitas ekspor & pabrik premium", 1),
                ("TBK-002", "Tembakau Rajangan Madura Grade B [SIMULASI]", "tembakau", "kg", 620.00, 50.00, 56000.00, "Daun tengah aroma sedang", 1),
                ("TBK-003", "Tembakau Rajangan Madura Grade C [SIMULASI]", "tembakau", "kg", 310.00, 50.00, 38000.00, "Daun bawah kualitas standar", 1),
            ]
            cur.executemany(
                """
                INSERT INTO barang (kode_barang, nama_barang, kategori, satuan, stok, stok_minimum, harga_satuan, keterangan, is_simulasi)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                barang_data,
            )
            cur.execute("SELECT id, kode_barang FROM barang")
            barang_map = {r["kode_barang"]: r["id"] for r in cur.fetchall()}

            # 5. Seed Lahan (SIMULASI)
            lahan_data = [
                ("LHN-001", petani_map["PTN-001"], "Blok Sawah Timur Samatan [SIMULASI]", "Samatan", "Proppo", 1.80, "Mediteran Coklat", "sedang_tanam", 1),
                ("LHN-002", petani_map["PTN-002"], "Blok Tegal Pademawu [SIMULASI]", "Pademawu Timur", "Pademawu", 1.25, "Litosol Kapur", "panen", 1),
                ("LHN-003", petani_map["PTN-003"], "Blok Ladang Larangan [SIMULASI]", "Larangan Luar", "Larangan", 2.10, "Mediteran Merah", "sedang_tanam", 1),
                ("LHN-004", petani_map["PTN-004"], "Blok Bukit Kadur [SIMULASI]", "Kertagena Tengah", "Kadur", 1.50, "Grumosol", "panen", 1),
                ("LHN-005", petani_map["PTN-005"], "Blok Lembah Pegantenan [SIMULASI]", "Pegantenan", "Pegantenan", 0.95, "Alluvial", "siap_tanam", 1),
            ]
            cur.executemany(
                """
                INSERT INTO lahan (kode_lahan, petani_id, nama_lahan, lokasi_desa, kecamatan, luas_ha, jenis_tanah, status_lahan, is_simulasi)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                lahan_data,
            )
            cur.execute("SELECT id, kode_lahan FROM lahan")
            lahan_map = {r["kode_lahan"]: r["id"] for r in cur.fetchall()}

            today = date.today()
            d_peng1 = today - timedelta(days=45)
            d_peng2 = today - timedelta(days=30)

            # 6. Seed Pengadaan + Detail + Persediaan + Keuangan (SIMULASI)
            cur.execute(
                """
                INSERT INTO pengadaan (kode_pengadaan, pemasok_id, user_id, tanggal_pengadaan, status, total_biaya, catatan, diterima_pada, is_simulasi)
                VALUES (%s, %s, %s, %s, 'diterima', %s, %s, NOW(), 1)
                """,
                ("PGD-2026-001", pemasok_map["PMS-002"], admin_id, d_peng1, 7000000.00, "Pengadaan awal bibit Prancak 95 [SIMULASI]"),
            )
            pgd1_id = cur.lastrowid
            cur.execute(
                """
                INSERT INTO detail_pengadaan (pengadaan_id, barang_id, jumlah, harga_satuan, subtotal)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (pgd1_id, barang_map["BRG-001"], 40, 175000, 7000000),
            )
            cur.execute(
                """
                INSERT INTO persediaan (kode_mutasi, barang_id, jenis_mutasi, sumber_modul, referensi_kode, jumlah, stok_sebelum, stok_sesudah, keterangan, user_id, is_simulasi)
                VALUES (%s, %s, 'masuk', 'pengadaan', 'PGD-2026-001', 40, 0, 40, 'Penerimaan pengadaan bibit [SIMULASI]', %s, 1)
                """,
                ("MTS-SIM-001", barang_map["BRG-001"], admin_id),
            )
            cur.execute(
                """
                INSERT INTO keuangan (kode_transaksi, tanggal, jenis, kategori, jumlah, referensi_modul, referensi_kode, keterangan, user_id, is_simulasi)
                VALUES (%s, %s, 'pengeluaran', 'pengadaan_barang', 7000000, 'pengadaan', 'PGD-2026-001', 'Pembayaran pengadaan bibit Prancak 95 [SIMULASI]', %s, 1)
                """,
                ("KEU-SIM-001", d_peng1, admin_id),
            )

            cur.execute(
                """
                INSERT INTO pengadaan (kode_pengadaan, pemasok_id, user_id, tanggal_pengadaan, status, total_biaya, catatan, diterima_pada, is_simulasi)
                VALUES (%s, %s, %s, %s, 'diterima', %s, %s, NOW(), 1)
                """,
                ("PGD-2026-002", pemasok_map["PMS-001"], admin_id, d_peng2, 13015000.00, "Pengadaan pupuk NPK Phonska & ZA [SIMULASI]"),
            )
            pgd2_id = cur.lastrowid
            cur.executemany(
                """
                INSERT INTO detail_pengadaan (pengadaan_id, barang_id, jumlah, harga_satuan, subtotal)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (pgd2_id, barang_map["BRG-002"], 55, 145000, 7975000),
                    (pgd2_id, barang_map["BRG-003"], 42, 120000, 5040000),
                ],
            )
            cur.executemany(
                """
                INSERT INTO persediaan (kode_mutasi, barang_id, jenis_mutasi, sumber_modul, referensi_kode, jumlah, stok_sebelum, stok_sesudah, keterangan, user_id, is_simulasi)
                VALUES (%s, %s, 'masuk', 'pengadaan', 'PGD-2026-002', %s, 0, %s, 'Penerimaan pengadaan pupuk [SIMULASI]', %s, 1)
                """,
                [
                    ("MTS-SIM-002", barang_map["BRG-002"], 55, 55, admin_id),
                    ("MTS-SIM-003", barang_map["BRG-003"], 42, 42, admin_id),
                ],
            )
            cur.execute(
                """
                INSERT INTO keuangan (kode_transaksi, tanggal, jenis, kategori, jumlah, referensi_modul, referensi_kode, keterangan, user_id, is_simulasi)
                VALUES (%s, %s, 'pengeluaran', 'pengadaan_barang', 13015000, 'pengadaan', 'PGD-2026-002', 'Pembayaran pengadaan pupuk NPK & ZA [SIMULASI]', %s, 1)
                """,
                ("KEU-SIM-002", d_peng2, admin_id),
            )

            # 7. Seed Budidaya (SIMULASI)
            budidaya_data = [
                ("BDY-2026-001", lahan_map["LHN-001"], petani_map["PTN-001"], "Prancak 95", today - timedelta(days=40), "pemupukan", today - timedelta(days=20), barang_map["BRG-002"], 6.00, 450000.00, "Pemupukan tahap 1 dengan NPK Phonska [SIMULASI]", admin_id, 1),
                ("BDY-2026-002", lahan_map["LHN-002"], petani_map["PTN-002"], "Prancak N1", today - timedelta(days=65), "siap_panen", today - timedelta(days=10), barang_map["BRG-003"], 4.00, 350000.00, "Pemupukan susulan ZA menjelang panen [SIMULASI]", admin_id, 1),
                ("BDY-2026-003", lahan_map["LHN-003"], petani_map["PTN-003"], "Prancak 95", today - timedelta(days=35), "perawatan", today - timedelta(days=12), barang_map["BRG-004"], 3.00, 300000.00, "Penyemprotan hama ulat daun [SIMULASI]", admin_id, 1),
                ("BDY-2026-004", lahan_map["LHN-004"], petani_map["PTN-004"], "Cangkring", today - timedelta(days=70), "selesai", today - timedelta(days=5), barang_map["BRG-002"], 5.00, 400000.00, "Selesai masa tanam siap catat panen [SIMULASI]", admin_id, 1),
            ]
            cur.executemany(
                """
                INSERT INTO budidaya (kode_budidaya, lahan_id, petani_id, varietas, tanggal_tanam, fase, tanggal_aktivitas, barang_id, jumlah_barang, biaya_operasional, catatan_perawatan, user_id, is_simulasi)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                budidaya_data,
            )
            cur.execute("SELECT id, kode_budidaya FROM budidaya")
            budidaya_map = {r["kode_budidaya"]: r["id"] for r in cur.fetchall()}

            cur.execute(
                """
                INSERT INTO keuangan (kode_transaksi, tanggal, jenis, kategori, jumlah, referensi_modul, referensi_kode, keterangan, user_id, is_simulasi)
                VALUES
                ('KEU-SIM-003', %s, 'pengeluaran', 'biaya_operasional', 450000, 'budidaya', 'BDY-2026-001', 'Biaya tenaga pemupukan Blok Samatan [SIMULASI]', %s, 1),
                ('KEU-SIM-004', %s, 'pengeluaran', 'biaya_operasional', 350000, 'budidaya', 'BDY-2026-002', 'Biaya perawatan Blok Pademawu [SIMULASI]', %s, 1)
                """,
                (today - timedelta(days=20), admin_id, today - timedelta(days=10), admin_id),
            )

            # 8. Seed Produksi (SIMULASI)
            produksi_data = [
                ("PRD-2026-001", budidaya_map["BDY-2026-002"], lahan_map["LHN-002"], petani_map["PTN-002"], barang_map["TBK-001"], today - timedelta(days=7), 480.00, "Grade A - Daun Atas", 13.50, "Pademawu Timur, Pademawu", "Panen daun atas kualitas prima [SIMULASI]", admin_id, 1),
                ("PRD-2026-002", budidaya_map["BDY-2026-004"], lahan_map["LHN-004"], petani_map["PTN-004"], barang_map["TBK-002"], today - timedelta(days=5), 620.00, "Grade B - Daun Tengah", 14.20, "Kertagena Tengah, Kadur", "Panen daun tengah merata [SIMULASI]", admin_id, 1),
                ("PRD-2026-003", budidaya_map["BDY-2026-004"], lahan_map["LHN-004"], petani_map["PTN-004"], barang_map["TBK-003"], today - timedelta(days=4), 310.00, "Grade C - Daun Bawah", 15.00, "Kertagena Tengah, Kadur", "Panen daun bawah [SIMULASI]", admin_id, 1),
            ]
            cur.executemany(
                """
                INSERT INTO produksi (kode_produksi, budidaya_id, lahan_id, petani_id, barang_tembakau_id, tanggal_panen, jumlah_kg, kualitas, kadar_air_persen, lokasi_lahan, catatan, user_id, is_simulasi)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                produksi_data,
            )

            # 9. Seed Pelanggan & Penjualan (SIMULASI)
            pelanggan_data = [
                ("PLG-001", "Gudang Pembelian PT Gudang Garam Pamekasan [SIMULASI]", "pabrik_rokok", "Bpk. Sutrisno", "081231110001", "Jl. Raya Nyalaran KM 2", "Pamekasan", 1),
                ("PLG-002", "Gudang Pembelian PT Djarum Madura [SIMULASI]", "pabrik_rokok", "Bpk. Wibowo", "081231110002", "Jl. Raya Camplong", "Sampang", 1),
                ("PLG-003", "CV Tembakau Madura Jaya [SIMULASI]", "pedagang_besar", "H. Fathorrahman", "081231110003", "Jl. Kab. Pamekasan No. 12", "Pamekasan", 1),
            ]
            cur.executemany(
                """
                INSERT INTO pelanggan (kode_pelanggan, nama_pelanggan, jenis, kontak_person, no_hp, alamat, kota, is_simulasi)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                pelanggan_data,
            )
            cur.execute("SELECT id, kode_pelanggan FROM pelanggan")
            pelanggan_map = {r["kode_pelanggan"]: r["id"] for r in cur.fetchall()}

            d_jual1 = today - timedelta(days=2)
            cur.execute(
                """
                INSERT INTO penjualan (kode_penjualan, pelanggan_id, user_id, tanggal_penjualan, total_jumlah_kg, total_harga, metode_pembayaran, status_pembayaran, status_transaksi, catatan, is_simulasi)
                VALUES ('PJL-2026-001', %s, %s, %s, 300.00, 23400000.00, 'transfer', 'lunas', 'selesai', 'Penjualan perdana Grade A [SIMULASI]', 1)
                """,
                (pelanggan_map["PLG-001"], admin_id, d_jual1),
            )
            pjl1_id = cur.lastrowid
            cur.execute(
                """
                INSERT INTO detail_penjualan (penjualan_id, barang_id, jumlah_kg, harga_per_kg, subtotal)
                VALUES (%s, %s, 300.00, 78000.00, 23400000.00)
                """,
                (pjl1_id, barang_map["TBK-001"]),
            )
            cur.execute(
                """
                INSERT INTO keuangan (kode_transaksi, tanggal, jenis, kategori, jumlah, referensi_modul, referensi_kode, keterangan, user_id, is_simulasi)
                VALUES ('KEU-SIM-005', %s, 'pemasukan', 'penjualan_tembakau', 23400000.00, 'penjualan', 'PJL-2026-001', 'Penerimaan penjualan tembakau Grade A ke PT Gudang Garam [SIMULASI]', %s, 1)
                """,
                (d_jual1, admin_id),
            )

            # Audit log awal
            cur.execute(
                """
                INSERT INTO audit_log (user_id, username, role, aksi, modul, referensi_kode, detail, ip_address)
                VALUES (%s, 'admin', 'admin', 'SEED_DATA', 'sistem', 'MATERP-INIT', 'Inisialisasi data simulasi MATERP Pamekasan', '127.0.0.1')
                """,
                (admin_id,),
            )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    init_schema_and_seed(reset=True)
    print("Database materp_db berhasil dibuat dan diisi data simulasi!")
