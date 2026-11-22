from __future__ import annotations
import os
import secrets
from pathlib import Path
from dataclasses import dataclass
from PIL import Image

class UploadError(ValueError): pass

@dataclass
class SavedFile:
    original_name: str
    stored_name: str
    mime: str
    size: int

SIGNATURES = {
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
    "image/webp": b"RIFF",
    "application/pdf": b"%PDF-",
}

def save_upload(file, dest: Path, *, max_bytes: int) -> SavedFile:
    dest.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(16)
    ext = Path(file.filename).suffix.lower()
    allowed_ext = {
        ".png": ("image/png", "png"),
        ".jpg": ("image/jpeg", "jpg"),
        ".jpeg": ("image/jpeg", "jpg"),
        ".webp": ("image/webp", "webp"),
        ".pdf": ("application/pdf", "pdf"),
    }
    if ext not in allowed_ext:
        raise UploadError("tipo de archivo no permitido")
    expected_mime, output_ext = allowed_ext[ext]
    part = dest / (token + ".part")
    sig = file.file.read(16) if hasattr(file.file, "read") else b""
    file.file.seek(0)
    # basic validation
    if sig.startswith(b"\x89PNG"):
        mime = "image/png"
    elif sig.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif sig[:4] == b"RIFF" and b"WEBP" in sig[:12]:
        mime = "image/webp"
    elif sig.startswith(b"%PDF-"):
        mime = "application/pdf"
    else:
        raise UploadError("firma de archivo no coincide")
    if mime != expected_mime:
        raise UploadError("la extensión no coincide con el contenido")
    total = 0
    with open(part, "wb") as out:
        while True:
            chunk = file.file.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                out.close()
                part.unlink(missing_ok=True)
                raise UploadError("tamaño excedido")
            out.write(chunk)
    if mime != "application/pdf":
        try:
            with Image.open(part) as image:
                image.verify()
        except Exception as exc:
            part.unlink(missing_ok=True)
            raise UploadError("contenido de imagen no válido") from exc
    else:
        with open(part, "rb") as uploaded:
            uploaded.seek(0, os.SEEK_END)
            if uploaded.tell() < 8:
                uploaded.close()
                part.unlink(missing_ok=True)
                raise UploadError("contenido PDF no válido")
            uploaded.seek(-1024, os.SEEK_END)
            tail = uploaded.read()
        if b"%%EOF" not in tail:
            part.unlink(missing_ok=True)
            raise UploadError("contenido PDF no válido")
    stored = token + "." + output_ext
    part.rename(dest / stored)
    return SavedFile(original_name=file.filename, stored_name=stored, mime=mime, size=total)


def save_many(files, dest: Path, *, max_bytes: int, limit: int = 3) -> list[SavedFile]:
    saved: list[SavedFile] = []
    for file in files or []:
        if file is None or not getattr(file, "filename", ""):
            continue
        if len(saved) >= limit:
            raise UploadError(f"máximo {limit} adjuntos por mensaje")
        saved.append(save_upload(file, dest, max_bytes=max_bytes))
    return saved
