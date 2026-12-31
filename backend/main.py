from contextlib import asynccontextmanager
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .config import APP_DIR, DB_NAME
from .db import get_db_read
from .routers import auth_router, laporan_router, master_router, transaksi_router
from .seed import init_schema_and_seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_schema_and_seed(reset=False)
    yield


app = FastAPI(
    title="MATERP - Madura Tobacco Enterprise Resource Planning",
    description="Sistem ERP Terintegrasi Kelompok Tani Tembakau Kabupaten Pamekasan, Madura",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(master_router.router)
app.include_router(transaksi_router.router)
app.include_router(laporan_router.router)


@app.get("/api/health")
def health_check():
    with get_db_read() as (_, cur):
        cur.execute("SELECT 1 AS ok")
        row = cur.fetchone()
    return {"status": "ok", "database": DB_NAME, "db_check": row["ok"] == 1}


FRONTEND_DIR = os.path.join(APP_DIR, "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
