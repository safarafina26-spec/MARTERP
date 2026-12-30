let currentUser = null;
let currentModule = "dashboard";
let chartKeuangan = null;
let chartProduksi = null;

function showToast(msg, type = "success") {
  const container = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

function openModal(title, htmlContent) {
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-body").innerHTML = htmlContent;
  document.getElementById("modal-backdrop").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("modal-backdrop").classList.add("hidden");
  document.getElementById("modal-body").innerHTML = "";
}

function fillDemo(username) {
  document.getElementById("login-username").value = username;
  document.getElementById("login-password").value = "password123";
}

function initAppShell() {
  document.getElementById("login-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
  document.getElementById("user-fullname").textContent = currentUser.nama_lengkap;
  const roleLabel = {
    admin: "Administrator",
    ketua: "Ketua Kelompok Tani",
    petani: "Petani Anggota",
  }[currentUser.role] || currentUser.role;
  document.getElementById("user-role-badge").textContent = roleLabel;
  document.getElementById("topbar-date").textContent = new Date().toLocaleDateString("id-ID", {
    weekday: "long", year: "numeric", month: "long", day: "numeric",
  });

  document.querySelectorAll("#sidebar-nav .nav-item").forEach((btn) => {
    const roles = btn.getAttribute("data-roles");
    if (roles && !roles.split(",").includes(currentUser.role)) {
      btn.classList.add("hidden");
    } else {
      btn.classList.remove("hidden");
    }
  });

  loadModule("dashboard");
}

async function loadModule(mod) {
  currentModule = mod;
  document.querySelectorAll("#sidebar-nav .nav-item").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-module") === mod);
  });
  const titles = {
    dashboard: "Dashboard ERP",
    petani: "Data Petani Tembakau",
    pemasok: "Data Pemasok Sarana",
    pengadaan: "Modul Pengadaan",
    persediaan: "Modul Persediaan & Stok",
    budidaya: "Modul Budidaya & Lahan",
    produksi: "Modul Produksi & Panen",
    penjualan: "Modul Penjualan Tembakau",
    keuangan: "Modul Keuangan Poktan",
    laporan: "Modul Laporan Terpadu",
    keamanan: "Riwayat Audit & Backup Database",
  };
  document.getElementById("page-title").textContent = titles[mod] || "MATERP";
  document.getElementById("sidebar").classList.remove("open");

  const area = document.getElementById("content-area");
  area.innerHTML = `<div class="card">Memuat data...</div>`;

  try {
    if (mod === "dashboard") await renderDashboard(area);
    else if (mod === "petani") await renderPetani(area);
    else if (mod === "pemasok") await renderPemasok(area);
    else if (mod === "pengadaan") await renderPengadaan(area);
    else if (mod === "persediaan") await renderPersediaan(area);
    else if (mod === "budidaya") await renderBudidaya(area);
    else if (mod === "produksi") await renderProduksi(area);
    else if (mod === "penjualan") await renderPenjualan(area);
    else if (mod === "keuangan") await renderKeuangan(area);
    else if (mod === "laporan") await renderLaporan(area);
    else if (mod === "keamanan") await renderKeamanan(area);
  } catch (err) {
    area.innerHTML = `<div class="alert-error">${escapeHtml(err.message)}</div>`;
  }
}

// ==================== 1. DASHBOARD ====================
async function renderDashboard(area) {
  const data = await apiFetch("/api/dashboard");
  const r = data.ringkasan;
  area.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Petani Aktif</div>
        <div class="kpi-value">${r.total_petani} Orang</div>
        <div class="kpi-sub">Pemasok aktif: ${r.total_pemasok}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Stok Tembakau Siap Jual</div>
        <div class="kpi-value">${formatAngka(r.stok_tembakau_kg)} kg</div>
        <div class="kpi-sub">Total panen: ${formatAngka(r.total_produksi_kg)} kg</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Pengadaan Diterima</div>
        <div class="kpi-value">${formatRupiah(r.nilai_pengadaan)}</div>
        <div class="kpi-sub">${r.jumlah_pengadaan} transaksi selesai</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Penjualan Tembakau</div>
        <div class="kpi-value">${formatRupiah(r.nilai_penjualan)}</div>
        <div class="kpi-sub">${r.jumlah_penjualan} transaksi selesai</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Saldo Kas Poktan</div>
        <div class="kpi-value">${formatRupiah(r.saldo_kas)}</div>
        <div class="kpi-sub">Masuk: ${formatRupiah(r.total_pemasukan)}</div>
      </div>
    </div>

    <div class="charts-grid">
      <div class="card">
        <div class="card-header"><div class="card-title">Grafik Arus Kas (Pemasukan vs Pengeluaran)</div></div>
        <canvas id="chart-keuangan" height="120"></canvas>
      </div>
      <div class="card">
        <div class="card-header"><div class="card-title">Produksi per Kualitas (kg)</div></div>
        <canvas id="chart-produksi" height="180"></canvas>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><div class="card-title">Ringkasan Stok Barang &amp; Hasil Panen</div></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Nama Barang</th><th>Kategori</th><th>Stok Saat Ini</th><th>Batas Min.</th><th>Status</th></tr></thead>
          <tbody>
            ${data.stok_barang.map((b) => {
              const rendah = Number(b.stok) <= Number(b.stok_minimum);
              return `<tr>
                <td><code>${escapeHtml(b.kode_barang)}</code></td>
                <td>${escapeHtml(b.nama_barang)}</td>
                <td>${escapeHtml(b.kategori)}</td>
                <td><strong>${formatAngka(b.stok)} ${escapeHtml(b.satuan)}</strong></td>
                <td>${formatAngka(b.stok_minimum)} ${escapeHtml(b.satuan)}</td>
                <td><span class="badge ${rendah ? "badge-red" : "badge-green"}">${rendah ? "Stok Menipis" : "Aman"}</span></td>
              </tr>`;
            }).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  if (chartKeuangan) chartKeuangan.destroy();
  if (chartProduksi) chartProduksi.destroy();

  const ctxKeu = document.getElementById("chart-keuangan").getContext("2d");
  chartKeuangan = new Chart(ctxKeu, {
    type: "bar",
    data: {
      labels: data.grafik_keuangan.map((g) => g.bulan),
      datasets: [
        { label: "Pemasukan (Rp)", data: data.grafik_keuangan.map((g) => g.pemasukan), backgroundColor: "#1f5c3a" },
        { label: "Pengeluaran (Rp)", data: data.grafik_keuangan.map((g) => g.pengeluaran), backgroundColor: "#d97706" },
      ],
    },
    options: { responsive: true, plugins: { legend: { position: "bottom" } } },
  });

  const ctxPrd = document.getElementById("chart-produksi").getContext("2d");
  chartProduksi = new Chart(ctxPrd, {
    type: "doughnut",
    data: {
      labels: data.grafik_produksi.map((g) => g.kualitas),
      datasets: [{
        data: data.grafik_produksi.map((g) => g.total_kg),
        backgroundColor: ["#1f5c3a", "#b7791f", "#64748b"],
      }],
    },
    options: { responsive: true, plugins: { legend: { position: "bottom" } } },
  });
}

// ==================== 2. PETANI ====================
async function renderPetani(area, q = "") {
  const res = await apiFetch(`/api/petani${q ? `?q=${encodeURIComponent(q)}` : ""}`);
  const isAdmin = currentUser.role === "admin";
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="toolbar">
          <input type="text" id="search-petani" placeholder="Cari nama, kode, NIK, desa..." value="${escapeHtml(q)}" />
          <button class="btn btn-outline btn-sm" onclick="renderPetani(document.getElementById('content-area'), document.getElementById('search-petani').value)">Cari</button>
        </div>
        ${isAdmin ? `<button class="btn btn-primary btn-sm" onclick="openPetaniModal()">+ Tambah Petani</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Nama Petani</th><th>NIK</th><th>No. HP</th><th>Desa / Kec.</th><th>Luas (Ha)</th><th>Status</th><th>Aksi</th></tr></thead>
          <tbody>
            ${res.items.map((p) => `
              <tr>
                <td><code>${escapeHtml(p.kode_petani)}</code></td>
                <td>${escapeHtml(p.nama)}</td>
                <td>${escapeHtml(p.nik)}</td>
                <td>${escapeHtml(p.no_hp)}</td>
                <td>${escapeHtml(p.desa)}, Kec. ${escapeHtml(p.kecamatan)}</td>
                <td>${formatAngka(p.luas_lahan_ha)}</td>
                <td><span class="badge ${p.status === "aktif" ? "badge-green" : "badge-red"}">${escapeHtml(p.status)}</span></td>
                <td>
                  ${(isAdmin || (currentUser.role === "petani" && currentUser.petani_id === p.id))
                    ? `<button class="btn btn-outline btn-sm" onclick='openPetaniModal(${JSON.stringify(p)})'>Ubah</button>` : "-"}
                  ${isAdmin ? `<button class="btn btn-danger btn-sm" onclick="deletePetani(${p.id})">Hapus</button>` : ""}
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function openPetaniModal(existing = null) {
  const isEdit = Boolean(existing);
  openModal(isEdit ? "Ubah Data Petani" : "Tambah Data Petani", `
    <form id="form-petani">
      <div class="form-grid">
        <div class="form-group"><label>Kode Petani</label><input name="kode_petani" required ${isEdit ? "readonly" : ""} value="${escapeHtml(existing?.kode_petani || "")}" placeholder="PTN-006" /></div>
        <div class="form-group"><label>NIK</label><input name="nik" required ${isEdit ? "readonly" : ""} value="${escapeHtml(existing?.nik || "")}" placeholder="3528..." /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Nama Lengkap</label><input name="nama" required value="${escapeHtml(existing?.nama || "")}" /></div>
        <div class="form-group"><label>No. HP</label><input name="no_hp" required value="${escapeHtml(existing?.no_hp || "")}" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Desa</label><input name="desa" required value="${escapeHtml(existing?.desa || "")}" /></div>
        <div class="form-group"><label>Kecamatan (Pamekasan)</label><input name="kecamatan" required value="${escapeHtml(existing?.kecamatan || "Proppo")}" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Luas Lahan (Ha)</label><input type="number" step="0.01" name="luas_lahan_ha" required value="${existing?.luas_lahan_ha ?? 1.0}" /></div>
        <div class="form-group"><label>Status</label>
          <select name="status">
            <option value="aktif" ${existing?.status === "aktif" ? "selected" : ""}>Aktif</option>
            <option value="nonaktif" ${existing?.status === "nonaktif" ? "selected" : ""}>Nonaktif</option>
          </select>
        </div>
      </div>
      <div class="form-group"><label>Alamat Lengkap</label><textarea name="alamat" rows="2" required>${escapeHtml(existing?.alamat || "")}</textarea></div>
      <button type="submit" class="btn btn-primary btn-block">${isEdit ? "Simpan Perubahan" : "Simpan Petani"}</button>
    </form>
  `);
  document.getElementById("form-petani").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = Object.fromEntries(fd.entries());
    payload.luas_lahan_ha = parseFloat(payload.luas_lahan_ha);
    try {
      if (isEdit) {
        await apiFetch(`/api/petani/${existing.id}`, { method: "PUT", body: JSON.stringify(payload) });
        showToast("Data petani diperbarui.");
      } else {
        await apiFetch("/api/petani", { method: "POST", body: JSON.stringify(payload) });
        showToast("Data petani ditambahkan.");
      }
      closeModal();
      loadModule("petani");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

async function deletePetani(id) {
  if (!confirm("Yakin ingin menghapus data petani ini?")) return;
  try {
    await apiFetch(`/api/petani/${id}`, { method: "DELETE" });
    showToast("Data petani dihapus.");
    loadModule("petani");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==================== 3. PEMASOK ====================
async function renderPemasok(area) {
  const res = await apiFetch("/api/pemasok");
  const isAdmin = currentUser.role === "admin";
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="card-title">Daftar Pemasok Bibit, Pupuk, Pestisida &amp; Alat</div>
        ${isAdmin ? `<button class="btn btn-primary btn-sm" onclick="openPemasokModal()">+ Tambah Pemasok</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Nama Pemasok</th><th>Kategori</th><th>Kontak</th><th>No. HP</th><th>Kota</th><th>Status</th><th>Aksi</th></tr></thead>
          <tbody>
            ${res.items.map((p) => `
              <tr>
                <td><code>${escapeHtml(p.kode_pemasok)}</code></td>
                <td>${escapeHtml(p.nama_pemasok)}</td>
                <td><span class="badge badge-blue">${escapeHtml(p.kategori)}</span></td>
                <td>${escapeHtml(p.kontak_person)}</td>
                <td>${escapeHtml(p.no_hp)}</td>
                <td>${escapeHtml(p.kota)}</td>
                <td><span class="badge ${p.status === "aktif" ? "badge-green" : "badge-red"}">${escapeHtml(p.status)}</span></td>
                <td>
                  ${isAdmin ? `<button class="btn btn-outline btn-sm" onclick='openPemasokModal(${JSON.stringify(p)})'>Ubah</button>
                  <button class="btn btn-danger btn-sm" onclick="deletePemasok(${p.id})">Hapus</button>` : "-"}
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function openPemasokModal(existing = null) {
  const isEdit = Boolean(existing);
  openModal(isEdit ? "Ubah Pemasok" : "Tambah Pemasok", `
    <form id="form-pemasok">
      <div class="form-grid">
        <div class="form-group"><label>Kode Pemasok</label><input name="kode_pemasok" required ${isEdit ? "readonly" : ""} value="${escapeHtml(existing?.kode_pemasok || "")}" placeholder="PMS-005" /></div>
        <div class="form-group"><label>Kategori</label>
          <select name="kategori">
            ${["bibit", "pupuk", "pestisida", "alat", "campuran"].map((k) => `<option value="${k}" ${existing?.kategori === k ? "selected" : ""}>${k}</option>`).join("")}
          </select>
        </div>
      </div>
      <div class="form-group"><label>Nama Pemasok</label><input name="nama_pemasok" required value="${escapeHtml(existing?.nama_pemasok || "")}" /></div>
      <div class="form-grid">
        <div class="form-group"><label>Kontak Person</label><input name="kontak_person" required value="${escapeHtml(existing?.kontak_person || "")}" /></div>
        <div class="form-group"><label>No. HP</label><input name="no_hp" required value="${escapeHtml(existing?.no_hp || "")}" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Kota</label><input name="kota" required value="${escapeHtml(existing?.kota || "Pamekasan")}" /></div>
        <div class="form-group"><label>Status</label>
          <select name="status">
            <option value="aktif" ${existing?.status === "aktif" ? "selected" : ""}>Aktif</option>
            <option value="nonaktif" ${existing?.status === "nonaktif" ? "selected" : ""}>Nonaktif</option>
          </select>
        </div>
      </div>
      <div class="form-group"><label>Alamat</label><textarea name="alamat" rows="2" required>${escapeHtml(existing?.alamat || "")}</textarea></div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Pemasok</button>
    </form>
  `);
  document.getElementById("form-pemasok").onsubmit = async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    try {
      if (isEdit) await apiFetch(`/api/pemasok/${existing.id}`, { method: "PUT", body: JSON.stringify(payload) });
      else await apiFetch("/api/pemasok", { method: "POST", body: JSON.stringify(payload) });
      showToast("Data pemasok disimpan.");
      closeModal();
      loadModule("pemasok");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

async function deletePemasok(id) {
  if (!confirm("Hapus pemasok ini?")) return;
  try {
    await apiFetch(`/api/pemasok/${id}`, { method: "DELETE" });
    showToast("Pemasok dihapus.");
    loadModule("pemasok");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==================== 4. PENGADAAN ====================
async function renderPengadaan(area) {
  const res = await apiFetch("/api/pengadaan");
  const isAdmin = currentUser.role === "admin";
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="card-title">Transaksi Pengadaan Barang Pertanian</div>
        ${isAdmin ? `<button class="btn btn-primary btn-sm" onclick="openPengadaanModal()">+ Buat Pengadaan</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Tanggal</th><th>Pemasok</th><th>Rincian Barang</th><th>Total Biaya</th><th>Status</th><th>Aksi</th></tr></thead>
          <tbody>
            ${res.items.map((p) => `
              <tr>
                <td><code>${escapeHtml(p.kode_pengadaan)}</code></td>
                <td>${escapeHtml(p.tanggal_pengadaan)}</td>
                <td>${escapeHtml(p.nama_pemasok)}</td>
                <td>${p.items.map((i) => `${escapeHtml(i.nama_barang)} (${formatAngka(i.jumlah)} ${escapeHtml(i.satuan)})`).join("<br>")}</td>
                <td><strong>${formatRupiah(p.total_biaya)}</strong></td>
                <td><span class="badge ${p.status === "diterima" ? "badge-green" : "badge-yellow"}">${escapeHtml(p.status)}</span></td>
                <td>${isAdmin && p.status === "dipesan" ? `<button class="btn btn-primary btn-sm" onclick="terimaPengadaan(${p.id})">Terima Barang</button>` : "-"}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

async function openPengadaanModal() {
  const [pms, brg] = await Promise.all([apiFetch("/api/pemasok"), apiFetch("/api/barang")]);
  const nonTembakau = brg.items.filter((b) => b.kategori !== "tembakau");
  openModal("Buat Transaksi Pengadaan", `
    <form id="form-pengadaan">
      <div class="form-grid">
        <div class="form-group"><label>Pemasok</label>
          <select name="pemasok_id" required>${pms.items.map((p) => `<option value="${p.id}">${escapeHtml(p.nama_pemasok)}</option>`).join("")}</select>
        </div>
        <div class="form-group"><label>Tanggal Pengadaan</label><input type="date" name="tanggal_pengadaan" required value="${new Date().toISOString().slice(0, 10)}" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Barang</label>
          <select name="barang_id" required>${nonTembakau.map((b) => `<option value="${b.id}" data-harga="${b.harga_satuan}">${escapeHtml(b.nama_barang)} (${escapeHtml(b.satuan)})</option>`).join("")}</select>
        </div>
        <div class="form-group"><label>Status Awal</label>
          <select name="status">
            <option value="diterima">Diterima (Langsung Tambah Stok &amp; Catat Keuangan)</option>
            <option value="dipesan">Dipesan (Belum Masuk Stok)</option>
          </select>
        </div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Jumlah</label><input type="number" step="0.01" min="1" name="jumlah" required value="10" /></div>
        <div class="form-group"><label>Harga Satuan (Rp)</label><input type="number" step="100" min="0" name="harga_satuan" required value="${nonTembakau[0]?.harga_satuan || 100000}" /></div>
      </div>
      <div class="form-group"><label>Catatan</label><input name="catatan" placeholder="Keterangan pengadaan..." /></div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Pengadaan</button>
    </form>
  `);
  document.getElementById("form-pengadaan").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      pemasok_id: Number(fd.get("pemasok_id")),
      tanggal_pengadaan: fd.get("tanggal_pengadaan"),
      status: fd.get("status"),
      catatan: fd.get("catatan"),
      items: [{
        barang_id: Number(fd.get("barang_id")),
        jumlah: Number(fd.get("jumlah")),
        harga_satuan: Number(fd.get("harga_satuan")),
      }],
    };
    try {
      await apiFetch("/api/pengadaan", { method: "POST", body: JSON.stringify(payload) });
      showToast("Pengadaan berhasil disimpan.");
      closeModal();
      loadModule("pengadaan");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

async function terimaPengadaan(id) {
  try {
    const res = await apiFetch(`/api/pengadaan/${id}/terima`, { method: "POST" });
    showToast(res.message);
    loadModule("pengadaan");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==================== 5. PERSEDIAAN ====================
async function renderPersediaan(area) {
  const res = await apiFetch("/api/persediaan");
  const isAdmin = currentUser.role === "admin";
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="card-title">Stok Gudang Sarana Pertanian &amp; Hasil Panen Tembakau</div>
        ${isAdmin ? `<button class="btn btn-primary btn-sm" onclick="openPenyesuaianModal()">Penyesuaian Stok</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Nama Barang</th><th>Kategori</th><th>Stok Tersedia</th><th>Harga Satuan</th><th>Nilai</th></tr></thead>
          <tbody>
            ${res.stok_barang.map((b) => `
              <tr>
                <td><code>${escapeHtml(b.kode_barang)}</code></td>
                <td>${escapeHtml(b.nama_barang)}</td>
                <td><span class="badge badge-blue">${escapeHtml(b.kategori)}</span></td>
                <td><strong>${formatAngka(b.stok)} ${escapeHtml(b.satuan)}</strong></td>
                <td>${formatRupiah(b.harga_satuan)}</td>
                <td>${formatRupiah(Number(b.stok) * Number(b.harga_satuan))}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><div class="card-title">Riwayat Mutasi Stok (Masuk / Keluar)</div></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode Mutasi</th><th>Barang</th><th>Jenis</th><th>Sumber</th><th>Ref</th><th>Jumlah</th><th>Stok Sebelum &rarr; Sesudah</th><th>Keterangan</th></tr></thead>
          <tbody>
            ${res.mutasi.map((m) => `
              <tr>
                <td><code>${escapeHtml(m.kode_mutasi)}</code></td>
                <td>${escapeHtml(m.nama_barang)}</td>
                <td><span class="badge ${m.jenis_mutasi === "masuk" ? "badge-green" : "badge-red"}">${escapeHtml(m.jenis_mutasi)}</span></td>
                <td>${escapeHtml(m.sumber_modul)}</td>
                <td><code>${escapeHtml(m.referensi_kode || "-")}</code></td>
                <td>${formatAngka(m.jumlah)} ${escapeHtml(m.satuan)}</td>
                <td>${formatAngka(m.stok_sebelum)} &rarr; <strong>${formatAngka(m.stok_sesudah)}</strong></td>
                <td>${escapeHtml(m.keterangan)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

async function openPenyesuaianModal() {
  const brg = await apiFetch("/api/barang");
  openModal("Penyesuaian Stok Manual", `
    <form id="form-adj">
      <div class="form-group"><label>Barang</label>
        <select name="barang_id" required>${brg.items.map((b) => `<option value="${b.id}">${escapeHtml(b.nama_barang)} (Stok: ${b.stok} ${b.satuan})</option>`).join("")}</select>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Jenis Mutasi</label>
          <select name="jenis_mutasi"><option value="masuk">Stok Masuk (+)</option><option value="keluar">Stok Keluar (-)</option></select>
        </div>
        <div class="form-group"><label>Jumlah</label><input type="number" step="0.01" min="0.01" name="jumlah" required /></div>
      </div>
      <div class="form-group"><label>Alasan / Keterangan</label><input name="keterangan" required placeholder="Contoh: Hasil opname gudang..." /></div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Mutasi</button>
    </form>
  `);
  document.getElementById("form-adj").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch("/api/persediaan/penyesuaian", {
        method: "POST",
        body: JSON.stringify({
          barang_id: Number(fd.get("barang_id")),
          jenis_mutasi: fd.get("jenis_mutasi"),
          jumlah: Number(fd.get("jumlah")),
          keterangan: fd.get("keterangan"),
        }),
      });
      showToast("Mutasi persediaan dicatat.");
      closeModal();
      loadModule("persediaan");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

// ==================== 6. BUDIDAYA & LAHAN ====================
async function renderBudidaya(area) {
  const [bdy, lhn] = await Promise.all([apiFetch("/api/budidaya"), apiFetch("/api/lahan")]);
  const canEdit = ["admin", "petani"].includes(currentUser.role);
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="card-title">Data Lahan Tembakau</div>
        ${canEdit ? `<button class="btn btn-outline btn-sm" onclick="openLahanModal()">+ Tambah Lahan</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Nama Lahan</th><th>Petani</th><th>Lokasi</th><th>Luas (Ha)</th><th>Status</th></tr></thead>
          <tbody>
            ${lhn.items.map((l) => `
              <tr>
                <td><code>${escapeHtml(l.kode_lahan)}</code></td>
                <td>${escapeHtml(l.nama_lahan)}</td>
                <td>${escapeHtml(l.nama_petani)}</td>
                <td>${escapeHtml(l.lokasi_desa)}, Kec. ${escapeHtml(l.kecamatan)}</td>
                <td>${formatAngka(l.luas_ha)}</td>
                <td><span class="badge badge-blue">${escapeHtml(l.status_lahan)}</span></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="card-title">Log Aktivitas Budidaya (Penanaman, Pemupukan, Perawatan)</div>
        ${canEdit ? `<button class="btn btn-primary btn-sm" onclick="openBudidayaModal()">+ Catat Budidaya</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Petani / Lahan</th><th>Varietas</th><th>Fase</th><th>Tgl Aktivitas</th><th>Pemakaian Sarana</th><th>Biaya Ops.</th></tr></thead>
          <tbody>
            ${bdy.items.map((b) => `
              <tr>
                <td><code>${escapeHtml(b.kode_budidaya)}</code></td>
                <td><strong>${escapeHtml(b.nama_petani)}</strong><br><small>${escapeHtml(b.nama_lahan)}</small></td>
                <td>${escapeHtml(b.varietas)}</td>
                <td><span class="badge badge-green">${escapeHtml(b.fase)}</span></td>
                <td>${escapeHtml(b.tanggal_aktivitas)}</td>
                <td>${b.nama_barang ? `${escapeHtml(b.nama_barang)} (${formatAngka(b.jumlah_barang)} ${escapeHtml(b.satuan)})` : "-"}</td>
                <td>${formatRupiah(b.biaya_operasional)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

async function openLahanModal() {
  const ptn = await apiFetch("/api/petani");
  openModal("Tambah Lahan Tembakau", `
    <form id="form-lahan">
      <div class="form-grid">
        <div class="form-group"><label>Kode Lahan</label><input name="kode_lahan" required placeholder="LHN-006" /></div>
        <div class="form-group"><label>Petani Pemilik</label>
          <select name="petani_id" required>${ptn.items.map((p) => `<option value="${p.id}">${escapeHtml(p.nama)}</option>`).join("")}</select>
        </div>
      </div>
      <div class="form-group"><label>Nama Lahan / Blok</label><input name="nama_lahan" required placeholder="Blok Sawah Barat" /></div>
      <div class="form-grid">
        <div class="form-group"><label>Desa</label><input name="lokasi_desa" required /></div>
        <div class="form-group"><label>Kecamatan</label><input name="kecamatan" required value="Proppo" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Luas (Ha)</label><input type="number" step="0.01" min="0.05" name="luas_ha" required value="1.0" /></div>
        <div class="form-group"><label>Jenis Tanah</label><input name="jenis_tanah" required value="Mediteran" /></div>
      </div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Lahan</button>
    </form>
  `);
  document.getElementById("form-lahan").onsubmit = async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    payload.petani_id = Number(payload.petani_id);
    payload.luas_ha = Number(payload.luas_ha);
    try {
      await apiFetch("/api/lahan", { method: "POST", body: JSON.stringify(payload) });
      showToast("Lahan berhasil ditambahkan.");
      closeModal();
      loadModule("budidaya");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

async function openBudidayaModal() {
  const [lhn, brg] = await Promise.all([apiFetch("/api/lahan"), apiFetch("/api/barang")]);
  const sarana = brg.items.filter((b) => b.kategori !== "tembakau");
  openModal("Catat Aktivitas Budidaya", `
    <form id="form-budidaya">
      <div class="form-group"><label>Lahan (Otomatis pilih Petani)</label>
        <select id="bdy-lahan" name="lahan_id" required>
          ${lhn.items.map((l) => `<option value="${l.id}" data-petani="${l.petani_id}">${escapeHtml(l.nama_lahan)} — ${escapeHtml(l.nama_petani)}</option>`).join("")}
        </select>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Varietas Tembakau</label><input name="varietas" required value="Prancak 95" /></div>
        <div class="form-group"><label>Fase Budidaya</label>
          <select name="fase">
            <option value="penanaman">Penanaman</option>
            <option value="pemupukan">Pemupukan</option>
            <option value="perawatan">Perawatan</option>
            <option value="siap_panen">Siap Panen</option>
          </select>
        </div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Tanggal Tanam</label><input type="date" name="tanggal_tanam" required value="${new Date().toISOString().slice(0, 10)}" /></div>
        <div class="form-group"><label>Tanggal Aktivitas</label><input type="date" name="tanggal_aktivitas" required value="${new Date().toISOString().slice(0, 10)}" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Pakai Sarana (Kurangi Stok)</label>
          <select name="barang_id">
            <option value="">-- Tidak Pakai Barang --</option>
            ${sarana.map((b) => `<option value="${b.id}">${escapeHtml(b.nama_barang)} (Stok: ${b.stok} ${b.satuan})</option>`).join("")}
          </select>
        </div>
        <div class="form-group"><label>Jumlah Barang Dipakai</label><input type="number" step="0.01" min="0" name="jumlah_barang" value="0" /></div>
      </div>
      <div class="form-group"><label>Biaya Operasional Tunai (Rp)</label><input type="number" step="1000" min="0" name="biaya_operasional" value="0" /></div>
      <div class="form-group"><label>Catatan Perawatan</label><textarea name="catatan_perawatan" rows="2"></textarea></div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Aktivitas Budidaya</button>
    </form>
  `);
  document.getElementById("form-budidaya").onsubmit = async (e) => {
    e.preventDefault();
    const sel = document.getElementById("bdy-lahan");
    const petaniId = Number(sel.options[sel.selectedIndex].getAttribute("data-petani"));
    const fd = new FormData(e.target);
    const brgId = fd.get("barang_id") ? Number(fd.get("barang_id")) : null;
    try {
      await apiFetch("/api/budidaya", {
        method: "POST",
        body: JSON.stringify({
          lahan_id: Number(fd.get("lahan_id")),
          petani_id: petaniId,
          varietas: fd.get("varietas"),
          tanggal_tanam: fd.get("tanggal_tanam"),
          fase: fd.get("fase"),
          tanggal_aktivitas: fd.get("tanggal_aktivitas"),
          barang_id: brgId,
          jumlah_barang: Number(fd.get("jumlah_barang") || 0),
          biaya_operasional: Number(fd.get("biaya_operasional") || 0),
          catatan_perawatan: fd.get("catatan_perawatan"),
        }),
      });
      showToast("Aktivitas budidaya dicatat & stok/keuangan terintegrasi.");
      closeModal();
      loadModule("budidaya");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

// ==================== 7. PRODUKSI ====================
async function renderProduksi(area) {
  const res = await apiFetch("/api/produksi");
  const canEdit = ["admin", "petani"].includes(currentUser.role);
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="card-title">Catatan Hasil Panen &amp; Produksi Tembakau</div>
        ${canEdit ? `<button class="btn btn-primary btn-sm" onclick="openProduksiModal()">+ Catat Hasil Panen</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Tgl Panen</th><th>Petani</th><th>Lokasi Lahan</th><th>Varietas</th><th>Kualitas</th><th>Hasil (kg)</th><th>Kadar Air</th></tr></thead>
          <tbody>
            ${res.items.map((p) => `
              <tr>
                <td><code>${escapeHtml(p.kode_produksi)}</code></td>
                <td>${escapeHtml(p.tanggal_panen)}</td>
                <td>${escapeHtml(p.nama_petani)}</td>
                <td>${escapeHtml(p.lokasi_lahan)}</td>
                <td>${escapeHtml(p.varietas)}</td>
                <td><span class="badge badge-blue">${escapeHtml(p.kualitas)}</span></td>
                <td><strong>${formatAngka(p.jumlah_kg)} kg</strong></td>
                <td>${formatAngka(p.kadar_air_persen)}%</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

async function openProduksiModal() {
  const [bdy, brg] = await Promise.all([apiFetch("/api/budidaya"), apiFetch("/api/barang?kategori=tembakau")]);
  openModal("Catat Hasil Panen Tembakau", `
    <form id="form-produksi">
      <div class="form-group"><label>Sumber Budidaya / Lahan</label>
        <select name="budidaya_id" required>
          ${bdy.items.map((b) => `<option value="${b.id}">${escapeHtml(b.kode_budidaya)} — ${escapeHtml(b.nama_lahan)} (${escapeHtml(b.nama_petani)})</option>`).join("")}
        </select>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Produk Persediaan Tembakau</label>
          <select name="barang_tembakau_id" required>
            ${brg.items.map((t) => `<option value="${t.id}">${escapeHtml(t.nama_barang)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group"><label>Kualitas Daun</label>
          <select name="kualitas">
            <option value="Grade A - Daun Atas">Grade A - Daun Atas</option>
            <option value="Grade B - Daun Tengah">Grade B - Daun Tengah</option>
            <option value="Grade C - Daun Bawah">Grade C - Daun Bawah</option>
          </select>
        </div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Tanggal Panen</label><input type="date" name="tanggal_panen" required value="${new Date().toISOString().slice(0, 10)}" /></div>
        <div class="form-group"><label>Jumlah Panen (kg)</label><input type="number" step="0.1" min="1" name="jumlah_kg" required value="150" /></div>
      </div>
      <div class="form-group"><label>Kadar Air (%)</label><input type="number" step="0.1" min="5" max="40" name="kadar_air_persen" required value="14" /></div>
      <div class="form-group"><label>Catatan</label><input name="catatan" placeholder="Catatan kualitas panen..." /></div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Produksi &amp; Tambah Stok Tembakau</button>
    </form>
  `);
  document.getElementById("form-produksi").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const res = await apiFetch("/api/produksi", {
        method: "POST",
        body: JSON.stringify({
          budidaya_id: Number(fd.get("budidaya_id")),
          barang_tembakau_id: Number(fd.get("barang_tembakau_id")),
          tanggal_panen: fd.get("tanggal_panen"),
          jumlah_kg: Number(fd.get("jumlah_kg")),
          kualitas: fd.get("kualitas"),
          kadar_air_persen: Number(fd.get("kadar_air_persen")),
          catatan: fd.get("catatan"),
        }),
      });
      showToast(res.message);
      closeModal();
      loadModule("produksi");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

// ==================== 8. PENJUALAN ====================
async function renderPenjualan(area) {
  const [pjl, plg] = await Promise.all([apiFetch("/api/penjualan"), apiFetch("/api/pelanggan")]);
  const isAdmin = currentUser.role === "admin";
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="card-title">Transaksi Penjualan Tembakau</div>
        <div class="toolbar">
          ${isAdmin ? `<button class="btn btn-outline btn-sm" onclick="openPelangganModal()">+ Tambah Pelanggan</button>
          <button class="btn btn-primary btn-sm" onclick="openPenjualanModal()">+ Catat Penjualan</button>` : ""}
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Tanggal</th><th>Pelanggan</th><th>Item Tembakau</th><th>Total (kg)</th><th>Total Harga</th><th>Pembayaran</th></tr></thead>
          <tbody>
            ${pjl.items.map((p) => `
              <tr>
                <td><code>${escapeHtml(p.kode_penjualan)}</code></td>
                <td>${escapeHtml(p.tanggal_penjualan)}</td>
                <td>${escapeHtml(p.nama_pelanggan)}</td>
                <td>${p.items.map((i) => `${escapeHtml(i.nama_barang)} (${formatAngka(i.jumlah_kg)} kg)`).join("<br>")}</td>
                <td>${formatAngka(p.total_jumlah_kg)} kg</td>
                <td><strong>${formatRupiah(p.total_harga)}</strong></td>
                <td><span class="badge badge-green">${escapeHtml(p.metode_pembayaran)} (${escapeHtml(p.status_pembayaran)})</span></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><div class="card-title">Daftar Pelanggan / Pembeli Tembakau</div></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Nama Pelanggan</th><th>Jenis</th><th>Kontak</th><th>No. HP</th><th>Kota</th></tr></thead>
          <tbody>
            ${plg.items.map((c) => `
              <tr>
                <td><code>${escapeHtml(c.kode_pelanggan)}</code></td>
                <td>${escapeHtml(c.nama_pelanggan)}</td>
                <td>${escapeHtml(c.jenis)}</td>
                <td>${escapeHtml(c.kontak_person)}</td>
                <td>${escapeHtml(c.no_hp)}</td>
                <td>${escapeHtml(c.kota)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function openPelangganModal() {
  openModal("Tambah Pelanggan Baru", `
    <form id="form-pelanggan">
      <div class="form-grid">
        <div class="form-group"><label>Kode Pelanggan</label><input name="kode_pelanggan" required placeholder="PLG-004" /></div>
        <div class="form-group"><label>Jenis</label>
          <select name="jenis">
            <option value="pabrik_rokok">Pabrik Rokok</option>
            <option value="pedagang_besar">Pedagang Besar</option>
            <option value="pengepul">Pengepul</option>
            <option value="ekspor">Ekspor</option>
          </select>
        </div>
      </div>
      <div class="form-group"><label>Nama Pelanggan / Perusahaan</label><input name="nama_pelanggan" required /></div>
      <div class="form-grid">
        <div class="form-group"><label>Kontak Person</label><input name="kontak_person" required /></div>
        <div class="form-group"><label>No. HP</label><input name="no_hp" required /></div>
      </div>
      <div class="form-group"><label>Kota</label><input name="kota" required value="Pamekasan" /></div>
      <div class="form-group"><label>Alamat</label><textarea name="alamat" rows="2" required></textarea></div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Pelanggan</button>
    </form>
  `);
  document.getElementById("form-pelanggan").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/pelanggan", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
      showToast("Pelanggan ditambahkan.");
      closeModal();
      loadModule("penjualan");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

async function openPenjualanModal() {
  const [plg, brg] = await Promise.all([apiFetch("/api/pelanggan"), apiFetch("/api/barang?kategori=tembakau")]);
  openModal("Catat Penjualan Tembakau", `
    <form id="form-penjualan">
      <div class="form-grid">
        <div class="form-group"><label>Pelanggan</label>
          <select name="pelanggan_id" required>${plg.items.map((c) => `<option value="${c.id}">${escapeHtml(c.nama_pelanggan)}</option>`).join("")}</select>
        </div>
        <div class="form-group"><label>Tanggal Penjualan</label><input type="date" name="tanggal_penjualan" required value="${new Date().toISOString().slice(0, 10)}" /></div>
      </div>
      <div class="form-group"><label>Produk Tembakau</label>
        <select name="barang_id" required>
          ${brg.items.map((t) => `<option value="${t.id}">${escapeHtml(t.nama_barang)} (Stok: ${t.stok} kg | Harga Ref: Rp ${t.harga_satuan})</option>`).join("")}
        </select>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Jumlah Dijual (kg)</label><input type="number" step="0.1" min="1" name="jumlah_kg" required value="50" /></div>
        <div class="form-group"><label>Harga per kg (Rp)</label><input type="number" step="500" min="1000" name="harga_per_kg" required value="${brg.items[0]?.harga_satuan || 75000}" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Metode Pembayaran</label>
          <select name="metode_pembayaran"><option value="transfer">Transfer Bank</option><option value="tunai">Tunai</option><option value="tempo">Tempo</option></select>
        </div>
        <div class="form-group"><label>Status Pembayaran</label>
          <select name="status_pembayaran"><option value="lunas">Lunas (Otomatis Masuk Kas)</option><option value="belum_lunas">Belum Lunas</option></select>
        </div>
      </div>
      <div class="form-group"><label>Catatan</label><input name="catatan" /></div>
      <button type="submit" class="btn btn-primary btn-block">Selesaikan Penjualan</button>
    </form>
  `);
  document.getElementById("form-penjualan").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch("/api/penjualan", {
        method: "POST",
        body: JSON.stringify({
          pelanggan_id: Number(fd.get("pelanggan_id")),
          tanggal_penjualan: fd.get("tanggal_penjualan"),
          metode_pembayaran: fd.get("metode_pembayaran"),
          status_pembayaran: fd.get("status_pembayaran"),
          status_transaksi: "selesai",
          catatan: fd.get("catatan"),
          items: [{
            barang_id: Number(fd.get("barang_id")),
            jumlah_kg: Number(fd.get("jumlah_kg")),
            harga_per_kg: Number(fd.get("harga_per_kg")),
          }],
        }),
      });
      showToast("Penjualan selesai! Stok tembakau berkurang & kas tercatat.");
      closeModal();
      loadModule("penjualan");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

// ==================== 9. KEUANGAN ====================
async function renderKeuangan(area) {
  const res = await apiFetch("/api/keuangan");
  const rk = res.ringkasan;
  const isAdmin = currentUser.role === "admin";
  area.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Total Pemasukan</div><div class="kpi-value" style="color:var(--primary)">${formatRupiah(rk.total_pemasukan)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Total Pengeluaran</div><div class="kpi-value" style="color:var(--danger)">${formatRupiah(rk.total_pengeluaran)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Saldo Bersih Poktan</div><div class="kpi-value">${formatRupiah(rk.saldo_bersih)}</div></div>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="card-title">Buku Kas &amp; Transaksi Keuangan Terintegrasi</div>
        ${isAdmin ? `<button class="btn btn-primary btn-sm" onclick="openKeuanganModal()">+ Catat Transaksi</button>` : ""}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Kode</th><th>Tanggal</th><th>Jenis</th><th>Kategori</th><th>Ref. Modul</th><th>Jumlah</th><th>Keterangan</th></tr></thead>
          <tbody>
            ${res.items.map((k) => `
              <tr>
                <td><code>${escapeHtml(k.kode_transaksi)}</code></td>
                <td>${escapeHtml(k.tanggal)}</td>
                <td><span class="badge ${k.jenis === "pemasukan" ? "badge-green" : "badge-red"}">${escapeHtml(k.jenis)}</span></td>
                <td>${escapeHtml(k.kategori)}</td>
                <td><code>${escapeHtml(k.referensi_kode || "-")}</code></td>
                <td><strong>${formatRupiah(k.jumlah)}</strong></td>
                <td>${escapeHtml(k.keterangan)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function openKeuanganModal() {
  openModal("Catat Transaksi Keuangan", `
    <form id="form-keuangan">
      <div class="form-grid">
        <div class="form-group"><label>Tanggal</label><input type="date" name="tanggal" required value="${new Date().toISOString().slice(0, 10)}" /></div>
        <div class="form-group"><label>Jenis</label>
          <select name="jenis"><option value="pemasukan">Pemasukan</option><option value="pengeluaran">Pengeluaran</option></select>
        </div>
      </div>
      <div class="form-grid">
        <div class="form-group"><label>Kategori</label>
          <select name="kategori">
            <option value="biaya_operasional">Biaya Operasional</option>
            <option value="iuran_anggota">Iuran Anggota</option>
            <option value="lainnya">Lainnya</option>
          </select>
        </div>
        <div class="form-group"><label>Jumlah (Rp)</label><input type="number" min="1000" step="1000" name="jumlah" required /></div>
      </div>
      <div class="form-group"><label>Keterangan</label><textarea name="keterangan" rows="2" required></textarea></div>
      <button type="submit" class="btn btn-primary btn-block">Simpan Transaksi</button>
    </form>
  `);
  document.getElementById("form-keuangan").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch("/api/keuangan", {
        method: "POST",
        body: JSON.stringify({
          tanggal: fd.get("tanggal"),
          jenis: fd.get("jenis"),
          kategori: fd.get("kategori"),
          jumlah: Number(fd.get("jumlah")),
          keterangan: fd.get("keterangan"),
        }),
      });
      showToast("Transaksi keuangan dicatat.");
      closeModal();
      loadModule("keuangan");
    } catch (err) {
      showToast(err.message, "error");
    }
  };
}

// ==================== 10. LAPORAN ====================
async function renderLaporan(area, jenis = "penjualan") {
  const res = await apiFetch(`/api/laporan/${jenis}`);
  const cols = res.rows.length ? Object.keys(res.rows[0]) : [];
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="card-title">${escapeHtml(res.judul)}</div>
        <div class="toolbar">
          <select id="pilih-laporan" onchange="renderLaporan(document.getElementById('content-area'), this.value)">
            ${[
              ["pengadaan", "Laporan Pengadaan"],
              ["persediaan", "Laporan Persediaan"],
              ["budidaya", "Laporan Budidaya"],
              ["produksi", "Laporan Produksi"],
              ["penjualan", "Laporan Penjualan"],
              ["keuangan", "Laporan Keuangan"],
            ].map(([val, lbl]) => `<option value="${val}" ${jenis === val ? "selected" : ""}>${lbl}</option>`).join("")}
          </select>
          <button class="btn btn-outline btn-sm" onclick="window.print()">Cetak</button>
        </div>
      </div>
      <div class="table-wrap">
        ${res.rows.length ? `
          <table>
            <thead><tr>${cols.map((c) => `<th>${escapeHtml(c)}</th>`).join("")}</tr></thead>
            <tbody>
              ${res.rows.map((r) => `<tr>${cols.map((c) => `<td>${escapeHtml(r[c])}</td>`).join("")}</tr>`).join("")}
            </tbody>
          </table>
        ` : `<p>Belum ada data untuk laporan ini.</p>`}
      </div>
    </div>
  `;
}

// ==================== 11. AUDIT & BACKUP ====================
async function renderKeamanan(area) {
  const isAdmin = currentUser.role === "admin";
  const [audit, backups] = await Promise.all([
    apiFetch("/api/audit-log"),
    isAdmin ? apiFetch("/api/backup/list") : Promise.resolve({ files: [] }),
  ]);

  area.innerHTML = `
    ${isAdmin ? `
      <div class="card">
        <div class="card-header">
          <div class="card-title">Backup Database (materp_db)</div>
          <button class="btn btn-primary btn-sm" onclick="buatBackup()">+ Buat Backup Sekarang</button>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Nama File Backup</th><th>Aksi</th></tr></thead>
            <tbody>
              ${backups.files.length ? backups.files.map((f) => `
                <tr><td><code>${escapeHtml(f)}</code></td><td><button type="button" class="btn btn-outline btn-sm" onclick="downloadBackupFile('${escapeHtml(f)}')">Unduh JSON</button></td></tr>
              `).join("") : `<tr><td colspan="2">Belum ada file backup. Klik "Buat Backup Sekarang".</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    ` : ""}

    <div class="card">
      <div class="card-header"><div class="card-title">Riwayat Transaksi &amp; Audit Keamanan</div></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Waktu</th><th>Pengguna</th><th>Peran</th><th>Aksi</th><th>Modul</th><th>Ref</th><th>Detail</th></tr></thead>
          <tbody>
            ${audit.items.map((a) => `
              <tr>
                <td>${escapeHtml(a.dibuat_pada)}</td>
                <td>${escapeHtml(a.username)}</td>
                <td><span class="badge badge-blue">${escapeHtml(a.role)}</span></td>
                <td><strong>${escapeHtml(a.aksi)}</strong></td>
                <td>${escapeHtml(a.modul)}</td>
                <td><code>${escapeHtml(a.referensi_kode || "-")}</code></td>
                <td>${escapeHtml(a.detail)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

async function buatBackup() {
  try {
    const res = await apiFetch("/api/backup", { method: "POST" });
    showToast(res.message);
    loadModule("keamanan");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function downloadBackupFile(filename) {
  try {
    const res = await fetch(`/api/backup/download/${encodeURIComponent(filename)}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) throw new Error("Gagal mengunduh file backup.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==================== BOOTSTRAP ====================
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("modal-close").onclick = closeModal;
  document.getElementById("btn-open-sidebar").onclick = () => document.getElementById("sidebar").classList.add("open");
  document.getElementById("btn-close-sidebar").onclick = () => document.getElementById("sidebar").classList.remove("open");

  document.querySelectorAll("#sidebar-nav .nav-item").forEach((btn) => {
    btn.onclick = () => loadModule(btn.getAttribute("data-module"));
  });

  document.getElementById("btn-logout").onclick = () => {
    clearSession();
    window.location.reload();
  };

  document.getElementById("login-form").onsubmit = async (e) => {
    e.preventDefault();
    const errBox = document.getElementById("login-error");
    errBox.classList.add("hidden");
    try {
      const res = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          username: document.getElementById("login-username").value.trim(),
          password: document.getElementById("login-password").value,
        }),
      });
      setSession(res.access_token, res.user);
      currentUser = res.user;
      initAppShell();
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    }
  };

  const saved = getSessionUser();
  if (saved && getToken()) {
    currentUser = saved;
    initAppShell();
  }
});
