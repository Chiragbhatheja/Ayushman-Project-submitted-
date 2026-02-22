from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class PredictionExplanation(BaseModel):
    """Explainability output for model predictions"""
    top_factors: list[dict[str, Any]]  # List of {factor: str, contribution: float, value: Any}
    feature_importance: dict[str, float]  # Feature -> importance score
    decision_path: list[str]  # Human-readable decision path


class ApprovalPrediction(BaseModel):
    """Prediction interface output"""
    approval_probability: float  # 0.0-1.0
    risk_score: float  # 0.0-1.0 (higher = riskier)
    recommendation: str  # "approve", "reject", "manual_review"
    confidence: float  # Model confidence in prediction
    explanation: PredictionExplanation | None = None  # Optional explainability
    model_version: str = "1.0"


class PredictionModel(ABC):
    """Abstract base class for prediction models - allows ML swapping"""
    
    @abstractmethod
    def predict(self, features: dict[str, Any]) -> ApprovalPrediction:
        """
        Make prediction on structured features.
        
        Args:
            features: Structured features dict from claim/invoice pipeline
        
        Returns:
            ApprovalPrediction with probability, risk score, and explanation
        """
        pass


class RuleBasedPredictionModel(PredictionModel):
    """Rule-based prediction model - baseline implementation"""
    
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def predict(self, features: dict[str, Any]) -> ApprovalPrediction:
        """
        Rule-based prediction using heuristics.
        Later this can be replaced by ML model with same interface.
        """
        self.logger.info("Running rule-based prediction")
        
        approval_prob = 0.5
        risk_score = 0.5
        factors = []
        
        # Extract key features
        claimed_amount = features.get("claimed_amount", 0)
        invoice_amount = features.get("invoice_amount")
        claim_type = features.get("claim_type", "").lower()
        dispute_category = features.get("dispute_category", "no_dispute")
        documentation_compliance = features.get("documentation_compliance", 0.0)
        ocr_confidence = features.get("ocr_confidence", 0.5)
        audio_confidence = features.get("audio_confidence", 0.5)
        
        # Rule 1: Documentation compliance (weight: 0.25)
        doc_factor = documentation_compliance / 100.0 if documentation_compliance else 0.0
        approval_prob += doc_factor * 0.25
        if doc_factor < 0.7:
            factors.append({
                "factor": "Documentation Incomplete",
                "contribution": -0.15,
                "value": f"{documentation_compliance:.1f}% compliance"
            })
        else:
            factors.append({
                "factor": "Documentation Complete",
                "contribution": 0.15,
                "value": f"{documentation_compliance:.1f}% compliance"
            })
        
        # Rule 2: OCR + Audio confidence (weight: 0.15)
        avg_confidence = (ocr_confidence + audio_confidence) / 2
        if avg_confidence < 0.6:
            approval_prob -= 0.10
            factors.append({
                "factor": "Low Data Confidence",
                "contribution": -0.10,
                "value": f"avg confidence {avg_confidence:.2f}"
            })
        else:
            approval_prob += 0.05
            factors.append({
                "factor": "Good Data Quality",
                "contribution": 0.05,
                "value": f"avg confidence {avg_confidence:.2f}"
            })
        
        # Rule 3: Dispute indicator (weight: 0.30)
        dispute_weights = {
            "no_dispute": 0.20,
            "amount_mismatch": -0.20,
            "coverage_question": -0.15,
            "documentation_incomplete": -0.10,
            "fraud_suspect": -0.35,
            "policy_violation": -0.25,
            "unknown": -0.05,
        }
        
        dispute_weight = dispute_weights.get(dispute_category, 0.0)
        approval_prob += dispute_weight * 0.30
        risk_score += abs(dispute_weight) * 0.30
        
        factors.append({
            "factor": f"Dispute Flag: {dispute_category}",
            "contribution": dispute_weight * 0.30,
            "value": dispute_category
        })
        
        # Rule 4: Amount validation (weight: 0.15)
        if invoice_amount and claimed_amount:
            amount_diff_pct = abs(claimed_amount - invoice_amount) / max(claimed_amount, invoice_amount) * 100
            if amount_diff_pct < 5:
                approval_prob += 0.08
                factors.append({
                    "factor": "Amount Well-Matched",
                    "contribution": 0.08,
                    "value": f"diff: {amount_diff_pct:.1f}%"
                })
            elif amount_diff_pct < 20:
                factors.append({
                    "factor": "Minor Amount Variance",
                    "contribution": -0.03,
                    "value": f"diff: {amount_diff_pct:.1f}%"
                })
                approval_prob -= 0.03
            else:
                approval_prob -= 0.12
                risk_score += 0.15
                factors.append({
                    "factor": "Significant Amount Discrepancy",
                    "contribution": -0.12,
                    "value": f"diff: {amount_diff_pct:.1f}%"
                })
        
        # Rule 5: Claim type validation (weight: 0.15)
        claim_type_risk = self._assess_claim_type_risk(claim_type)
        approval_prob -= claim_type_risk * 0.15
        risk_score += claim_type_risk * 0.15
        
        factors.append({
            "factor": f"Claim Type: {claim_type}",
            "contribution": -claim_type_risk * 0.15,
            "value": f"intrinsic risk: {claim_type_risk:.2f}"
        })
        
        # Normalize scores to 0-1 range
        approval_prob = max(0.0, min(1.0, approval_prob))
        risk_score = max(0.0, min(1.0, risk_score))
        
        # Generate recommendation
        if approval_prob > 0.75 and risk_score < 0.3:
            recommendation = "approve"
            confidence = approval_prob
        elif approval_prob < 0.4 or risk_score > 0.7:
            recommendation = "reject"
            confidence = 1 - approval_prob
        else:
            recommendation = "manual_review"
            confidence = 0.5
        
        # Sort factors by absolute contribution
        factors.sort(key=lambda x: abs(x["contribution"]), reverse=True)
        
        explanation = PredictionExplanation(
            top_factors=factors[:5],  # Top 5 factors
            feature_importance={
                "documentation_compliance": 0.25,
                "dispute_category": 0.30,
                "data_confidence": 0.15,
                "amount_validation": 0.15,
                "claim_type": 0.15,
            },
            decision_path=[
                f"Based on {len(factors)} evaluated factors",
                f"Highest contributors: {factors[0]['factor']}, {factors[1]['factor'] if len(factors) > 1 else 'N/A'}",
                f"Final recommendation: {recommendation.upper()}",
            ],
        )
        
        self.logger.info(
            f"Prediction: {recommendation} (prob: {approval_prob:.2f}, risk: {risk_score:.2f})"
        )
        
        return ApprovalPrediction(
            approval_probability=approval_prob,
            risk_score=risk_score,
            recommendation=recommendation,
            confidence=confidence,
            explanation=explanation,
            model_version="1.0-rule-based",
        )

    def _assess_claim_type_risk(self, claim_type: str) -> float:
        """Assess intrinsic risk score for different claim types"""
        risk_scores = {
            "medical": 0.2,  # Lower risk
            "accident": 0.4,  # Medium risk
            "fire": 0.5,  # Higher risk
            "theft": 0.6,  # Higher risk (more claims)
            "natural_disaster": 0.5,  # Medium-high risk
            "unknown": 0.7,  # Unknown types are riskier
        }
        return risk_scores.get(claim_type.lower(), 0.5)


class MLPredictionModel(PredictionModel):
    """
    ML-based prediction model interface.
    Implement this with actual ML model (sklearn, XGBoost, etc.)
    """
    
    def __init__(self, logger: logging.Logger, model_path: str | None = None) -> None:
        self.logger = logger
        self.model_path = model_path
        # TODO: Load ML model from model_path
        # self.model = joblib.load(model_path)
        self.logger.info(f"MLPredictionModel initialized (model_path: {model_path})")

    def predict(self, features: dict[str, Any]) -> ApprovalPrediction:
        """
        ML-based prediction using pre-trained model.
        
        TODO: Implement actual ML model prediction
        Current implementation is a placeholder.
        """
        self.logger.info("Running ML-based prediction")
        
        # Placeholder: normalize features dict to feature vector
        feature_vector = self._features_to_vector(features)
        
        # TODO: Replace with actual model prediction
        # approval_prob = self.model.predict_proba(feature_vector)[0][1]
        # risk_score = 1 - approval_prob
        
        self.logger.warning(
            "ML model not yet implemented. Using placeholder prediction."
        )
        
        return ApprovalPrediction(
            approval_probability=0.5,
            risk_score=0.5,
            recommendation="manual_review",
            confidence=0.5,
            explanation=None,  # ML models typically don't provide explanations
            model_version="1.0-ml-placeholder",
        )

    def _features_to_vector(self, features: dict[str, Any]) -> list[float]:
        """Convert features dict to ML model feature vector"""
        # TODO: Implement feature engineering
        # This should match the feature order used during model training
        return [0.0]  # Placeholder


class PredictionService:
    """Service to manage predictions - can switch between models"""
    
    def __init__(
        self,
        logger: logging.Logger,
        model: PredictionModel | None = None,
    ) -> None:
        self.logger = logger
        self.model = model or RuleBasedPredictionModel(logger)

    def predict(
        self,
        claim_features: dict[str, Any],
    ) -> ApprovalPrediction:
        """
        Make prediction on structured claim features.
        
        Integrates features from:
        - Audio transcription (claim_type, amount, description confidence)
        - Document OCR (invoice amount, OCR confidence)
        - Dispute classification (dispute_category)
        - Documentation validation (documentation_compliance)
        
        Args:
            claim_features: Dict with keys:
                - claimed_amount: float
                - invoice_amount: float | None
                - claim_type: str
                - dispute_category: str
                - documentation_compliance: float (0-100)
                - audio_confidence: float (0-1)
                - ocr_confidence: float (0-1)
                - Additional features as needed
        
        Returns:
            ApprovalPrediction with explainability
        """
        self.logger.info("Starting approval prediction")
        return self.model.predict(claim_features)

    def set_model(self, model: PredictionModel) -> None:
        """Switch to a different prediction model at runtime"""
        self.logger.info(f"Switching to model: {model.__class__.__name__}")
        self.model = model
