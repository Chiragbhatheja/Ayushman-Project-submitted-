from __future__ import annotations

import logging
import uuid
from datetime import datetime

from pydantic import BaseModel

from claim_audio_pipeline.services.dispute_classifier import DisputeClassifierService
from claim_audio_pipeline.services.documentation_validator import DocumentationValidatorService
from claim_audio_pipeline.services.prediction_service import PredictionService, RuleBasedPredictionModel


class ClaimProcessingOutput(BaseModel):
    """Complete claim processing output"""
    request_id: str
    created_at: str
    
    # Phase 1: Audio Processing
    audio_processing: dict | None
    
    # Phase 2: Document Processing
    document_processing: dict | None
    
    # Phase 3: Dispute Classification
    dispute_classification: dict
    
    # Phase 4: Documentation Validation
    documentation_validation: dict
    
    # Phase 5: Prediction & Approval
    prediction: dict
    
    # Summary
    overall_status: str  # "approved", "rejected", "manual_review"
    summary: dict


class UnifiedClaimProcessingPipeline:
    """
    Unified pipeline that orchestrates:
    1. Audio claim ingestion (existing)
    2. Document invoice ingestion (existing)
    3. Dispute classification (new)
    4. Documentation validation (new)
    5. Approval prediction (new)
    """
    
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger
        self.dispute_classifier = DisputeClassifierService(logger)
        self.documentation_validator = DocumentationValidatorService(logger)
        self.prediction_service = PredictionService(
            logger,
            model=RuleBasedPredictionModel(logger),
        )

    def process_claim(
        self,
        audio_result: dict | None = None,
        document_result: dict | None = None,
        provided_documents: list[str] | None = None,
    ) -> ClaimProcessingOutput:
        """
        Process complete claim through all phases.
        
        Args:
            audio_result: Output from claim_audio_pipeline.process_audio_file()
            document_result: Output from document_pipeline.process_document()
            provided_documents: List of document types provided by claimant
        
        Returns:
            ClaimProcessingOutput with complete analysis
        """
        request_id = str(uuid.uuid4())
        self.logger.info(f"Starting unified claim processing: {request_id}")
        
        # Phase 1-2: Use existing results (already processed)
        audio_data = audio_result or {}
        document_data = document_result or {}
        
        # Extract key information
        claim_json = audio_data.get("processing_result", {})
        invoice_json = document_data.get("processing_result", {})
        
        # Phase 3: Dispute Classification
        self.logger.info(f"[{request_id}] Phase 3: Dispute Classification")
        dispute_result = self.dispute_classifier.classify(claim_json, invoice_json)
        
        # Phase 4: Documentation Validation
        self.logger.info(f"[{request_id}] Phase 4: Documentation Validation")
        claim_type = claim_json.get("extracted_fields", {}).get("claim_type", "unknown")
        provided_docs = provided_documents or []
        
        doc_validation = self.documentation_validator.validate(claim_type, provided_docs)
        
        # Phase 5: Prediction & Approval
        self.logger.info(f"[{request_id}] Phase 5: Approval Prediction")
        
        # Build feature dict for prediction
        prediction_features = {
            "claimed_amount": claim_json.get("extracted_fields", {}).get("claimed_amount", 0),
            "invoice_amount": invoice_json.get("invoice", {}).get("total_amount"),
            "claim_type": claim_type,
            "dispute_category": dispute_result.dispute_category,
            "documentation_compliance": doc_validation.compliance_percentage,
            "audio_confidence": claim_json.get("validation", {}).get("overall_confidence", 0.5),
            "ocr_confidence": document_data.get("ocr", {}).get("ocr_confidence", 0.5),
        }
        
        prediction = self.prediction_service.predict(prediction_features)
        
        # Determine overall status
        overall_status = prediction.recommendation
        
        # Build summary
        summary = {
            "claim_type": claim_type,
            "claimed_amount": prediction_features["claimed_amount"],
            "dispute_category": dispute_result.dispute_category,
            "documentation_complete": doc_validation.is_complete,
            "missing_documents_count": doc_validation.missing_count,
            "approval_probability": prediction.approval_probability,
            "risk_score": prediction.risk_score,
            "recommendation": overall_status,
            "next_steps": self._get_next_steps(overall_status, doc_validation),
        }
        
        output = ClaimProcessingOutput(
            request_id=request_id,
            created_at=datetime.utcnow().isoformat(),
            audio_processing=audio_data,
            document_processing=document_data,
            dispute_classification=dispute_result.model_dump(),
            documentation_validation=doc_validation.model_dump(),
            prediction=prediction.model_dump(),
            overall_status=overall_status,
            summary=summary,
        )
        
        self.logger.info(
            f"Claim processing complete: status={overall_status}, "
            f"approval_prob={prediction.approval_probability:.2f}, "
            f"risk_score={prediction.risk_score:.2f}"
        )
        
        return output

    def _get_next_steps(self, status: str, doc_validation) -> list[str]:
        """Determine next steps based on status"""
        steps = []
        
        if status == "approve":
            steps.append("Proceed with claim approval")
            steps.append("Transfer payment to claimant account")
        elif status == "reject":
            steps.append("Send rejection notice to claimant")
            steps.append("Explain reason for rejection")
        else:  # manual_review
            steps.append("Escalate to claim reviewer")
            if doc_validation.missing_count > 0:
                steps.append(f"Request {doc_validation.missing_count} missing documents")
            steps.append("Schedule claim assessment")
        
        return steps

    def set_prediction_model(self, model_path: str | None = None) -> None:
        """
        Switch prediction model at runtime.
        
        Args:
            model_path: Path to ML model file, or None for rule-based
        """
        if model_path:
            from claim_audio_pipeline.services.prediction_service import MLPredictionModel
            ml_model = MLPredictionModel(self.logger, model_path)
            self.prediction_service.set_model(ml_model)
            self.logger.info(f"Switched to ML model: {model_path}")
        else:
            self.logger.info("Using rule-based prediction model")
