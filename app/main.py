import base64
import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:
    from deepface import DeepFace
except ImportError:
    DeepFace = None

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
TEMPLATES_DIR = BASE_DIR / "templates"
DATA_DIR = PROJECT_DIR / "data"
USERS_DIR = DATA_DIR / "users"
TEMP_DIR = DATA_DIR / "temp"
USERS_FILE = DATA_DIR / "users.json"

USERS_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)
if not USERS_FILE.exists():
    USERS_FILE.write_text("{}", encoding="utf-8")

app = FastAPI(
    title="FaceGuard - Inicio de sesión con verificación facial",
    description="Proyecto educativo de visión por computadora con FastAPI y DeepFace.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=TEMPLATES_DIR), name="static")

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
SESSION_TTL_SECONDS = 10 * 60
MAX_FAILED_ATTEMPTS = 5
LOCK_SECONDS = 60

sessions: Dict[str, dict] = {}
failed_attempts: Dict[str, dict] = {}


class FaceRequest(BaseModel):
    username: str
    image: str


class TokenRequest(BaseModel):
    token: str


def load_users() -> dict:
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save_users(users: dict) -> None:
    USERS_FILE.write_text(json.dumps(users, indent=2, ensure_ascii=False), encoding="utf-8")


def normalize_username(username: str) -> str:
    username = username.strip()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(
            status_code=400,
            detail="El usuario debe tener entre 3 y 30 caracteres y usar solo letras, números, punto, guion o guion bajo.",
        )
    return username


def decode_base64_image(image_data: str, destination: Path) -> None:
    try:
        payload = image_data.split(",", 1)[1] if "," in image_data else image_data
        raw = base64.b64decode(payload, validate=True)
        if len(raw) < 100:
            raise ValueError("Imagen vacía o demasiado pequeña")
        destination.write_bytes(raw)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="La imagen enviada no es válida.") from exc


def ensure_deepface_available() -> None:
    if DeepFace is None:
        raise HTTPException(
            status_code=503,
            detail="DeepFace no está instalado. Ejecuta pip install -r requirements.txt.",
        )


def ensure_single_face(image_path: Path) -> None:
    ensure_deepface_available()
    try:
        faces = DeepFace.extract_faces(
            img_path=str(image_path),
            detector_backend="opencv",
            enforce_detection=True,
            align=True,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="No se detectó un rostro claramente. Usa buena iluminación y mira de frente a la cámara.",
        ) from exc

    if len(faces) != 1:
        raise HTTPException(
            status_code=422,
            detail="Debe aparecer exactamente un rostro en la imagen.",
        )


def check_lock(username: str) -> None:
    state = failed_attempts.get(username)
    if not state:
        return
    locked_until = state.get("locked_until", 0)
    if locked_until > time.time():
        remaining = int(locked_until - time.time()) + 1
        raise HTTPException(
            status_code=429,
            detail=f"Demasiados intentos fallidos. Intenta nuevamente en {remaining} segundos.",
        )
    if locked_until:
        failed_attempts.pop(username, None)


def register_failure(username: str) -> None:
    state = failed_attempts.setdefault(username, {"count": 0, "locked_until": 0})
    state["count"] += 1
    if state["count"] >= MAX_FAILED_ATTEMPTS:
        state["locked_until"] = time.time() + LOCK_SECONDS


def clear_failures(username: str) -> None:
    failed_attempts.pop(username, None)


def create_session(username: str) -> str:
    token = secrets.token_urlsafe(32)
    sessions[token] = {
        "username": username,
        "expires_at": time.time() + SESSION_TTL_SECONDS,
    }
    return token


def validate_session(token: str) -> dict:
    session = sessions.get(token)
    if not session:
        raise HTTPException(status_code=401, detail="Sesión inválida.")
    if session["expires_at"] < time.time():
        sessions.pop(token, None)
        raise HTTPException(status_code=401, detail="La sesión expiró. Vuelve a verificar tu rostro.")
    return session


@app.get("/", response_class=HTMLResponse)
async def home() -> HTMLResponse:
    index_path = TEMPLATES_DIR / "index.html"
    if not index_path.exists():
        return HTMLResponse("<h1>Frontend no encontrado</h1>", status_code=404)
    return HTMLResponse(index_path.read_text(encoding="utf-8"))


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "deepface_available": DeepFace is not None,
        "registered_users": len(load_users()),
    }


@app.post("/api/register")
async def register_face(payload: FaceRequest) -> dict:
    username = normalize_username(payload.username)
    ensure_deepface_available()

    users = load_users()
    if username in users:
        raise HTTPException(status_code=409, detail="Ese usuario ya está registrado.")

    temp_path = TEMP_DIR / f"register_{secrets.token_hex(8)}.jpg"
    final_path = USERS_DIR / f"{username}.jpg"

    try:
        decode_base64_image(payload.image, temp_path)
        ensure_single_face(temp_path)
        temp_path.replace(final_path)

        users[username] = {
            "image": final_path.name,
            "registered_at": int(time.time()),
        }
        save_users(users)
    finally:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)

    return {
        "success": True,
        "message": "Rostro registrado correctamente. Ya puedes iniciar sesión.",
        "username": username,
    }


@app.post("/api/login")
async def facial_login(payload: FaceRequest, request: Request) -> dict:
    username = normalize_username(payload.username)
    check_lock(username)
    ensure_deepface_available()

    users = load_users()
    user = users.get(username)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no registrado.")

    reference_path = USERS_DIR / user["image"]
    if not reference_path.exists():
        raise HTTPException(status_code=500, detail="No se encontró la imagen facial registrada.")

    temp_path = TEMP_DIR / f"login_{secrets.token_hex(8)}.jpg"
    try:
        decode_base64_image(payload.image, temp_path)
        ensure_single_face(temp_path)

        try:
            result = DeepFace.verify(
                img1_path=str(reference_path),
                img2_path=str(temp_path),
                model_name="Facenet512",
                detector_backend="opencv",
                distance_metric="cosine",
                enforce_detection=True,
                align=True,
            )
        except Exception as exc:
            register_failure(username)
            raise HTTPException(
                status_code=422,
                detail="No fue posible comparar los rostros. Intenta de nuevo con mejor iluminación.",
            ) from exc

        if not bool(result.get("verified", False)):
            register_failure(username)
            raise HTTPException(status_code=401, detail="Rostro no reconocido. Acceso denegado.")

        clear_failures(username)
        token = create_session(username)

        return {
            "success": True,
            "message": "Identidad verificada. Acceso concedido.",
            "username": username,
            "token": token,
            "expires_in_seconds": SESSION_TTL_SECONDS,
            "verification": {
                "model": result.get("model", "Facenet512"),
                "distance": round(float(result.get("distance", 0.0)), 4),
                "threshold": round(float(result.get("threshold", 0.0)), 4),
            },
            "client": request.client.host if request.client else "unknown",
        }
    finally:
        temp_path.unlink(missing_ok=True)


@app.post("/api/protected")
async def protected_area(payload: TokenRequest) -> dict:
    session = validate_session(payload.token)
    return {
        "success": True,
        "username": session["username"],
        "message": "Contenido protegido desbloqueado mediante verificación facial.",
        "demo_data": [
            "Perfil privado disponible",
            "Historial de acceso protegido",
            "Sesión biométrica activa",
        ],
    }


@app.post("/api/logout")
async def logout(payload: TokenRequest) -> dict:
    sessions.pop(payload.token, None)
    return {"success": True, "message": "Sesión cerrada correctamente."}
