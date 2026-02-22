from __future__ import annotations

import logging
from pathlib import Path

import easyocr
import numpy as np


class OCRService:
    _ocr_cache: dict[str, easyocr.Reader] = {}

    def __init__(self, language: str, logger: logging.Logger, use_cuda: bool = False) -> None:
        self.language = language
        self.logger = logger
        self.use_cuda = use_cuda
        self.ocr = self._get_or_load_model(language)

    def _get_or_load_model(self, language: str) -> easyocr.Reader:
        key = f"{language}_cuda={self.use_cuda}"
        if key in OCRService._ocr_cache:
            self.logger.info("OCR model cache hit: %s", key)
            return OCRService._ocr_cache[key]

        self.logger.info("Loading EasyOCR model: language=%s use_cuda=%s", language, self.use_cuda)
        ocr = easyocr.Reader([language], gpu=self.use_cuda, verbose=False)
        OCRService._ocr_cache[key] = ocr
        self.logger.info("EasyOCR model loaded")
        return ocr

    def extract(self, image_path: Path) -> tuple[str, float, dict]:
        self.logger.info("OCR extraction start: %s", image_path)
        result = self.ocr.readtext(str(image_path))

        if not result:
            self.logger.warning("OCR returned empty result")
            return "", 0.0, {}

        lines: list[str] = []
        confidences: list[float] = []

        for detection in result:
            text = detection[1] if len(detection) > 1 else ""
            confidence = float(detection[2]) if len(detection) > 2 else 0.0
            if text.strip():
                lines.append(text)
                confidences.append(confidence)

        full_text = "\n".join(lines)
        avg_confidence = float(np.mean(confidences)) if confidences else 0.0

        meta = {
            "line_count": len(lines),
            "avg_confidence": round(avg_confidence, 3),
            "min_confidence": round(float(np.min(confidences)), 3) if confidences else 0.0,
            "max_confidence": round(float(np.max(confidences)), 3) if confidences else 0.0,
        }

        self.logger.info("OCR extraction complete: lines=%d avg_confidence=%.3f", len(lines), avg_confidence)
        return full_text, avg_confidence, meta
