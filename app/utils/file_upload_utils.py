# app/utils/file_upload_utils.py
import os
import uuid
import shutil
from fastapi import UploadFile, HTTPException, status

# ── Config ────────────────────────────────────────────────────────
UPLOAD_DIR = "app/uploads"
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "text/csv",
    "image/png",
    "image/jpeg",
}

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt", ".csv", ".png", ".jpg", ".jpeg"}

# ── Ensure upload folders exist ───────────────────────────────────
def ensure_folder(folder: str) -> str:
    path = os.path.join(UPLOAD_DIR, folder)
    os.makedirs(path, exist_ok=True)
    return path

# ── Validate file ─────────────────────────────────────────────────
def validate_file(file: UploadFile) -> None:
    # Check extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed: {ALLOWED_EXTENSIONS}",
        )

    # Check MIME type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content type: {file.content_type}",
        )

# ── Save file to local storage ────────────────────────────────────
async def save_file(file: UploadFile, folder: str) -> dict:
    validate_file(file)

    # Read file content
    content = await file.read()

    # Check file size
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {MAX_FILE_SIZE_MB}MB",
        )

    # Generate unique filename
    ext = os.path.splitext(file.filename or "")[1].lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"

    # Save to disk
    folder_path = ensure_folder(folder)
    file_path = os.path.join(folder_path, unique_name)

    with open(file_path, "wb") as f:
        f.write(content)

    # Return metadata to store in DB
    storage_key = f"{folder}/{unique_name}"
    return {
        "attachment_name": file.filename,
        "attachment_url": f"/uploads/{storage_key}",
        "attachment_storage_key": storage_key,
        "attachment_mime_type": file.content_type,
        "attachment_size_bytes": len(content),
    }

# ── Delete file from local storage ───────────────────────────────
def delete_file(storage_key: str) -> None:
    file_path = os.path.join(UPLOAD_DIR, storage_key)
    if os.path.exists(file_path):
        os.remove(file_path)