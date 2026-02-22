from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from claim_audio_pipeline.config import PipelineConfig
from claim_audio_pipeline.models import AudioMeta, ClaimProcessingResult, TranscriptionResult
from claim_audio_pipeline.services import (
    AudioIntakeService,
    ClaimExtractionService,
    TextCleanerService,
    ValidationService,
    WhisperService,
    build_logger,
)


class ClaimAudioPipeline:
    def __init__(self, config: PipelineConfig | None = None) -> None:
        self.config = config or PipelineConfig()
        self.config.ensure_dirs()

        self.logger = build_logger(self.config.log_dir)
        self.audio_service = AudioIntakeService(self.config.working_dir, self.logger)
        self.whisper_service = WhisperService(self.config.whisper_model_name, self.logger)
        self.cleaner = TextCleanerService(self.logger)
        self.extractor = ClaimExtractionService(self.logger)
        self.validator = ValidationService(self.logger)

    def process_audio_file(self, file_path: str | Path) -> ClaimProcessingResult:
        self.logger.info("Pipeline start (file): %s", file_path)
        normalized_path = self.audio_service.ingest_file(file_path)
        return self._process(normalized_path=normalized_path, source_type="uploaded_file", source_path=str(file_path))

    def process_microphone(self, duration_seconds: int = 20) -> ClaimProcessingResult:
        self.logger.info("Pipeline start (microphone): duration_seconds=%s", duration_seconds)
        normalized_path = self.audio_service.record_microphone(duration_seconds=duration_seconds)
        return self._process(normalized_path=normalized_path, source_type="microphone", source_path=None)

    def _process(self, normalized_path: Path, source_type: str, source_path: str | None) -> ClaimProcessingResult:
        request_id = uuid.uuid4().hex
        duration_seconds = self.audio_service.get_audio_duration_seconds(normalized_path)

        raw_transcript, whisper_meta, stt_confidence = self.whisper_service.transcribe(
            normalized_path,
            language=self.config.language,
        )
        cleaned_transcript = self.cleaner.clean(raw_transcript)
        readable_transcript = self.cleaner.to_readable_text(raw_transcript)

        extracted_fields, extraction_confidence = self.extractor.extract(cleaned_transcript)
        extracted_fields.full_description = readable_transcript
        validation = self.validator.validate(
            fields=extracted_fields,
            confidence=extraction_confidence,
            stt_confidence=stt_confidence,
        )

        result = ClaimProcessingResult(
            request_id=request_id,
            created_at=datetime.utcnow(),
            audio=AudioMeta(
                source_type=source_type,
                source_path=source_path,
                normalized_wav_path=str(normalized_path),
                duration_seconds=duration_seconds,
            ),
            transcription=TranscriptionResult(
                raw_transcript=raw_transcript,
                cleaned_transcript=cleaned_transcript,
                stt_confidence=stt_confidence,
                whisper_meta=whisper_meta,
            ),
            claim=extracted_fields,
            validation=validation,
        )

        self._persist_result(result)
        self.logger.info("Pipeline complete request_id=%s", request_id)
        return result

    def _persist_result(self, result: ClaimProcessingResult) -> None:
        output_file = self.config.output_dir / f"{result.request_id}.json"
        output_file.write_text(json.dumps(result.model_dump(mode="json"), indent=2), encoding="utf-8")
        self.logger.info("Result JSON written: %s", output_file)
