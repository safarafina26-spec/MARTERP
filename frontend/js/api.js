const API_BASE = "";

function getToken() {
  return localStorage.getItem("materp_token") || "";
}

function setSession(token, user) {
  localStorage.setItem("materp_token", token);
  localStorage.setItem("materp_user", JSON.stringify(user));
}

function clearSession() {
  localStorage.removeItem("materp_token");
  localStorage.removeItem("materp_user");
}

function getSessionUser() {
  try {
    return JSON.parse(localStorage.getItem("materp_user") || "null");
  } catch {
    return null;
  }
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && !path.includes("/auth/login")) {
      clearSession();
      window.location.reload();
    }
    throw new Error(data.detail || "Terjadi kesalahan pada server.");
  }
  return data;
}

function formatRupiah(val) {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(Number(val || 0));
}

function formatAngka(val) {
  return new Intl.NumberFormat("id-ID", { maximumFractionDigits: 2 }).format(Number(val || 0));
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
