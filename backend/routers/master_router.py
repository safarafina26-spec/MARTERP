from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from ..db import get_db_read, get_db_tx
from ..security import catat_audit, get_current_user, require_roles

router = APIRouter(prefix="/api", tags=["Master Data"])


class PetaniCreate(BaseModel):
    kode_petani: str = Field(..., min_length=2, max_length=30)
    nama: str = Field(..., min_length=2, max_length=120)
    nik: str = Field(..., min_length=8, max_length=20)
    no_hp: str = Field(..., min_length=6, max_length=25)
    alamat: str = Field(..., min_length=3)
    desa: str = Field(..., min_length=2, max_length=80)
    kecamatan: str = Field(..., min_length=2, max_length=80)
    kelompok_tani: str = Field(default="Poktan Tembakau Sejahtera", max_length=100)
    luas_lahan_ha: float = Field(default=0.0, ge=0.0)
    status: str = Field(default="aktif", pattern="^(aktif|nonaktif)$")


class PetaniUpdate(BaseModel):
    nama: str = Field(..., min_length=2, max_length=120)
    no_hp: str = Field(..., min_length=6, max_length=25)
    alamat: str = Field(..., min_length=3)
    desa: str = Field(..., min_length=2, max_length=80)
    kecamatan: str = Field(..., min_length=2, max_length=80)
    kelompok_tani: str = Field(default="Poktan Tembakau Sejahtera", max_length=100)
    luas_lahan_ha: float = Field(default=0.0, ge=0.0)
    status: str = Field(default="aktif", pattern="^(aktif|nonaktif)$")


class PemasokIn(BaseModel):
    kode_pemasok: str = Field(..., min_length=2, max_length=30)
    nama_pemasok: str = Field(..., min_length=2, max_length=150)
    kategori: str = Field(..., pattern="^(bibit|pupuk|pestisida|alat|campuran)$")
    kontak_person: str = Field(..., min_length=2, max_length=100)
    no_hp: str = Field(..., min_length=6, max_length=25)
    email: Optional[str] = Field(default=None, max_length=120)
    alamat: str = Field(..., min_length=3)
    kota: str = Field(default="Pamekasan", max_length=80)
    status: str = Field(default="aktif", pattern="^(aktif|nonaktif)$")


class BarangIn(BaseModel):
    kode_barang: str = Field(..., min_length=2, max_length=30)
    nama_barang: str = Field(..., min_length=2, max_length=150)
    kategori: str = Field(..., pattern="^(bibit|pupuk|pestisida|alat|tembakau)$")
    satuan: str = Field(..., min_length=1, max_length=30)
    stok_minimum: float = Field(default=10.0, ge=0.0)
    harga_satuan: float = Field(default=0.0, ge=0.0)
    keterangan: Optional[str] = None


class LahanIn(BaseModel):
    kode_lahan: str = Field(..., min_length=2, max_length=30)
    petani_id: int
    nama_lahan: str = Field(..., min_length=2, max_length=120)
    lokasi_desa: str = Field(..., min_length=2, max_length=100)
    kecamatan: str = Field(..., min_length=2, max_length=80)
    luas_ha: float = Field(..., gt=0.0)
    jenis_tanah: str = Field(default="Mediteran", max_length=80)
    status_lahan: str = Field(default="siap_tanam", pattern="^(siap_tanam|sedang_tanam|panen|istirahat)$")


class PelangganIn(BaseModel):
    kode_pelanggan: str = Field(..., min_length=2, max_length=30)
    nama_pelanggan: str = Field(..., min_length=2, max_length=150)
    jenis: str = Field(..., pattern="^(pabrik_rokok|pengepul|pedagang_besar|ekspor)$")
    kontak_person: str = Field(..., min_length=2, max_length=100)
    no_hp: str = Field(..., min_length=6, max_length=25)
    alamat: str = Field(..., min_length=3)
    kota: str = Field(default="Pamekasan", max_length=80)


# -------------------- PETANI --------------------
@router.get("/petani")
def list_petani(
    q: Optional[str] = Query(default=None),
    kecamatan: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
):
    with get_db_read() as (_, cur):
        sql = "SELECT * FROM petani WHERE 1=1"
        params = []
        if user["role"] == "petani" and user.get("petani_id"):
            sql += " AND id = %s"
            params.append(user["petani_id"])
        if q:
            like = f"%{q.strip()}%"
            sql += " AND (nama LIKE %s OR kode_petani LIKE %s OR nik LIKE %s OR desa LIKE %s)"
            params.extend([like, like, like, like])
        if kecamatan:
            sql += " AND kecamatan = %s"
            params.append(kecamatan)
        sql += " ORDER BY id DESC"
        cur.execute(sql, params)
        return {"items": cur.fetchall()}


@router.post("/petani", status_code=status.HTTP_201_CREATED)
def create_petani(
    body: PetaniCreate,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute(
            "SELECT id FROM petani WHERE kode_petani = %s OR nik = %s",
            (body.kode_petani.strip(), body.nik.strip()),
        )
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Kode petani atau NIK sudah terdaftar.")
        cur.execute(
            """
            INSERT INTO petani (kode_petani, nama, nik, no_hp, alamat, desa, kecamatan, kelompok_tani, luas_lahan_ha, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                body.kode_petani.strip(),
                body.nama.strip(),
                body.nik.strip(),
                body.no_hp.strip(),
                body.alamat.strip(),
                body.desa.strip(),
                body.kecamatan.strip(),
                body.kelompok_tani.strip(),
                body.luas_lahan_ha,
                body.status,
            ),
        )
        new_id = cur.lastrowid
        catat_audit(cur, user, "CREATE", "petani", body.kode_petani, f"Tambah petani {body.nama}", request)
        return {"id": new_id, "message": "Data petani berhasil ditambahkan."}


@router.put("/petani/{petani_id}")
def update_petani(
    petani_id: int,
    body: PetaniUpdate,
    request: Request,
    user: dict = Depends(require_roles("admin", "petani")),
):
    if user["role"] == "petani" and user.get("petani_id") != petani_id:
        raise HTTPException(status_code=403, detail="Anda hanya dapat mengubah data profil petani milik sendiri.")
    with get_db_tx() as (_, cur):
        cur.execute("SELECT kode_petani FROM petani WHERE id = %s", (petani_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Data petani tidak ditemukan.")
        cur.execute(
            """
            UPDATE petani
            SET nama=%s, no_hp=%s, alamat=%s, desa=%s, kecamatan=%s, kelompok_tani=%s, luas_lahan_ha=%s, status=%s
            WHERE id=%s
            """,
            (
                body.nama.strip(),
                body.no_hp.strip(),
                body.alamat.strip(),
                body.desa.strip(),
                body.kecamatan.strip(),
                body.kelompok_tani.strip(),
                body.luas_lahan_ha,
                body.status,
                petani_id,
            ),
        )
        catat_audit(cur, user, "UPDATE", "petani", row["kode_petani"], f"Perbarui petani {body.nama}", request)
        return {"message": "Data petani berhasil diperbarui."}


@router.delete("/petani/{petani_id}")
def delete_petani(
    petani_id: int,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT kode_petani, nama FROM petani WHERE id = %s", (petani_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Data petani tidak ditemukan.")
        try:
            cur.execute("DELETE FROM petani WHERE id = %s", (petani_id,))
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Petani tidak dapat dihapus karena sudah terhubung dengan data lahan, budidaya, atau produksi.",
            )
        catat_audit(cur, user, "DELETE", "petani", row["kode_petani"], f"Hapus petani {row['nama']}", request)
        return {"message": "Data petani berhasil dihapus."}


# -------------------- PEMASOK --------------------
@router.get("/pemasok")
def list_pemasok(q: Optional[str] = None, user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        sql = "SELECT * FROM pemasok WHERE 1=1"
        params = []
        if q:
            like = f"%{q.strip()}%"
            sql += " AND (nama_pemasok LIKE %s OR kode_pemasok LIKE %s OR kategori LIKE %s)"
            params.extend([like, like, like])
        sql += " ORDER BY id DESC"
        cur.execute(sql, params)
        return {"items": cur.fetchall()}


@router.post("/pemasok", status_code=status.HTTP_201_CREATED)
def create_pemasok(
    body: PemasokIn,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id FROM pemasok WHERE kode_pemasok = %s", (body.kode_pemasok.strip(),))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Kode pemasok sudah ada.")
        cur.execute(
            """
            INSERT INTO pemasok (kode_pemasok, nama_pemasok, kategori, kontak_person, no_hp, email, alamat, kota, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                body.kode_pemasok.strip(),
                body.nama_pemasok.strip(),
                body.kategori,
                body.kontak_person.strip(),
                body.no_hp.strip(),
                body.email,
                body.alamat.strip(),
                body.kota.strip(),
                body.status,
            ),
        )
        new_id = cur.lastrowid
        catat_audit(cur, user, "CREATE", "pemasok", body.kode_pemasok, body.nama_pemasok, request)
        return {"id": new_id, "message": "Data pemasok berhasil ditambahkan."}


@router.put("/pemasok/{pemasok_id}")
def update_pemasok(
    pemasok_id: int,
    body: PemasokIn,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id FROM pemasok WHERE id = %s", (pemasok_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Pemasok tidak ditemukan.")
        cur.execute(
            """
            UPDATE pemasok
            SET nama_pemasok=%s, kategori=%s, kontak_person=%s, no_hp=%s, email=%s, alamat=%s, kota=%s, status=%s
            WHERE id=%s
            """,
            (
                body.nama_pemasok.strip(),
                body.kategori,
                body.kontak_person.strip(),
                body.no_hp.strip(),
                body.email,
                body.alamat.strip(),
                body.kota.strip(),
                body.status,
                pemasok_id,
            ),
        )
        catat_audit(cur, user, "UPDATE", "pemasok", body.kode_pemasok, body.nama_pemasok, request)
        return {"message": "Data pemasok berhasil diperbarui."}


@router.delete("/pemasok/{pemasok_id}")
def delete_pemasok(
    pemasok_id: int,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT kode_pemasok FROM pemasok WHERE id = %s", (pemasok_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Pemasok tidak ditemukan.")
        try:
            cur.execute("DELETE FROM pemasok WHERE id = %s", (pemasok_id,))
        except Exception:
            raise HTTPException(status_code=400, detail="Pemasok terhubung dengan transaksi pengadaan.")
        catat_audit(cur, user, "DELETE", "pemasok", row["kode_pemasok"], "Hapus pemasok", request)
        return {"message": "Data pemasok berhasil dihapus."}


# -------------------- BARANG --------------------
@router.get("/barang")
def list_barang(kategori: Optional[str] = None, user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        sql = "SELECT * FROM barang WHERE 1=1"
        params = []
        if kategori:
            sql += " AND kategori = %s"
            params.append(kategori)
        sql += " ORDER BY kategori, nama_barang"
        cur.execute(sql, params)
        return {"items": cur.fetchall()}


@router.post("/barang", status_code=status.HTTP_201_CREATED)
def create_barang(
    body: BarangIn,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id FROM barang WHERE kode_barang = %s", (body.kode_barang.strip(),))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Kode barang sudah terdaftar.")
        cur.execute(
            """
            INSERT INTO barang (kode_barang, nama_barang, kategori, satuan, stok, stok_minimum, harga_satuan, keterangan)
            VALUES (%s, %s, %s, %s, 0.00, %s, %s, %s)
            """,
            (
                body.kode_barang.strip(),
                body.nama_barang.strip(),
                body.kategori,
                body.satuan.strip(),
                body.stok_minimum,
                body.harga_satuan,
                body.keterangan,
            ),
        )
        new_id = cur.lastrowid
        catat_audit(cur, user, "CREATE", "barang", body.kode_barang, body.nama_barang, request)
        return {"id": new_id, "message": "Master barang berhasil ditambahkan."}


# -------------------- LAHAN --------------------
@router.get("/lahan")
def list_lahan(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        sql = """
            SELECT l.*, p.nama AS nama_petani, p.kode_petani
            FROM lahan l
            JOIN petani p ON p.id = l.petani_id
            WHERE 1=1
        """
        params = []
        if user["role"] == "petani" and user.get("petani_id"):
            sql += " AND l.petani_id = %s"
            params.append(user["petani_id"])
        sql += " ORDER BY l.id DESC"
        cur.execute(sql, params)
        return {"items": cur.fetchall()}


@router.post("/lahan", status_code=status.HTTP_201_CREATED)
def create_lahan(
    body: LahanIn,
    request: Request,
    user: dict = Depends(require_roles("admin", "petani")),
):
    if user["role"] == "petani" and user.get("petani_id") != body.petani_id:
        raise HTTPException(status_code=403, detail="Petani hanya dapat mendaftarkan lahan miliknya sendiri.")
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id FROM lahan WHERE kode_lahan = %s", (body.kode_lahan.strip(),))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Kode lahan sudah digunakan.")
        cur.execute(
            """
            INSERT INTO lahan (kode_lahan, petani_id, nama_lahan, lokasi_desa, kecamatan, luas_ha, jenis_tanah, status_lahan)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                body.kode_lahan.strip(),
                body.petani_id,
                body.nama_lahan.strip(),
                body.lokasi_desa.strip(),
                body.kecamatan.strip(),
                body.luas_ha,
                body.jenis_tanah.strip(),
                body.status_lahan,
            ),
        )
        new_id = cur.lastrowid
        catat_audit(cur, user, "CREATE", "lahan", body.kode_lahan, body.nama_lahan, request)
        return {"id": new_id, "message": "Data lahan berhasil ditambahkan."}


# -------------------- PELANGGAN --------------------
@router.get("/pelanggan")
def list_pelanggan(user: dict = Depends(get_current_user)):
    with get_db_read() as (_, cur):
        cur.execute("SELECT * FROM pelanggan ORDER BY id DESC")
        return {"items": cur.fetchall()}


@router.post("/pelanggan", status_code=status.HTTP_201_CREATED)
def create_pelanggan(
    body: PelangganIn,
    request: Request,
    user: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id FROM pelanggan WHERE kode_pelanggan = %s", (body.kode_pelanggan.strip(),))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Kode pelanggan sudah terdaftar.")
        cur.execute(
            """
            INSERT INTO pelanggan (kode_pelanggan, nama_pelanggan, jenis, kontak_person, no_hp, alamat, kota)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                body.kode_pelanggan.strip(),
                body.nama_pelanggan.strip(),
                body.jenis,
                body.kontak_person.strip(),
                body.no_hp.strip(),
                body.alamat.strip(),
                body.kota.strip(),
            ),
        )
        new_id = cur.lastrowid
        catat_audit(cur, user, "CREATE", "pelanggan", body.kode_pelanggan, body.nama_pelanggan, request)
        return {"id": new_id, "message": "Data pelanggan berhasil ditambahkan."}
