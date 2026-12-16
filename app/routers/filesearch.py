import io
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal, get_db
from app.filesearch.models import IndexedImage
from app.filesearch.services.indexer import ImageIndexer
from app.filesearch.services.search_engine import ImageSearchEngine
from app.models import User
from app.security import get_client_ip, get_current_user, log_audit_event, require_admin

router = APIRouter(prefix="/filesearch", tags=["Indexação & Busca EXIF"])


class ScanRequest(BaseModel):
    directory: str = "."


def _validate_sandbox_path(raw_path: str) -> Path:
    allowed_root = settings.resolved_allowed_scan_dir
    candidate = Path(raw_path).expanduser()
    if not candidate.is_absolute():
        candidate = (allowed_root / candidate).resolve()
    else:
        candidate = candidate.resolve()

    if not candidate.is_relative_to(allowed_root):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Acesso negado: diretório fora da sandbox permitida ({allowed_root}).",
        )
    return candidate


def _run_background_scan(directory: Path) -> None:
    db = SessionLocal()
    try:
        indexer = ImageIndexer(db)
        indexer.scan_directory(str(directory))
    finally:
        db.close()


@router.post("/scan", status_code=status.HTTP_202_ACCEPTED)
def trigger_directory_scan(
    request: Request,
    payload: ScanRequest,
    background_tasks: BackgroundTasks,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    target_dir = _validate_sandbox_path(payload.directory)
    if not target_dir.exists() or not target_dir.is_dir():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O diretório especificado não existe ou não é uma pasta válida.",
        )

    background_tasks.add_task(_run_background_scan, target_dir)

    log_audit_event(
        db=db,
        event_type="SCAN_EXECUTED",
        username=admin_user.username,
        ip_address=get_client_ip(request),
        details=f"Scan agendado em background para: {target_dir}",
    )

    return {
        "message": "Varredura de imagens iniciada em segundo plano.",
        "directory": str(target_dir),
    }


@router.get("/search")
def search_images(
    q: Optional[str] = Query(default=None, description="Texto no nome, caminho ou câmera"),
    camera: Optional[str] = Query(default=None, description="Fabricante ou modelo da câmera"),
    date_from: Optional[str] = Query(default=None, description="Data inicial EXIF (YYYY:MM:DD)"),
    date_to: Optional[str] = Query(default=None, description="Data final EXIF (YYYY:MM:DD)"),
    has_gps: Optional[bool] = Query(default=None, description="Filtrar apenas imagens com GPS"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    engine = ImageSearchEngine(db)
    results = engine.search(
        query=q,
        camera=camera,
        date_from=date_from,
        date_to=date_to,
        has_gps=has_gps,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "id": img.id,
            "file_name": img.file_name,
            "file_path": img.file_path,
            "sha256": img.sha256,
            "file_size": img.file_size,
            "width": img.width,
            "height": img.height,
            "camera_make": img.camera_make,
            "camera_model": img.camera_model,
            "date_taken": img.date_taken,
            "latitude": img.latitude,
            "longitude": img.longitude,
            "indexed_at": img.indexed_at.isoformat() if img.indexed_at else None,
        }
        for img in results
    ]


@router.get("/stats")
def get_filesearch_stats(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    engine = ImageSearchEngine(db)
    return engine.get_stats()


@router.get("/duplicates")
def get_duplicate_images(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    engine = ImageSearchEngine(db)
    return engine.get_duplicates()


@router.get("/thumbnail/{file_id}")
def get_image_thumbnail(
    file_id: int,
    size: int = Query(default=240, ge=64, le=800),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    record = db.query(IndexedImage).filter(IndexedImage.id == file_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Imagem indexada não encontrada.",
        )

    img_path = _validate_sandbox_path(str(record.file_path))
    if not img_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Arquivo físico da imagem não encontrado no disco.",
        )

    try:
        with Image.open(img_path) as img:
            rgb_img = img.convert("RGB")
            rgb_img.thumbnail((size, size))
            buf = io.BytesIO()
            rgb_img.save(buf, format="JPEG", quality=82)
            buf.seek(0)
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Não foi possível gerar miniatura para este arquivo.",
        )

    return StreamingResponse(buf, media_type="image/jpeg")