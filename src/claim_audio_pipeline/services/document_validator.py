from __future__ import annotations

import logging

from claim_audio_pipeline.models_document import DocumentValidationResult, ExtractedInvoiceFields


class DocumentValidationService:
    REQUIRED_FIELDS = ("invoice_number", "invoice_date", "total_amount")

    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def validate(self, fields: ExtractedInvoiceFields, confidence: dict[str, float], ocr_confidence: float) -> DocumentValidationResult:
        missing_fields: list[str] = []

        for field_name in self.REQUIRED_FIELDS:
            value = getattr(fields, field_name)
            if value is None:
                missing_fields.append(field_name)
            elif isinstance(value, str) and not value.strip():
                missing_fields.append(field_name)

        extraction_avg = sum(confidence.values()) / len(confidence) if confidence else 0.0
        overall_confidence = round((0.4 * ocr_confidence) + (0.6 * extraction_avg), 3)

        result = DocumentValidationResult(
            is_valid=len(missing_fields) == 0,
            missing_fields=missing_fields,
            confidence={
                **confidence,
                "ocr": round(ocr_confidence, 3),
            },
            overall_confidence=overall_confidence,
        )

        self.logger.info(
            "Document validation complete is_valid=%s missing=%s overall_confidence=%s",
            result.is_valid,
            result.missing_fields,
            result.overall_confidence,
        )
        return result
