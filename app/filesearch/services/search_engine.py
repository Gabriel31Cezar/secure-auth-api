from datetime import datetime
from typing import Any, Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.filesearch.models import IndexedImage


def _normalize_date_param(value: Optional[str | datetime]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return value.strip()


class ImageSearchEngine:
    def __init__(self, db: Session):
        self.db = db

    def search(
        self,
        query: Optional[str] = None,
        query_text: Optional[str] = None,
        camera: Optional[str] = None,
        camera_make: Optional[str] = None,
        camera_model: Optional[str] = None,
        date_from: Optional[str | datetime] = None,
        date_to: Optional[str | datetime] = None,
        start_date: Optional[str | datetime] = None,
        end_date: Optional[str | datetime] = None,
        has_gps: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[IndexedImage]:
        q = self.db.query(IndexedImage)

        effective_query = query or query_text
        if effective_query:
            pattern = f"%{effective_query.strip()}%"
            q = q.filter(
                or_(
                    IndexedImage.file_name.ilike(pattern),
                    IndexedImage.file_path.ilike(pattern),
                    IndexedImage.camera_make.ilike(pattern),
                    IndexedImage.camera_model.ilike(pattern),
                )
            )

        effective_camera = camera or camera_make
        if effective_camera:
            cam_pattern = f"%{effective_camera.strip()}%"
            q = q.filter(
                or_(
                    IndexedImage.camera_make.ilike(cam_pattern),
                    IndexedImage.camera_model.ilike(cam_pattern),
                )
            )

        if camera_model:
            model_pattern = f"%{camera_model.strip()}%"
            q = q.filter(IndexedImage.camera_model.ilike(model_pattern))

        effective_from = _normalize_date_param(date_from or start_date)
        effective_to = _normalize_date_param(date_to or end_date)

        if effective_from:
            q = q.filter(IndexedImage.date_taken >= effective_from)

        if effective_to:
            q = q.filter(IndexedImage.date_taken <= effective_to)

        if has_gps is not None:
            if has_gps:
                q = q.filter(
                    IndexedImage.latitude.isnot(None),
                    IndexedImage.longitude.isnot(None),
                )
            else:
                q = q.filter(
                    or_(
                        IndexedImage.latitude.is_(None),
                        IndexedImage.longitude.is_(None),
                    )
                )

        return (
            q.order_by(
                IndexedImage.date_taken.desc().nullslast(),
                IndexedImage.indexed_at.desc(),
                IndexedImage.id.desc(),
            )
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_stats(self) -> dict[str, Any]:
        total_images = self.db.query(func.count(IndexedImage.id)).scalar() or 0
        total_bytes = self.db.query(func.coalesce(func.sum(IndexedImage.file_size), 0)).scalar() or 0
        total_size_mb = round(float(total_bytes) / (1024 * 1024), 2)

        camera_rows = (
            self.db.query(
                func.coalesce(IndexedImage.camera_make, "Desconhecida").label("make"),
                func.count(IndexedImage.id).label("total"),
            )
            .group_by("make")
            .order_by(func.count(IndexedImage.id).desc())
            .all()
        )
        cameras = {str(row[0]): int(row[1]) for row in camera_rows}

        dup_subquery = (
            self.db.query(
                IndexedImage.sha256,
                func.count(IndexedImage.id).label("cnt"),
            )
            .group_by(IndexedImage.sha256)
            .having(func.count(IndexedImage.id) > 1)
            .subquery()
        )
        duplicate_groups = self.db.query(func.count(dup_subquery.c.sha256)).scalar() or 0
        duplicate_files = (
            self.db.query(func.coalesce(func.sum(dup_subquery.c.cnt - 1), 0)).scalar() or 0
        )

        return {
            "total_images": int(total_images),
            "total_size_mb": total_size_mb,
            "cameras": cameras,
            "duplicate_groups": int(duplicate_groups),
            "duplicate_files": int(duplicate_files),
        }

    def get_duplicates(self) -> list[dict[str, Any]]:
        dup_hashes = (
            self.db.query(IndexedImage.sha256, func.count(IndexedImage.id).label("cnt"))
            .group_by(IndexedImage.sha256)
            .having(func.count(IndexedImage.id) > 1)
            .all()
        )

        groups: list[dict[str, Any]] = []
        for row in dup_hashes:
            sha_value = str(row[0])
            files = (
                self.db.query(IndexedImage)
                .filter(IndexedImage.sha256 == sha_value)
                .order_by(IndexedImage.id.asc())
                .all()
            )
            groups.append(
                {
                    "sha256": sha_value,
                    "count": len(files),
                    "files": [
                        {
                            "id": f.id,
                            "file_name": f.file_name,
                            "file_path": f.file_path,
                            "file_size": f.file_size,
                        }
                        for f in files
                    ],
                }
            )
        return groups


# Alias de retrocompatibilidade para os testes unitários anteriores
SearchEngine = ImageSearchEngine