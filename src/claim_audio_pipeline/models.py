from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ExtractedClaimFields(BaseModel):
    incident_date: str | None = Field(default=None, description="ISO date YYYY-MM-DD")
    claimed_amount: float | None = Field(default=None, description="Claimed amount in numeric format")
    claim_type: str | None = Field(default=None, description="accident, fire, medical, theft, natural_disaster, other")
    full_description: str = Field(default="", description="Cleaned full claim narrative")


class ValidationResult(BaseModel):
    is_valid: bool
    missing_fields: list[str]
    confidence: dict[str, float]
    overall_confidence: float


class TranscriptionResult(BaseModel):
    raw_transcript: str
    cleaned_transcript: str
    stt_confidence: float
    whisper_meta: dict[str, Any] = Field(default_factory=dict)


class AudioMeta(BaseModel):
    source_type: str
    source_path: str | None = None
    normalized_wav_path: str
    duration_seconds: float
    sample_rate: int = 16000
    channels: int = 1


class ClaimProcessingResult(BaseModel):
    request_id: str
    created_at: datetime
    audio: AudioMeta
    transcription: TranscriptionResult
    claim: ExtractedClaimFields
    validation: ValidationResult
