from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from ..db import get_db_read, get_db_tx
from ..security import catat_audit, get_current_user, require_roles
from ..stock_service import adjust_stock_tx, generate_kode, record_keuangan_tx

router = APIRouter(prefix="/api", tags=["Transaksi Terintegrasi"])


# ==================== SCHEMAS ====================
class PengadaanItemIn(BaseModel):
    barang_id: int
    jumlah: float = Field(..., gt=0)
    harga_satuan: float = Field(..., ge=0)


class PengadaanCreate(BaseModel):
    pemasok_id: int
    tanggal_pengadaan: date
    status: str = Field(default="dipesan", pattern="^(draft|dipesan|diterima)$")
    catatan: Optional[str] = None
    items: List[PengadaanItemIn] = Field(..., min_length=1)


class PersediaanManualIn(BaseModel):
    barang_id: int
    jenis_mutasi: str = Field(..., pattern="^(masuk|keluar)$")
    jumlah: float = Field(..., gt=0)
    keterangan: str = Field(..., min_length=3)


class BudidayaCreate(BaseModel):
    lahan_id: int
    petani_id: int
    varietas: str = Field(..., min_length=2, max_length=100)
    tanggal_tanam: date
    fase: str = Field(default="penanaman", pattern="^(penanaman|pemupukan|perawatan|siap_panen|selesai)$")
    tanggal_aktivitas: date
    barang_id: Optional[int] = None
    jumlah_barang: float = Field(default=0.0, ge=0.0)
    biaya_operasional: float = Field(default=0.0, ge=0.0)
    catatan_perawatan: Optional[str] = None


class ProduksiCreate(BaseModel):
    budidaya_id: int
    barang_tembakau_id: int
    tanggal_panen: date
    jumlah_kg: float = Field(..., gt=0)
    kualitas: str = Field(
        ...,
        pattern="^(Grade A - Daun Atas|Grade B - Daun Tengah|Grade C - Daun Bawah)$",
    )
    kadar_air_persen: float = Field(default=14.0, ge=5.0, le=40.0)
    catatan: Optional[str] = None


class PenjualanItemIn(BaseModel):
    barang_id: int
    jumlah_kg: float = Field(..., gt=0)
    harga_per_kg: float = Field(..., gt=0)


class PenjualanCreate(BaseModel):
    pelanggan_id: int
    tanggal_penjualan: date
    metode_pembayaran: str = Field(default="transfer", pattern="^(tunai|transfer|tempo)$")
    status_pembayaran: str = Field(default="lunas", pattern="^(belum_lunas|lunas)$")
    status_transaksi: str = Field(default="selesai", pattern="^(draft|selesai)$")
    catatan: Optional[str] = None
    items: List[PenjualanItemIn] = Field(..., min_length=1)


class KeuanganCreate(BaseModel):
    tanggal: date
    jenis: str = Field(..., pattern="^(pemasukan|pengeluaran)$")
    kategori: str = Field(
        ...,
        pattern="^(penjualan_tembakau|pengadaan_barang|biaya_operasional|iuran_anggota|lainnya)$",
    )
    jumlah: float = Field(..., gt=0)
    keterangan: str = Field(..., min_length=3)


# ==================== 1. PENGADAAN ====================
@router.get("/pengadaan")
def list_pengadaan(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        cur.execute(
            """
            SELECT p.*, pm.nama_pemasok, u.nama_lengkap AS nama_petugas
            FROM pengadaan p
            JOIN pemasok pm ON pm.id = p.pemasok_id
            JOIN users u ON u.id = p.user_id
            ORDER BY p.id DESC
            """
        )
        headers = cur.fetchall()
        for h in headers:
            cur.execute(
                """
                SELECT dp.*, b.kode_barang, b.nama_barang, b.satuan
                FROM detail_pengadaan dp
                JOIN barang b ON b.id = dp.barang_id
                WHERE dp.pengadaan_id = %s
                """,
                (h["id"],),
            )
            h["items"] = cur.fetchall()
        return {"items": headers}


@router.post("/pengadaan", status_code=status.HTTP_201_CREATED)
def create_pengadaan(
    body: PengadaanCreate,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id, nama_pemasok FROM pemasok WHERE id = %s", (body.pemasok_id,))
        pemasok = cur.fetchone()
        if not pemasok:
            raise HTTPException(status_code=404, detail="Pemasok tidak ditemukan.")

        kode_pgd = generate_kode("PGD")
        total_biaya = sum(item.jumlah * item.harga_satuan for item in body.items)
        diterima_pada = "NOW()" if body.status == "diterima" else "NULL"

        cur.execute(
            f"""
            INSERT INTO pengadaan (kode_pengadaan, pemasok_id, user_id, tanggal_pengadaan, status, total_biaya, catatan, diterima_pada)
            VALUES (%s, %s, %s, %s, %s, %s, %s, {diterima_pada})
            """,
            (kode_pgd, body.pemasok_id, user["id"], body.tanggal_pengadaan, body.status, total_biaya, body.catatan),
        )
        pgd_id = cur.lastrowid

        for item in body.items:
            subtotal = item.jumlah * item.harga_satuan
            cur.execute(
                """
                INSERT INTO detail_pengadaan (pengadaan_id, barang_id, jumlah, harga_satuan, subtotal)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (pgd_id, item.barang_id, item.jumlah, item.harga_satuan, subtotal),
            )
            if body.status == "diterima":
                adjust_stock_tx(
                    cur,
                    item.barang_id,
                    item.jumlah,
                    "pengadaan",
                    kode_pgd,
                    f"Penerimaan pengadaan dari {pemasok['nama_pemasok']}",
                    user["id"],
                )

        if body.status == "diterima":
            record_keuangan_tx(
                cur,
                body.tanggal_pengadaan,
                "pengeluaran",
                "pengadaan_barang",
                total_biaya,
                "pengadaan",
                kode_pgd,
                f"Pembayaran pengadaan {kode_pgd} ({pemasok['nama_pemasok']})",
                user["id"],
            )

        catat_audit(cur, user, "CREATE", "pengadaan", kode_pgd, f"Status: {body.status}, Total: {total_biaya}", request)
        return {"id": pgd_id, "kode_pengadaan": kode_pgd, "message": "Transaksi pengadaan berhasil disimpan."}


@router.post("/pengadaan/{pengadaan_id}/terima")
def terima_pengadaan(
    pengadaan_id: int,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    """Mengubah status pengadaan menjadi diterima, menambah stok barang, dan mencatat keuangan."""
    with get_db_tx() as (_, cur):
        cur.execute(
            """
            SELECT p.*, pm.nama_pemasok
            FROM pengadaan p
            JOIN pemasok pm ON pm.id = p.pemasok_id
            WHERE p.id = %s FOR UPDATE
            """,
            (pengadaan_id,),
        )
        pgd = cur.fetchone()
        if not pgd:
            raise HTTPException(status_code=404, detail="Transaksi pengadaan tidak ditemukan.")
        if pgd["status"] == "diterima":
            raise HTTPException(status_code=400, detail="Pengadaan ini sudah berstatus diterima.")
        if pgd["status"] == "batal":
            raise HTTPException(status_code=400, detail="Pengadaan yang dibatalkan tidak dapat diterima.")

        cur.execute("SELECT * FROM detail_pengadaan WHERE pengadaan_id = %s", (pengadaan_id,))
        details = cur.fetchall()
        for d in details:
            adjust_stock_tx(
                cur,
                d["barang_id"],
                float(d["jumlah"]),
                "pengadaan",
                pgd["kode_pengadaan"],
                f"Penerimaan barang pengadaan {pgd['kode_pengadaan']}",
                user["id"],
            )

        cur.execute(
            "UPDATE pengadaan SET status = 'diterima', diterima_pada = NOW() WHERE id = %s",
            (pengadaan_id,),
        )
        record_keuangan_tx(
            cur,
            pgd["tanggal_pengadaan"],
            "pengeluaran",
            "pengadaan_barang",
            float(pgd["total_biaya"]),
            "pengadaan",
            pgd["kode_pengadaan"],
            f"Pembayaran pengadaan {pgd['kode_pengadaan']} ({pgd['nama_pemasok']})",
            user["id"],
        )
        catat_audit(cur, user, "TERIMA_PENGADAAN", "pengadaan", pgd["kode_pengadaan"], "Stok & keuangan diperbarui", request)
        return {"message": "Pengadaan diterima. Stok barang dan catatan keuangan otomatis diperbarui."}


# ==================== 2. PERSEDIAAN ====================
@router.get("/persediaan")
def list_persediaan(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        cur.execute(
            """
            SELECT ps.*, b.kode_barang, b.nama_barang, b.kategori, b.satuan, u.nama_lengkap AS nama_petugas
            FROM persediaan ps
            JOIN barang b ON b.id = ps.barang_id
            JOIN users u ON u.id = ps.user_id
            ORDER BY ps.id DESC
            LIMIT 200
            """
        )
        mutasi = cur.fetchall()
        cur.execute("SELECT * FROM barang ORDER BY kategori, nama_barang")
        stok_barang = cur.fetchall()
        return {"mutasi": mutasi, "stok_barang": stok_barang}


@router.post("/persediaan/penyesuaian", status_code=status.HTTP_201_CREATED)
def penyesuaian_stok(
    body: PersediaanManualIn,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    delta = body.jumlah if body.jenis_mutasi == "masuk" else -body.jumlah
    with get_db_tx() as (_, cur):
        res = adjust_stock_tx(
            cur,
            body.barang_id,
            delta,
            "penyesuaian",
            generate_kode("ADJ"),
            body.keterangan.strip(),
            user["id"],
        )
        catat_audit(cur, user, "ADJUST_STOCK", "persediaan", res["kode_mutasi"], f"{res['nama_barang']} delta {delta}", request)
        return {"message": "Mutasi persediaan berhasil dicatat.", "detail": res}


# ==================== 3. BUDIDAYA ====================
@router.get("/budidaya")
def list_budidaya(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        sql = """
            SELECT bd.*, l.kode_lahan, l.nama_lahan, l.lokasi_desa, l.kecamatan,
                   p.nama AS nama_petani, b.nama_barang, b.satuan
            FROM budidaya bd
            JOIN lahan l ON l.id = bd.lahan_id
            JOIN petani p ON p.id = bd.petani_id
            LEFT JOIN barang b ON b.id = bd.barang_id
            WHERE 1=1
        """
        params = []
        if user["role"] == "petani" and user.get("petani_id"):
            sql += " AND bd.petani_id = %s"
            params.append(user["petani_id"])
        sql += " ORDER BY bd.id DESC"
        cur.execute(sql, params)
        return {"items": cur.fetchall()}


@router.post("/budidaya", status_code=status.HTTP_201_CREATED)
def create_budidaya(
    body: BudidayaCreate,
    request: Request,
    user: dict = Depends(require_roles("admin", "petani")),
):
    if user["role"] == "petani" and user.get("petani_id") != body.petani_id:
        raise HTTPException(status_code=403, detail="Petani hanya dapat mencatat budidaya milik sendiri.")

    with get_db_tx() as (_, cur):
        cur.execute("SELECT id, petani_id, nama_lahan FROM lahan WHERE id = %s", (body.lahan_id,))
        lahan = cur.fetchone()
        if not lahan:
            raise HTTPException(status_code=404, detail="Data lahan tidak ditemukan.")
        if lahan["petani_id"] != body.petani_id:
            raise HTTPException(status_code=400, detail="Lahan yang dipilih bukan milik petani tersebut.")

        kode_bdy = generate_kode("BDY")
        if body.barang_id and body.jumlah_barang > 0:
            adjust_stock_tx(
                cur,
                body.barang_id,
                -body.jumlah_barang,
                "budidaya",
                kode_bdy,
                f"Pemakaian sarana budidaya pada {lahan['nama_lahan']} ({body.fase})",
                user["id"],
            )

        cur.execute(
            """
            INSERT INTO budidaya (
                kode_budidaya, lahan_id, petani_id, varietas, tanggal_tanam,
                fase, tanggal_aktivitas, barang_id, jumlah_barang, biaya_operasional,
                catatan_perawatan, user_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                kode_bdy,
                body.lahan_id,
                body.petani_id,
                body.varietas.strip(),
                body.tanggal_tanam,
                body.fase,
                body.tanggal_aktivitas,
                body.barang_id,
                body.jumlah_barang,
                body.biaya_operasional,
                body.catatan_perawatan,
                user["id"],
            ),
        )
        new_id = cur.lastrowid

        status_lahan_baru = "sedang_tanam"
        if body.fase in ("siap_panen", "selesai"):
            status_lahan_baru = "panen"
        cur.execute("UPDATE lahan SET status_lahan = %s WHERE id = %s", (status_lahan_baru, body.lahan_id))

        if body.biaya_operasional > 0:
            record_keuangan_tx(
                cur,
                body.tanggal_aktivitas,
                "pengeluaran",
                "biaya_operasional",
                body.biaya_operasional,
                "budidaya",
                kode_bdy,
                f"Biaya operasional budidaya {kode_bdy} ({lahan['nama_lahan']})",
                user["id"],
            )

        catat_audit(cur, user, "CREATE", "budidaya", kode_bdy, f"Fase: {body.fase}, Lahan: {lahan['nama_lahan']}", request)
        return {"id": new_id, "kode_budidaya": kode_bdy, "message": "Aktivitas budidaya berhasil dicatat."}


# ==================== 4. PRODUKSI ====================
@router.get("/produksi")
def list_produksi(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        sql = """
            SELECT pr.*, p.nama AS nama_petani, l.nama_lahan, b.nama_barang AS nama_tembakau,
                   bd.varietas, bd.kode_budidaya
            FROM produksi pr
            JOIN petani p ON p.id = pr.petani_id
            JOIN lahan l ON l.id = pr.lahan_id
            JOIN barang b ON b.id = pr.barang_tembakau_id
            JOIN budidaya bd ON bd.id = pr.budidaya_id
            WHERE 1=1
        """
        params = []
        if user["role"] == "petani" and user.get("petani_id"):
            sql += " AND pr.petani_id = %s"
            params.append(user["petani_id"])
        sql += " ORDER BY pr.id DESC"
        cur.execute(sql, params)
        return {"items": cur.fetchall()}


@router.post("/produksi", status_code=status.HTTP_201_CREATED)
def create_produksi(
    body: ProduksiCreate,
    request: Request,
    user: dict = Depends(require_roles("admin", "petani")),
):
    with get_db_tx() as (_, cur):
        cur.execute(
            """
            SELECT bd.id, bd.lahan_id, bd.petani_id, l.nama_lahan, l.lokasi_desa, l.kecamatan
            FROM budidaya bd
            JOIN lahan l ON l.id = bd.lahan_id
            WHERE bd.id = %s
            """,
            (body.budidaya_id,),
        )
        bdy = cur.fetchone()
        if not bdy:
            raise HTTPException(status_code=404, detail="Data budidaya tidak ditemukan.")
        if user["role"] == "petani" and user.get("petani_id") != bdy["petani_id"]:
            raise HTTPException(status_code=403, detail="Anda hanya dapat mencatat produksi dari lahan milik sendiri.")

        cur.execute("SELECT id, kategori FROM barang WHERE id = %s", (body.barang_tembakau_id,))
        brg = cur.fetchone()
        if not brg or brg["kategori"] != "tembakau":
            raise HTTPException(status_code=400, detail="Barang hasil panen harus berkategori 'tembakau'.")

        kode_prd = generate_kode("PRD")
        lokasi_lahan = f"{bdy['nama_lahan']} ({bdy['lokasi_desa']}, Kec. {bdy['kecamatan']})"
        cur.execute(
            """
            INSERT INTO produksi (
                kode_produksi, budidaya_id, lahan_id, petani_id, barang_tembakau_id,
                tanggal_panen, jumlah_kg, kualitas, kadar_air_persen, lokasi_lahan, catatan, user_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                kode_prd,
                body.budidaya_id,
                bdy["lahan_id"],
                bdy["petani_id"],
                body.barang_tembakau_id,
                body.tanggal_panen,
                body.jumlah_kg,
                body.kualitas,
                body.kadar_air_persen,
                lokasi_lahan,
                body.catatan,
                user["id"],
            ),
        )
        new_id = cur.lastrowid

        # Integrasi: hasil panen menambah stok tembakau di persediaan
        adjust_stock_tx(
            cur,
            body.barang_tembakau_id,
            body.jumlah_kg,
            "produksi",
            kode_prd,
            f"Hasil panen {body.kualitas} dari {bdy['nama_lahan']}",
            user["id"],
        )
        cur.execute("UPDATE budidaya SET fase = 'selesai' WHERE id = %s", (body.budidaya_id,))
        cur.execute("UPDATE lahan SET status_lahan = 'panen' WHERE id = %s", (bdy["lahan_id"],))

        catat_audit(cur, user, "CREATE", "produksi", kode_prd, f"Panen {body.jumlah_kg} kg ({body.kualitas})", request)
        return {"id": new_id, "kode_produksi": kode_prd, "message": "Hasil produksi dicatat dan stok tembakau bertambah."}


# ==================== 5. PENJUALAN ====================
@router.get("/penjualan")
def list_penjualan(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        cur.execute(
            """
            SELECT pj.*, pl.nama_pelanggan, pl.jenis AS jenis_pelanggan, u.nama_lengkap AS nama_petugas
            FROM penjualan pj
            JOIN pelanggan pl ON pl.id = pj.pelanggan_id
            JOIN users u ON u.id = pj.user_id
            ORDER BY pj.id DESC
            """
        )
        headers = cur.fetchall()
        for h in headers:
            cur.execute(
                """
                SELECT dp.*, b.kode_barang, b.nama_barang
                FROM detail_penjualan dp
                JOIN barang b ON b.id = dp.barang_id
                WHERE dp.penjualan_id = %s
                """,
                (h["id"],),
            )
            h["items"] = cur.fetchall()
        return {"items": headers}


@router.post("/penjualan", status_code=status.HTTP_201_CREATED)
def create_penjualan(
    body: PenjualanCreate,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id, nama_pelanggan FROM pelanggan WHERE id = %s", (body.pelanggan_id,))
        pelanggan = cur.fetchone()
        if not pelanggan:
            raise HTTPException(status_code=404, detail="Pelanggan tidak ditemukan.")

        kode_pjl = generate_kode("PJL")
        total_kg = sum(i.jumlah_kg for i in body.items)
        total_harga = sum(i.jumlah_kg * i.harga_per_kg for i in body.items)

        cur.execute(
            """
            INSERT INTO penjualan (
                kode_penjualan, pelanggan_id, user_id, tanggal_penjualan,
                total_jumlah_kg, total_harga, metode_pembayaran, status_pembayaran, status_transaksi, catatan
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                kode_pjl,
                body.pelanggan_id,
                user["id"],
                body.tanggal_penjualan,
                total_kg,
                total_harga,
                body.metode_pembayaran,
                body.status_pembayaran,
                body.status_transaksi,
                body.catatan,
            ),
        )
        pjl_id = cur.lastrowid

        for item in body.items:
            subtotal = item.jumlah_kg * item.harga_per_kg
            cur.execute(
                """
                INSERT INTO detail_penjualan (penjualan_id, barang_id, jumlah_kg, harga_per_kg, subtotal)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (pjl_id, item.barang_id, item.jumlah_kg, item.harga_per_kg, subtotal),
            )
            if body.status_transaksi == "selesai":
                adjust_stock_tx(
                    cur,
                    item.barang_id,
                    -item.jumlah_kg,
                    "penjualan",
                    kode_pjl,
                    f"Penjualan tembakau ke {pelanggan['nama_pelanggan']}",
                    user["id"],
                )

        if body.status_transaksi == "selesai" and body.status_pembayaran == "lunas":
            record_keuangan_tx(
                cur,
                body.tanggal_penjualan,
                "pemasukan",
                "penjualan_tembakau",
                total_harga,
                "penjualan",
                kode_pjl,
                f"Penerimaan penjualan {kode_pjl} ({pelanggan['nama_pelanggan']})",
                user["id"],
            )

        catat_audit(cur, user, "CREATE", "penjualan", kode_pjl, f"Total: {total_kg} kg, Rp {total_harga:,.0f}", request)
        return {"id": pjl_id, "kode_penjualan": kode_pjl, "message": "Transaksi penjualan berhasil disimpan."}


# ==================== 6. KEUANGAN ====================
@router.get("/keuangan")
def list_keuangan(user: dict = Depends(require_roles("admin", "ketua"))):
    with get_db_read() as (_, cur):
        cur.execute(
            """
            SELECT k.*, u.nama_lengkap AS nama_petugas
            FROM keuangan k
            JOIN users u ON u.id = k.user_id
            ORDER BY k.tanggal DESC, k.id DESC
            """
        )
        items = cur.fetchall()
        cur.execute(
            """
            SELECT
              COALESCE(SUM(CASE WHEN jenis='pemasukan' THEN jumlah ELSE 0 END), 0) AS total_pemasukan,
              COALESCE(SUM(CASE WHEN jenis='pengeluaran' THEN jumlah ELSE 0 END), 0) AS total_pengeluaran
            FROM keuangan
            """
        )
        ringkasan = cur.fetchone()
        saldo = float(ringkasan["total_pemasukan"]) - float(ringkasan["total_pengeluaran"])
        return {
            "items": items,
            "ringkasan": {
                "total_pemasukan": float(ringkasan["total_pemasukan"]),
                "total_pengeluaran": float(ringkasan["total_pengeluaran"]),
                "saldo_bersih": saldo,
            },
        }


@router.post("/keuangan", status_code=status.HTTP_201_CREATED)
def create_keuangan(
    body: KeuanganCreate,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        kode = record_keuangan_tx(
            cur,
            body.tanggal,
            body.jenis,
            body.kategori,
            body.jumlah,
            "keuangan",
            "MANUAL",
            body.keterangan.strip(),
            user["id"],
        )
        catat_audit(cur, user, "CREATE", "keuangan", kode, f"{body.jenis} Rp {body.jumlah:,.0f}", request)
        return {"kode_transaksi": kode, "message": "Transaksi keuangan berhasil dicatat."}
