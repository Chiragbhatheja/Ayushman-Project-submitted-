from __future__ import annotations

import logging
import re
from decimal import Decimal
from typing import Tuple

from dateutil import parser as dt_parser

from claim_audio_pipeline.models import ExtractedClaimFields


class ClaimExtractionService:
    CLAIM_TYPE_KEYWORDS = {
        "accident": ["accident", "collision", "crash"],
        "fire": ["fire", "burned", "blaze"],
        "medical": ["medical", "hospital", "injury", "treatment"],
        "theft": ["theft", "stolen", "robbery", "burglary"],
        "natural_disaster": ["flood", "earthquake", "storm", "hurricane", "cyclone"],
    }

    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def extract(self, cleaned_text: str) -> Tuple[ExtractedClaimFields, dict[str, float]]:
        self.logger.info("Extracting structured claim fields")

        incident_date, date_conf = self._extract_date(cleaned_text)
        claimed_amount, amount_conf = self._extract_amount(cleaned_text)
        claim_type, type_conf = self._extract_claim_type(cleaned_text)

        fields = ExtractedClaimFields(
            incident_date=incident_date,
            claimed_amount=claimed_amount,
            claim_type=claim_type,
            full_description=cleaned_text,
        )

        confidence = {
            "incident_date": date_conf,
            "claimed_amount": amount_conf,
            "claim_type": type_conf,
            "full_description": 1.0 if cleaned_text else 0.0,
        }
        return fields, confidence

    def _extract_date(self, text: str) -> tuple[str | None, float]:
        patterns = [
            r"\b\d{4}-\d{2}-\d{2}\b",
            r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
            r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*[,]?\s+\d{2,4}\b",
            r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{1,2},?\s+\d{2,4}\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if not match:
                continue
            raw_date = match.group(0)
            try:
                parsed = dt_parser.parse(raw_date, dayfirst=False, fuzzy=True)
                return parsed.date().isoformat(), 0.9
            except (ValueError, OverflowError):
                continue

        return None, 0.0

    def _extract_amount(self, text: str) -> tuple[float | None, float]:
        amount_number = r"([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)"
        amount_patterns = [
            rf"\$\s*{amount_number}",
            rf"\b{amount_number}\s*(?:usd|dollars?)\b",
            rf"\b{amount_number}\s*(?:inr|rupees?|rs\.?|₹)\b",
            rf"\b(?:price|amount|claim(?:ed)?)\s*(?:is|of|for|:)?\s*{amount_number}\b",
            r"\bamount\s*(?:is|of|:)?\s*([0-9]+(?:\.[0-9]{1,2})?)\b",
        ]
        for pattern in amount_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if not match:
                continue

            raw_amount = match.group(1).replace(",", "")
            try:
                amount = float(Decimal(raw_amount))
                return amount, 0.9
            except Exception:
                continue

        return None, 0.0

    def _extract_claim_type(self, text: str) -> tuple[str | None, float]:
        for claim_type, keywords in self.CLAIM_TYPE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    return claim_type, 0.85
        if text:
            return "other", 0.4
        return None, 0.0
