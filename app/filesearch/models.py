from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import Column, DateTime, Float, Integer, String

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IndexedImage(Base):
    __tablename__ = "indexed_images"

    id = Column(Integer, primary_key=True, index=True)
    file_path = Column(String(1024), unique=True, index=True, nullable=False)
    file_name = Column(String(255), index=True, nullable=False)
    sha256 = Column(String(64), index=True, nullable=False, default="")
    file_size = Column(Integer, default=0, nullable=False)
    mtime = Column(Float, nullable=True)

    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    camera_make = Column(String(120), index=True, nullable=True)
    camera_model = Column(String(120), index=True, nullable=True)
    date_taken = Column(String(64), index=True, nullable=True)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    indexed_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    def __init__(self, **kwargs: Any) -> None:
        if "path" in kwargs and "file_path" not in kwargs:
            kwargs["file_path"] = kwargs.pop("path")
        if "filename" in kwargs and "file_name" not in kwargs:
            kwargs["file_name"] = kwargs.pop("filename")
        if "size_bytes" in kwargs and "file_size" not in kwargs:
            kwargs["file_size"] = kwargs.pop("size_bytes")
        if "taken_at" in kwargs and "date_taken" not in kwargs:
            taken = kwargs.pop("taken_at")
            kwargs["date_taken"] = taken.isoformat() if isinstance(taken, datetime) else taken
        kwargs.pop("extension", None)
        kwargs.setdefault("sha256", "")
        super().__init__(**kwargs)

    @property
    def path(self) -> str:
        return str(self.file_path or "")

    @property
    def filename(self) -> str:
        return str(self.file_name or "")

    @property
    def size_bytes(self) -> int:
        return int(self.file_size or 0)

    @property
    def extension(self) -> str:
        return Path(str(self.file_name or "")).suffix.lower()

    @property
    def taken_at(self) -> str | None:
        return str(self.date_taken) if self.date_taken is not None else None


# Alias de retrocompatibilidade para os testes unitários anteriores
IndexedFile = IndexedImage