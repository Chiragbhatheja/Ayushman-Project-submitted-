from __future__ import annotations

import logging
from pathlib import Path

try:
    import fitz
except ImportError:
    fitz = None

from PIL import Image


class DocumentIntakeService:
    SUPPORTED_IMAGES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    SUPPORTED_DOCS = {".pdf"}
    SUPPORTED_ALL = SUPPORTED_IMAGES | SUPPORTED_DOCS

    def __init__(self, working_dir: Path, logger: logging.Logger) -> None:
        self.working_dir = working_dir
        self.logger = logger
        self.working_dir.mkdir(parents=True, exist_ok=True)

    def ingest_file(self, file_path: str | Path) -> tuple[Path, str]:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Document file not found: {path}")

        suffix = path.suffix.lower()
        if suffix not in self.SUPPORTED_ALL:
            raise ValueError(f"Unsupported file type: {suffix}. Supported: {self.SUPPORTED_ALL}")

        self.logger.info("Document intake: file=%s filetype=%s", path, suffix)

        if suffix in self.SUPPORTED_IMAGES:
            self.logger.info("File is already an image, validating...")
            self._validate_image(path)
            return path, suffix

        elif suffix in self.SUPPORTED_DOCS:
            if suffix == ".pdf":
                if not fitz:
                    raise ImportError("PyMuPDF (fitz) not installed. Install with: pip install pymupdf")
                converted_path = self._convert_pdf_to_image(path)
                return converted_path, ".pdf"

        raise ValueError(f"Unsupported file type: {suffix}")

    def _validate_image(self, image_path: Path) -> None:
        try:
            with Image.open(image_path) as img:
                self.logger.debug("Image validated: size=%sx%s mode=%s", img.width, img.height, img.mode)
        except Exception as e:
            raise ValueError(f"Invalid image file: {e}")

    def _convert_pdf_to_image(self, pdf_path: Path) -> Path:
        self.logger.info("Converting PDF to image: %s", pdf_path)
        doc = fitz.open(str(pdf_path))
        page = doc[0]

        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        image_path = self.working_dir / f"{pdf_path.stem}_page1.png"
        pix.save(str(image_path))

        self.logger.info("PDF converted to image: %s", image_path)
        doc.close()
        return image_path
