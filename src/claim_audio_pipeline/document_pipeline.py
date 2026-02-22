from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from claim_audio_pipeline.config import PipelineConfig
from claim_audio_pipeline.models_document import DocumentMeta, DocumentProcessingResult, DocumentOCRResult
from claim_audio_pipeline.services import build_logger
from claim_audio_pipeline.services.document_intake import DocumentIntakeService
from claim_audio_pipeline.services.document_validator import DocumentValidationService
from claim_audio_pipeline.services.invoice_extractor import InvoiceExtractionService
from claim_audio_pipeline.services.ocr_service import OCRService
from claim_audio_pipeline.services.ocr_text_cleaner import OCRTextCleanerService


class DocumentProcessingPipeline:
    def __init__(self, config: PipelineConfig | None = None) -> None:
        self.config = config or PipelineConfig()
        self.config.ensure_dirs()

        self.logger = build_logger(self.config.log_dir)
        self.document_intake = DocumentIntakeService(self.config.working_dir, self.logger)
        self.ocr_service = OCRService(language="en", logger=self.logger, use_cuda=False)
        self.ocr_cleaner = OCRTextCleanerService(self.logger)
        self.invoice_extractor = InvoiceExtractionService(self.logger)
        self.document_validator = DocumentValidationService(self.logger)

    def process_document(self, file_path: str | Path) -> DocumentProcessingResult:
        self.logger.info("Document pipeline start: %s", file_path)
        request_id = uuid.uuid4().hex

        image_path, source_type = self.document_intake.ingest_file(file_path)

        raw_ocr_text, ocr_confidence, ocr_meta = self.ocr_service.extract(image_path)
        cleaned_ocr_text = self.ocr_cleaner.normalize_for_extraction(raw_ocr_text)

        extracted_fields, extraction_confidence = self.invoice_extractor.extract(cleaned_ocr_text)
        validation = self.document_validator.validate(
            fields=extracted_fields,
            confidence=extraction_confidence,
            ocr_confidence=ocr_confidence,
        )

        result = DocumentProcessingResult(
            request_id=request_id,
            created_at=datetime.utcnow(),
            document=DocumentMeta(
                source_type=source_type,
                source_path=str(file_path),
                file_type=Path(file_path).suffix.lower(),
                page_count=1,
            ),
            ocr=DocumentOCRResult(
                raw_ocr_text=raw_ocr_text,
                cleaned_text=cleaned_ocr_text,
                ocr_confidence=ocr_confidence,
                ocr_meta=ocr_meta,
            ),
            invoice=extracted_fields,
            validation=validation,
        )

        self._persist_result(result)
        self.logger.info("Document pipeline complete request_id=%s", request_id)
        return result

    def _persist_result(self, result: DocumentProcessingResult) -> None:
        output_file = self.config.output_dir / f"doc_{result.request_id}.json"
        output_file.write_text(json.dumps(result.model_dump(mode="json"), indent=2), encoding="utf-8")
        self.logger.info("Document result JSON written: %s", output_file)
