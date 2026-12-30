import threading
import time
import requests
import uvicorn
from backend.main import app
from backend.seed import init_schema_and_seed

BASE_URL = "http://127.0.0.1:8010"


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def get(self, path, headers=None):
        return requests.get(f"{self.base_url}{path}", headers=headers, timeout=10)

    def post(self, path, json=None, headers=None):
        return requests.post(f"{self.base_url}{path}", json=json, headers=headers, timeout=10)

    def put(self, path, json=None, headers=None):
        return requests.put(f"{self.base_url}{path}", json=json, headers=headers, timeout=10)

    def delete(self, path, headers=None):
        return requests.delete(f"{self.base_url}{path}", headers=headers, timeout=10)


def start_test_server():
    config = uvicorn.Config(app, host="127.0.0.1", port=8010, log_level="warning")
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    for _ in range(30):
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=1)
            if r.status_code == 200:
                return server
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("Server gagal start untuk pengujian.")


def run_all_tests():
    init_schema_and_seed(reset=True)
    server = start_test_server()
    client = ApiClient(BASE_URL)

    try:
        # 1. Health & Frontend static check
        r = client.get("/api/health")
        assert r.status_code == 200 and r.json()["db_check"] is True, f"Health failed: {r.text}"
        assert client.get("/").status_code == 200
        assert client.get("/static/js/app.js").status_code == 200

        # 2. Auth & RBAC
        r_bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
        assert r_bad.status_code == 401

        r_admin = client.post("/api/auth/login", json={"username": "admin", "password": "password123"})
        assert r_admin.status_code == 200
        admin_hdr = {"Authorization": f"Bearer {r_admin.json()['access_token']}"}

        r_ketua = client.post("/api/auth/login", json={"username": "ketua", "password": "password123"})
        assert r_ketua.status_code == 200
        ketua_hdr = {"Authorization": f"Bearer {r_ketua.json()['access_token']}"}

        r_petani = client.post("/api/auth/login", json={"username": "petani1", "password": "password123"})
        assert r_petani.status_code == 200
        petani_hdr = {"Authorization": f"Bearer {r_petani.json()['access_token']}"}

        assert client.get("/api/keuangan", headers=petani_hdr).status_code == 403
        assert client.post("/api/petani", headers=ketua_hdr, json={
            "kode_petani": "PTN-X", "nama": "Test", "nik": "12345678", "no_hp": "08123456",
            "alamat": "Jl Test", "desa": "Samatan", "kecamatan": "Proppo"
        }).status_code == 403

        # 3. Petani CRUD & Search
        r_ptn_create = client.post("/api/petani", headers=admin_hdr, json={
            "kode_petani": "PTN-UAT1", "nama": "UAT Petani Baru", "nik": "352899990001",
            "no_hp": "081299990001", "alamat": "Dusun Uji", "desa": "Samatan",
            "kecamatan": "Proppo", "luas_lahan_ha": 1.2
        })
        assert r_ptn_create.status_code == 201, r_ptn_create.text
        ptn_id = r_ptn_create.json()["id"]

        r_ptn_search = client.get("/api/petani?q=UAT", headers=admin_hdr)
        assert len(r_ptn_search.json()["items"]) == 1

        r_ptn_upd = client.put(f"/api/petani/{ptn_id}", headers=admin_hdr, json={
            "nama": "UAT Petani Diubah", "no_hp": "081299990002", "alamat": "Dusun Uji 2",
            "desa": "Samatan", "kecamatan": "Proppo", "luas_lahan_ha": 1.5, "status": "aktif"
        })
        assert r_ptn_upd.status_code == 200
        assert client.delete(f"/api/petani/{ptn_id}", headers=admin_hdr).status_code == 200

        # 4. Pengadaan -> Terima -> Stok bertambah & Keuangan tercatat
        brg_list = client.get("/api/barang", headers=admin_hdr).json()["items"]
        npk = next(b for b in brg_list if b["kode_barang"] == "BRG-002")
        stok_awal_npk = float(npk["stok"])

        r_pgd = client.post("/api/pengadaan", headers=admin_hdr, json={
            "pemasok_id": 1, "tanggal_pengadaan": "2026-12-30", "status": "dipesan",
            "catatan": "UAT Pengadaan", "items": [{"barang_id": npk["id"], "jumlah": 10, "harga_satuan": 145000}]
        })
        assert r_pgd.status_code == 201
        pgd_id = r_pgd.json()["id"]

        npk_mid = next(b for b in client.get("/api/barang", headers=admin_hdr).json()["items"] if b["id"] == npk["id"])
        assert float(npk_mid["stok"]) == stok_awal_npk

        assert client.post(f"/api/pengadaan/{pgd_id}/terima", headers=admin_hdr).status_code == 200
        npk_after = next(b for b in client.get("/api/barang", headers=admin_hdr).json()["items"] if b["id"] == npk["id"])
        assert float(npk_after["stok"]) == stok_awal_npk + 10

        # 5. Budidaya: validasi stok negatif harus ditolak
        r_neg = client.post("/api/budidaya", headers=admin_hdr, json={
            "lahan_id": 1, "petani_id": 1, "varietas": "Prancak 95",
            "tanggal_tanam": "2026-12-01", "fase": "pemupukan", "tanggal_aktivitas": "2026-12-30",
            "barang_id": npk["id"], "jumlah_barang": 99999, "biaya_operasional": 100000
        })
        assert r_neg.status_code == 400, "Stok negatif seharusnya ditolak!"

        r_bdy = client.post("/api/budidaya", headers=admin_hdr, json={
            "lahan_id": 1, "petani_id": 1, "varietas": "Prancak 95",
            "tanggal_tanam": "2026-12-01", "fase": "pemupukan", "tanggal_aktivitas": "2026-12-30",
            "barang_id": npk["id"], "jumlah_barang": 5, "biaya_operasional": 250000
        })
        assert r_bdy.status_code == 201
        bdy_id = r_bdy.json()["id"]

        # 6. Produksi menambah stok tembakau
        tbk_a = next(b for b in brg_list if b["kode_barang"] == "TBK-001")
        stok_awal_tbk = float(tbk_a["stok"])
        r_prd = client.post("/api/produksi", headers=admin_hdr, json={
            "budidaya_id": bdy_id, "barang_tembakau_id": tbk_a["id"],
            "tanggal_panen": "2026-12-30", "jumlah_kg": 120, "kualitas": "Grade A - Daun Atas",
            "kadar_air_persen": 13.5
        })
        assert r_prd.status_code == 201

        # 7. Penjualan mengurangi stok tembakau & menambah pemasukan keuangan
        r_pjl = client.post("/api/penjualan", headers=admin_hdr, json={
            "pelanggan_id": 1, "tanggal_penjualan": "2026-12-30",
            "metode_pembayaran": "transfer", "status_pembayaran": "lunas", "status_transaksi": "selesai",
            "items": [{"barang_id": tbk_a["id"], "jumlah_kg": 20, "harga_per_kg": 78000}]
        })
        assert r_pjl.status_code == 201

        tbk_after = next(b for b in client.get("/api/barang", headers=admin_hdr).json()["items"] if b["id"] == tbk_a["id"])
        assert float(tbk_after["stok"]) == stok_awal_tbk + 120 - 20

        # 8. Dashboard, 6 Laporan, Audit Log, & Backup
        assert client.get("/api/dashboard", headers=ketua_hdr).status_code == 200
        for lap in ["pengadaan", "persediaan", "budidaya", "produksi", "penjualan", "keuangan"]:
            assert client.get(f"/api/laporan/{lap}", headers=ketua_hdr).status_code == 200
        assert client.get("/api/audit-log", headers=ketua_hdr).status_code == 200
        r_bak = client.post("/api/backup", headers=admin_hdr)
        assert r_bak.status_code == 200
        fname = r_bak.json()["filename"]
        assert client.get(f"/api/backup/download/{fname}", headers=admin_hdr).status_code == 200

        init_schema_and_seed(reset=True)
        print("SEMUA PENGUJIAN INTEGRASI & RBAC MATERP BERHASIL (100% PASS)!")
    finally:
        server.should_exit = True


if __name__ == "__main__":
    run_all_tests()
