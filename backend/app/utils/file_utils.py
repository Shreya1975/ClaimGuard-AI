import os
import uuid
import re
from typing import Tuple

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/tiff",
    "image/bmp"
}

def sanitize_filename(filename: str) -> str:
    # Remove path traversal characters and keep safe characters
    base = os.path.basename(filename)
    clean = re.sub(r"[^a-zA-Z0-9_\.-]", "_", base)
    return clean

def validate_file_extension(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS

def generate_safe_filepath(upload_dir: str, original_filename: str) -> Tuple[str, str]:
    ext = os.path.splitext(original_filename)[1].lower()
    safe_name = f"{uuid.uuid4().hex}_{sanitize_filename(original_filename)}"
    os.makedirs(upload_dir, exist_ok=True)
    full_path = os.path.join(upload_dir, safe_name)
    return safe_name, full_path
