"""Upload storage helpers for the Flask API."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable

from werkzeug.datastructures import FileStorage
from tempfile import NamedTemporaryFile

from config.settings import VIDEO_CONFIG


DEFAULT_ALLOWED_EXTENSIONS = frozenset(VIDEO_CONFIG["supported_formats"])


class UploadStorage:
    """Save user-uploaded videos under a date-partitioned directory."""

    def __init__(
        self,
        root: Path,
        allowed_extensions: Iterable[str] = DEFAULT_ALLOWED_EXTENSIONS,
        max_size_mb: int = VIDEO_CONFIG["max_size_mb"],
    ) -> None:
        self.root = Path(root)
        self.allowed_extensions = {item.lower() for item in allowed_extensions}
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.root.mkdir(parents=True, exist_ok=True)

    def save_video(self, file: FileStorage, user_id: int) -> Path:
        if not file or not file.filename:
            raise ValueError("No video file uploaded")

        suffix = Path(file.filename).suffix.lower()
        if suffix not in self.allowed_extensions:
            raise ValueError("Allowed video formats: " + ", ".join(sorted(self.allowed_extensions)))

        day_dir = self.root / datetime.now().strftime("%Y-%m-%d")
        day_dir.mkdir(parents=True, exist_ok=True)
        # Task numbers repeat after restart. Do not use a client filename on disk.
        output = NamedTemporaryFile(dir=day_dir, prefix=f"upload_{user_id}_",
                                    suffix=suffix, delete=False)
        path = Path(output.name)
        try:
            with output as dest:
                size = 0
                while chunk := file.stream.read(64 * 1024):
                    size += len(chunk)
                    if size > self.max_size_bytes:
                        raise ValueError("Video exceeds the file size limit")
                    dest.write(chunk)
                if size == 0:
                    raise ValueError("Video is empty")
            return path.resolve()
        except Exception:
            path.unlink(missing_ok=True)
            raise
