from __future__ import annotations

import logging
import re


class OCRTextCleanerService:
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def clean(self, text: str) -> str:
        self.logger.debug("Cleaning OCR text")
        cleaned = text

        # Remove special characters but keep numbers/currency formatting
        cleaned = re.sub(r"[~`@#$%^&*\[\]{}()|\\/<>]+", "", cleaned)
        # Normalize whitespace including newlines
        cleaned = re.sub(r"\s+", " ", cleaned)
        # Remove repeated letters ONLY (not digits) to avoid breaking numbers like 000
        cleaned = re.sub(r"([a-z])\1{2,}", r"\1", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.strip()

        return cleaned

    def normalize_for_extraction(self, text: str) -> str:
        normalized = self.clean(text)
        normalized = normalized.lower()
        normalized = re.sub(r"[^\w\s\d:\-/.,]", "", normalized)
        normalized = re.sub(r"\s+", " ", normalized)
        return normalized.strip()
