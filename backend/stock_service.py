from datetime import datetime
from fastapi import HTTPException


def generate_kode(prefix: str) -> str:
    return f"{prefix}-{datetime.now().strftime('%Y%m%d%H%M%S%f')[:18]}"


def adjust_stock_tx(
    cur,
    barang_id: int,
    delta: float,
    sumber_modul: str,
    referensi_kode: str,
    keterangan: str,
    user_id: int,
):
    """
    Helper tunggal untuk mutasi stok dengan row-level locking (FOR UPDATE).
    Menjamin stok tidak pernah negatif dan selalu tercatat di tabel persediaan.
    """
    cur.execute(
        "SELECT id, kode_barang, nama_barang, satuan, stok FROM barang WHERE id = %s FOR UPDATE",
        (barang_id,),
    )
    barang = cur.fetchone()
    if not barang:
        raise HTTPException(status_code=404, detail=f"Barang ID {barang_id} tidak ditemukan.")

    stok_sebelum = float(barang["stok"])
    stok_sesudah = stok_sebelum + float(delta)

    if stok_sesudah < 0:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Stok tidak mencukupi untuk {barang['nama_barang']}. "
                f"Tersedia: {stok_sebelum:.2f} {barang['satuan']}, dibutuhkan: {abs(delta):.2f} {barang['satuan']}."
            ),
        )

    cur.execute("UPDATE barang SET stok = %s WHERE id = %s", (stok_sesudah, barang_id))

    jenis_mutasi = "masuk" if delta >= 0 else "keluar"
    kode_mutasi = generate_kode("MTS")
    cur.execute(
        """
        INSERT INTO persediaan (
            kode_mutasi, barang_id, jenis_mutasi, sumber_modul, referensi_kode,
            jumlah, stok_sebelum, stok_sesudah, keterangan, user_id
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            kode_mutasi,
            barang_id,
            jenis_mutasi,
            sumber_modul,
            referensi_kode,
            abs(float(delta)),
            stok_sebelum,
            stok_sesudah,
            keterangan,
            user_id,
        ),
    )
    return {
        "barang_id": barang_id,
        "nama_barang": barang["nama_barang"],
        "stok_sebelum": stok_sebelum,
        "stok_sesudah": stok_sesudah,
        "kode_mutasi": kode_mutasi,
    }


def record_keuangan_tx(
    cur,
    tanggal,
    jenis: str,
    kategori: str,
    jumlah: float,
    referensi_modul: str,
    referensi_kode: str,
    keterangan: str,
    user_id: int,
):
    if jumlah <= 0:
        return None
    kode_trx = generate_kode("KEU")
    cur.execute(
        """
        INSERT INTO keuangan (
            kode_transaksi, tanggal, jenis, kategori, jumlah,
            referensi_modul, referensi_kode, keterangan, user_id
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            kode_trx,
            tanggal,
            jenis,
            kategori,
            jumlah,
            referensi_modul,
            referensi_kode,
            keterangan,
            user_id,
        ),
    )
    return kode_trx
