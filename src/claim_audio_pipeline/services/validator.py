from __future__ import annotations

import logging

from claim_audio_pipeline.models import ExtractedClaimFields, ValidationResult


class ValidationService:
    REQUIRED_FIELDS = ("incident_date", "claimed_amount", "claim_type", "full_description")

    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def validate(self, fields: ExtractedClaimFields, confidence: dict[str, float], stt_confidence: float) -> ValidationResult:
        missing_fields: list[str] = []

        for field_name in self.REQUIRED_FIELDS:
            value = getattr(fields, field_name)
            if value is None:
                missing_fields.append(field_name)
            elif isinstance(value, str) and not value.strip():
                missing_fields.append(field_name)

        extraction_avg = 0.0
        if confidence:
            extraction_avg = sum(confidence.values()) / len(confidence)

        overall_confidence = round((0.5 * stt_confidence) + (0.5 * extraction_avg), 3)

        result = ValidationResult(
            is_valid=len(missing_fields) == 0,
            missing_fields=missing_fields,
            confidence={
                **confidence,
                "stt": round(stt_confidence, 3),
            },
            overall_confidence=overall_confidence,
        )

        self.logger.info(
            "Validation complete is_valid=%s missing=%s overall_confidence=%s",
            result.is_valid,
            result.missing_fields,
            result.overall_confidence,
        )
        return result
