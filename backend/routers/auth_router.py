from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from ..db import get_db_read, get_db_tx
from ..security import (
    catat_audit,
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Autentikasi"])


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=3, max_length=128)


class RegisterUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    nama_lengkap: str = Field(..., min_length=2, max_length=120)
    role: str = Field(..., pattern="^(admin|ketua|petani)$")
    petani_id: Optional[int] = None


@router.post("/login")
def login(body: LoginRequest, request: Request):
    with get_db_tx() as (_, cur):
        cur.execute(
            "SELECT id, username, password_hash, nama_lengkap, role, petani_id, aktif FROM users WHERE username = %s",
            (body.username.strip(),),
        )
        user = cur.fetchone()
        if not user or not verify_password(body.password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Username atau kata sandi salah.",
            )
        if not user["aktif"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Akun dinonaktifkan oleh administrator.",
            )
        token = create_access_token(user)
        catat_audit(cur, user, "LOGIN", "autentikasi", user["username"], "Login berhasil", request)
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "nama_lengkap": user["nama_lengkap"],
                "role": user["role"],
                "petani_id": user["petani_id"],
            },
        }


@router.get("/me")
def get_me(user: dict = Depends(get_current_user)):
    return {"user": user}


@router.get("/users")
def list_users(user: dict = Depends(require_roles("admin"))):
    with get_db_read() as (_, cur):
        cur.execute(
            """
            SELECT u.id, u.username, u.nama_lengkap, u.role, u.petani_id, u.aktif, u.dibuat_pada,
                   p.nama AS nama_petani
            FROM users u
            LEFT JOIN petani p ON p.id = u.petani_id
            ORDER BY u.id ASC
            """
        )
        return {"items": cur.fetchall()}


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    body: RegisterUserRequest,
    request: Request,
    admin: dict = Depends(require_roles("admin")),
):
    with get_db_tx() as (_, cur):
        cur.execute("SELECT id FROM users WHERE username = %s", (body.username.strip(),))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username sudah digunakan.")
        if body.petani_id is not None:
            cur.execute("SELECT id FROM petani WHERE id = %s", (body.petani_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Data petani tidak ditemukan.")
        pwd_hash = hash_password(body.password)
        cur.execute(
            """
            INSERT INTO users (username, password_hash, nama_lengkap, role, petani_id, aktif)
            VALUES (%s, %s, %s, %s, %s, 1)
            """,
            (body.username.strip(), pwd_hash, body.nama_lengkap.strip(), body.role, body.petani_id),
        )
        new_id = cur.lastrowid
        catat_audit(cur, admin, "CREATE_USER", "autentikasi", body.username, f"Role: {body.role}", request)
        return {"id": new_id, "message": "Pengguna berhasil dibuat."}
