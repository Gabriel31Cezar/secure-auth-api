import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from PIL import ExifTags, Image, UnidentifiedImageError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.filesearch.models import IndexedImage

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tiff", ".tif", ".bmp", ".gif"}


def compute_sha256(file_path: Path | str) -> str:
    path = Path(file_path)
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _convert_gps_to_degrees(value: Any) -> Optional[float]:
    try:
        d = float(value[0])
        m = float(value[1])
        s = float(value[2])
        return round(d + (m / 60.0) + (s / 3600.0), 6)
    except (TypeError, ValueError, IndexError, ZeroDivisionError):
        return None


def extract_image_metadata(file_path: Path) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "width": None,
        "height": None,
        "camera_make": None,
        "camera_model": None,
        "date_taken": None,
        "latitude": None,
        "longitude": None,
    }

    try:
        with Image.open(file_path) as img:
            metadata["width"], metadata["height"] = img.size
            exif_raw = img.getexif()
            if not exif_raw:
                return metadata

            exif_data: dict[str, Any] = {}
            for tag_id, val in exif_raw.items():
                tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                exif_data[tag_name] = val

            make = exif_data.get("Make")
            model = exif_data.get("Model")
            date_taken = exif_data.get("DateTimeOriginal") or exif_data.get("DateTime")

            if isinstance(make, str):
                metadata["camera_make"] = make.strip("\x00 ").strip() or None
            if isinstance(model, str):
                metadata["camera_model"] = model.strip("\x00 ").strip() or None
            if isinstance(date_taken, str):
                metadata["date_taken"] = date_taken.strip("\x00 ").strip() or None

            gps_info_raw = exif_raw.get_ifd(0x8825) if hasattr(exif_raw, "get_ifd") else None
            if gps_info_raw:
                gps_data = {
                    ExifTags.GPSTAGS.get(k, str(k)): v for k, v in gps_info_raw.items()
                }
                lat = _convert_gps_to_degrees(gps_data.get("GPSLatitude"))
                lon = _convert_gps_to_degrees(gps_data.get("GPSLongitude"))
                lat_ref = gps_data.get("GPSLatitudeRef")
                lon_ref = gps_data.get("GPSLongitudeRef")

                if lat is not None:
                    metadata["latitude"] = -lat if lat_ref == "S" else lat
                if lon is not None:
                    metadata["longitude"] = -lon if lon_ref == "W" else lon
    except (UnidentifiedImageError, OSError):
        pass

    return metadata


class ImageIndexer:
    def __init__(self, db: Session):
        self.db = db

    def scan_directory(self, directory: str | Path) -> dict[str, Any]:
        root = Path(directory).expanduser().resolve()
        if not root.exists() or not root.is_dir():
            return {"indexed": 0, "updated": 0, "skipped": 0, "errors": 0, "directory": str(root)}

        indexed_count = 0
        updated_count = 0
        skipped_count = 0
        error_count = 0

        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            try:
                resolved_str = str(path.resolve())
                stat = path.stat()
                file_size = stat.st_size
                file_mtime = stat.st_mtime

                existing = (
                    self.db.query(IndexedImage)
                    .filter(IndexedImage.file_path == resolved_str)
                    .first()
                )

                if existing and existing.mtime == file_mtime and existing.file_size == file_size:
                    skipped_count += 1
                    continue

                sha256 = compute_sha256(path)
                meta = extract_image_metadata(path)

                if existing:
                    existing.file_name = path.name
                    existing.sha256 = sha256
                    existing.file_size = file_size
                    existing.mtime = file_mtime
                    existing.width = meta["width"]
                    existing.height = meta["height"]
                    existing.camera_make = meta["camera_make"]
                    existing.camera_model = meta["camera_model"]
                    existing.date_taken = meta["date_taken"]
                    existing.latitude = meta["latitude"]
                    existing.longitude = meta["longitude"]
                    existing.indexed_at = datetime.now(timezone.utc)
                    updated_count += 1
                else:
                    record = IndexedImage(
                        file_path=resolved_str,
                        file_name=path.name,
                        sha256=sha256,
                        file_size=file_size,
                        mtime=file_mtime,
                        width=meta["width"],
                        height=meta["height"],
                        camera_make=meta["camera_make"],
                        camera_model=meta["camera_model"],
                        date_taken=meta["date_taken"],
                        latitude=meta["latitude"],
                        longitude=meta["longitude"],
                    )
                    self.db.add(record)
                    indexed_count += 1

                self.db.commit()
            except (SQLAlchemyError, OSError, ValueError):
                self.db.rollback()
                error_count += 1

        return {
            "indexed": indexed_count,
            "updated": updated_count,
            "skipped": skipped_count,
            "errors": error_count,
            "directory": str(root),
        }

    def index_directory(self, directory: str | Path) -> int:
        summary = self.scan_directory(directory)
        return int(summary["indexed"]) + int(summary["updated"])


def index_directory(db: Session, directory: str | Path) -> int:
    return ImageIndexer(db).index_directory(directory)


# Aliases de retrocompatibilidade para os testes unitários anteriores
calculate_sha256 = compute_sha256
FileIndexer = ImageIndexer