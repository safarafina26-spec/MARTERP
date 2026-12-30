import json
import os
from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from ..config import BACKUP_DIR
from ..db import get_db_read, get_db_tx
from ..security import catat_audit, get_current_user, require_roles

router = APIRouter(prefix="/api", tags=["Dashboard, Laporan & Keamanan"])


@router.get("/dashboard")
def get_dashboard(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        cur.execute("SELECT COUNT(*) AS total FROM petani WHERE status='aktif'")
        total_petani = cur.fetchone()["total"]

        cur.execute("SELECT COUNT(*) AS total FROM pemasok WHERE status='aktif'")
        total_pemasok = cur.fetchone()["total"]

        cur.execute("SELECT COALESCE(SUM(stok), 0) AS total_kg FROM barang WHERE kategori='tembakau'")
        stok_tembakau_kg = float(cur.fetchone()["total_kg"])

        cur.execute("SELECT COALESCE(SUM(jumlah_kg), 0) AS total_kg FROM produksi")
        total_produksi_kg = float(cur.fetchone()["total_kg"])

        cur.execute("SELECT COUNT(*) AS cnt, COALESCE(SUM(total_biaya), 0) AS nilai FROM pengadaan WHERE status='diterima'")
        pengadaan_row = cur.fetchone()

        cur.execute("SELECT COUNT(*) AS cnt, COALESCE(SUM(total_harga), 0) AS nilai, COALESCE(SUM(total_jumlah_kg), 0) AS kg FROM penjualan WHERE status_transaksi='selesai'")
        penjualan_row = cur.fetchone()

        cur.execute(
            """
            SELECT
              COALESCE(SUM(CASE WHEN jenis='pemasukan' THEN jumlah ELSE 0 END), 0) AS pemasukan,
              COALESCE(SUM(CASE WHEN jenis='pengeluaran' THEN jumlah ELSE 0 END), 0) AS pengeluaran
            FROM keuangan
            """
        )
        keu_row = cur.fetchone()

        cur.execute("SELECT kode_barang, nama_barang, kategori, stok, stok_minimum, satuan FROM barang ORDER BY kategori, nama_barang")
        stok_list = cur.fetchall()

        cur.execute(
            """
            SELECT DATE_FORMAT(tanggal, '%Y-%m') AS bulan,
                   SUM(CASE WHEN jenis='pemasukan' THEN jumlah ELSE 0 END) AS pemasukan,
                   SUM(CASE WHEN jenis='pengeluaran' THEN jumlah ELSE 0 END) AS pengeluaran
            FROM keuangan
            GROUP BY DATE_FORMAT(tanggal, '%Y-%m')
            ORDER BY bulan ASC
            """
        )
        grafik_keuangan = cur.fetchall()

        cur.execute(
            """
            SELECT kualitas, COALESCE(SUM(jumlah_kg), 0) AS total_kg
            FROM produksi
            GROUP BY kualitas
            """
        )
        grafik_produksi = cur.fetchall()

        return {
            "ringkasan": {
                "total_petani": total_petani,
                "total_pemasok": total_pemasok,
                "stok_tembakau_kg": stok_tembakau_kg,
                "total_produksi_kg": total_produksi_kg,
                "jumlah_pengadaan": pengadaan_row["cnt"],
                "nilai_pengadaan": float(pengadaan_row["nilai"]),
                "jumlah_penjualan": penjualan_row["cnt"],
                "nilai_penjualan": float(penjualan_row["nilai"]),
                "total_pemasukan": float(keu_row["pemasukan"]),
                "total_pengeluaran": float(keu_row["pengeluaran"]),
                "saldo_kas": float(keu_row["pemasukan"]) - float(keu_row["pengeluaran"]),
            },
            "stok_barang": stok_list,
            "grafik_keuangan": grafik_keuangan,
            "grafik_produksi": grafik_produksi,
        }


@router.get("/laporan/{jenis}")
def get_laporan(jenis: str, user: dict = Depends(require_roles("admin", "ketua"))):
    with get_db_read() as (_, cur):
        if jenis == "pengadaan":
            cur.execute(
                """
                SELECT p.kode_pengadaan, p.tanggal_pengadaan, pm.nama_pemasok, p.status, p.total_biaya, p.catatan
                FROM pengadaan p JOIN pemasok pm ON pm.id = p.pemasok_id
                ORDER BY p.tanggal_pengadaan DESC
                """
            )
            return {"judul": "Laporan Pengadaan Sarana Pertanian", "rows": cur.fetchall()}

        if jenis == "persediaan":
            cur.execute(
                """
                SELECT kode_barang, nama_barang, kategori, satuan, stok, stok_minimum, harga_satuan,
                       (stok * harga_satuan) AS nilai_aset
                FROM barang ORDER BY kategori, nama_barang
                """
            )
            return {"judul": "Laporan Persediaan Barang & Tembakau", "rows": cur.fetchall()}

        if jenis == "budidaya":
            cur.execute(
                """
                SELECT bd.kode_budidaya, p.nama AS nama_petani, l.nama_lahan, l.kecamatan,
                       bd.varietas, bd.tanggal_tanam, bd.fase, bd.biaya_operasional
                FROM budidaya bd
                JOIN petani p ON p.id = bd.petani_id
                JOIN lahan l ON l.id = bd.lahan_id
                ORDER BY bd.tanggal_aktivitas DESC
                """
            )
            return {"judul": "Laporan Aktivitas Budidaya Tembakau", "rows": cur.fetchall()}

        if jenis == "produksi":
            cur.execute(
                """
                SELECT pr.kode_produksi, pr.tanggal_panen, p.nama AS nama_petani, pr.lokasi_lahan,
                       pr.kualitas, pr.jumlah_kg, pr.kadar_air_persen
                FROM produksi pr
                JOIN petani p ON p.id = pr.petani_id
                ORDER BY pr.tanggal_panen DESC
                """
            )
            return {"judul": "Laporan Produksi & Panen Tembakau", "rows": cur.fetchall()}

        if jenis == "penjualan":
            cur.execute(
                """
                SELECT pj.kode_penjualan, pj.tanggal_penjualan, pl.nama_pelanggan,
                       pj.total_jumlah_kg, pj.total_harga, pj.metode_pembayaran, pj.status_pembayaran
                FROM penjualan pj
                JOIN pelanggan pl ON pl.id = pj.pelanggan_id
                ORDER BY pj.tanggal_penjualan DESC
                """
            )
            return {"judul": "Laporan Penjualan Tembakau", "rows": cur.fetchall()}

        if jenis == "keuangan":
            cur.execute(
                """
                SELECT kode_transaksi, tanggal, jenis, kategori, jumlah, referensi_kode, keterangan
                FROM keuangan ORDER BY tanggal DESC, id DESC
                """
            )
            return {"judul": "Laporan Arus Kas & Keuangan Poktan", "rows": cur.fetchall()}

        return {"judul": "Laporan Tidak Dikenal", "rows": []}


@router.get("/audit-log")
def get_audit_log(user: dict = Depends(require_roles("admin", "ketua"))):
    with get_db_read() as (_, cur):
        cur.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 150")
        return {"items": cur.fetchall()}


@router.post("/backup")
def create_backup(request: Request, user: dict = Depends(require_roles("admin"))):
    """Membuat backup JSON & SQL seluruh tabel materp_db."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"materp_backup_{ts}.json"
    filepath = os.path.join(BACKUP_DIR, filename)

    tables = [
        "petani", "pemasok", "barang", "pengadaan", "detail_pengadaan",
        "lahan", "budidaya", "produksi", "persediaan", "pelanggan",
        "penjualan", "detail_penjualan", "keuangan", "audit_log"
    ]
    dump = {"database": "materp_db", "timestamp": ts, "tables": {}}
    with get_db_read() as (_, cur):
        for tbl in tables:
            cur.execute(f"SELECT * FROM {tbl}")
            dump["tables"][tbl] = cur.fetchall()

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(dump, f, ensure_ascii=False, indent=2, default=str)

    with get_db_tx() as (_, cur):
        catat_audit(cur, user, "BACKUP_DB", "sistem", filename, "Backup database berhasil dibuat", request)

    return {"filename": filename, "message": f"Backup database berhasil disimpan: {filename}"}


@router.get("/backup/list")
def list_backups(user: dict = Depends(require_roles("admin"))):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    files = sorted(
        [f for f in os.listdir(BACKUP_DIR) if f.endswith(".json")],
        reverse=True,
    )
    return {"files": files}


@router.get("/backup/download/{filename}")
def download_backup(filename: str, user: dict = Depends(require_roles("admin"))):
    safe_name = os.path.basename(filename)
    filepath = os.path.join(BACKUP_DIR, safe_name)
    if not os.path.exists(filepath):
        return {"error": "File backup tidak ditemukan."}
    return FileResponse(filepath, media_type="application/json", filename=safe_name)
