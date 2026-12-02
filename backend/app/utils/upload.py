"""Pure PDF upload validation and safe disk storage helpers."""

import os
import re
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import pymupdf
from fastapi import UploadFile

from app.core.config import Settings
from app.core.errors import AppError

CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


@dataclass(frozen=True)
class StoredUpload:
    original_filename: str
    stored_path: Path
    file_size: int


def sanitize_filename(filename: str | None) -> str:
    base = Path(filename or "syllabus.pdf").name
    base = CONTROL_CHARS_RE.sub("", base).strip()
    if not base:
        base = "syllabus.pdf"
    return base[:255]


async def store_validated_pdf(upload: UploadFile | None, settings: Settings) -> StoredUpload:
    if upload is None:
        raise AppError(422, "FILE_REQUIRED", "Veuillez joindre un fichier PDF.")
    if upload.content_type != "application/pdf":
        raise AppError(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Le fichier doit être au format PDF.",
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    chunks: list[bytes] = []
    size = 0
    while True:
        chunk = await upload.read(1024 * 1024)
        if not chunk:
            break
        size += len(chunk)
        if size > max_bytes:
            raise AppError(
                413,
                "FILE_TOO_LARGE",
                f"Le fichier dépasse la taille maximale de {settings.MAX_UPLOAD_MB} Mo.",
            )
        chunks.append(chunk)
    content = b"".join(chunks)

    if not content.startswith(b"%PDF-"):
        raise AppError(
            400,
            "INVALID_PDF",
            "Le contenu fourni n’est pas un fichier PDF valide.",
        )

    try:
        document = pymupdf.open(stream=content, filetype="pdf")  # type: ignore[no-untyped-call]
        try:
            if document.needs_pass or document.is_encrypted:
                raise AppError(
                    400,
                    "INVALID_PDF",
                    "Le fichier PDF est chiffré ou protégé par mot de passe.",
                )
            page_count = document.page_count
            if page_count == 0:
                raise AppError(
                    400,
                    "INVALID_PDF",
                    "Le fichier PDF ne contient aucune page.",
                )
            if page_count > settings.MAX_PDF_PAGES:
                raise AppError(
                    422,
                    "TOO_MANY_PAGES",
                    f"Le PDF dépasse les {settings.MAX_PDF_PAGES} pages autorisées.",
                )
        finally:
            document.close()  # type: ignore[no-untyped-call]
    except AppError:
        raise
    except Exception as exc:
        raise AppError(
            400,
            "INVALID_PDF",
            "Le fichier PDF est corrompu ou illisible.",
        ) from exc

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    random_name = f"{uuid4()}.pdf"
    destination = upload_dir / random_name
    temporary = upload_dir / f".{random_name}.tmp"
    try:
        temporary.write_bytes(content)
        os.replace(temporary, destination)
    except OSError as exc:
        temporary.unlink(missing_ok=True)
        destination.unlink(missing_ok=True)
        raise AppError(
            500,
            "INTERNAL_ERROR",
            "Le fichier PDF n’a pas pu être enregistré.",
        ) from exc

    return StoredUpload(
        original_filename=sanitize_filename(upload.filename),
        stored_path=destination,
        file_size=size,
    )
