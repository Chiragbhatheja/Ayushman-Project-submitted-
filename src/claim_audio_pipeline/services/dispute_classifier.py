from __future__ import annotations

import logging
import re
from typing import Literal

from pydantic import BaseModel


class DisputeClassification(BaseModel):
    """Dispute classification output"""
    dispute_category: str
    confidence: float
    reasoning: list[str]
    rule_id: str  # Track which rule triggered


class DisputeClassifierService:
    """Rule-based dispute classification service - replaceable with ML later"""
    
    # Dispute categories
    CATEGORY_NO_DISPUTE = "no_dispute"
    CATEGORY_AMOUNT_MISMATCH = "amount_mismatch"
    CATEGORY_COVERAGE_QUESTION = "coverage_question"
    CATEGORY_DOCUMENTATION_INCOMPLETE = "documentation_incomplete"
    CATEGORY_FRAUD_SUSPECT = "fraud_suspect"
    CATEGORY_POLICY_VIOLATION = "policy_violation"
    CATEGORY_UNKNOWN = "unknown"
    
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def classify(
        self,
        claim_json: dict,
        invoice_json: dict | None = None,
    ) -> DisputeClassification:
        """
        Classify dispute based on claim and optional invoice data.
        
        Args:
            claim_json: Structured claim data from audio pipeline
            invoice_json: Structured invoice data from document pipeline (optional)
        
        Returns:
            DisputeClassification with category, confidence, and reasoning
        """
        self.logger.info("Starting dispute classification")
        
        # Collect all rule evaluations
        rule_results: list[tuple[str, float, list[str], str]] = []
        
        # Apply all applicable rules
        if claim_json:
            rule_results.extend(self._check_amount_discrepancies(claim_json, invoice_json))
            rule_results.extend(self._check_claim_type_consistency(claim_json))
            rule_results.extend(self._check_fraud_indicators(claim_json, invoice_json))
        
        # Determine final classification
        if not rule_results:
            return DisputeClassification(
                dispute_category=self.CATEGORY_NO_DISPUTE,
                confidence=0.95,
                reasoning=["No discrepancies detected in claim data"],
                rule_id="default_clean",
            )
        
        # Sort by confidence descending, select highest confidence rule
        rule_results.sort(key=lambda x: x[1], reverse=True)
        top_category, top_confidence, top_reasoning, top_rule_id = rule_results[0]
        
        self.logger.info(
            f"Classification: {top_category} (confidence: {top_confidence:.2f}, rule: {top_rule_id})"
        )
        
        return DisputeClassification(
            dispute_category=top_category,
            confidence=top_confidence,
            reasoning=top_reasoning,
            rule_id=top_rule_id,
        )

    def _check_amount_discrepancies(
        self,
        claim_json: dict,
        invoice_json: dict | None,
    ) -> list[tuple[str, float, list[str], str]]:
        """Check for amount mismatches between claim and invoice"""
        results = []
        
        try:
            claimed_amount = claim_json.get("extracted_fields", {}).get("claimed_amount")
            
            if not claimed_amount:
                return results
            
            # If no invoice, can't check discrepancy
            if not invoice_json:
                return results
            
            invoice_amount = invoice_json.get("invoice", {}).get("total_amount")
            
            if not invoice_amount:
                return results
            
            # Check for significant discrepancy (>5%)
            percentage_diff = abs(claimed_amount - invoice_amount) / max(claimed_amount, invoice_amount) * 100
            
            if percentage_diff > 20:  # >20% difference is suspicious
                reasoning = [
                    f"Claimed amount: ₹{claimed_amount:,.2f}",
                    f"Invoice amount: ₹{invoice_amount:,.2f}",
                    f"Difference: {percentage_diff:.1f}%",
                ]
                results.append((
                    self.CATEGORY_AMOUNT_MISMATCH,
                    min(0.95, 0.5 + (percentage_diff / 100)),  # Confidence increases with discrepancy
                    reasoning,
                    "amount_mismatch_rule",
                ))
            elif percentage_diff > 5:
                reasoning = [
                    f"Minor amount discrepancy detected: {percentage_diff:.1f}%",
                ]
                results.append((
                    self.CATEGORY_AMOUNT_MISMATCH,
                    0.45,
                    reasoning,
                    "amount_minor_variance",
                ))
        
        except (KeyError, TypeError, ZeroDivisionError) as e:
            self.logger.debug(f"Amount discrepancy check error: {e}")
        
        return results

    def _check_claim_type_consistency(self, claim_json: dict) -> list[tuple[str, float, list[str], str]]:
        """Check if claim type makes sense given the description"""
        results = []
        
        try:
            claim_type = claim_json.get("extracted_fields", {}).get("claim_type", "").lower()
            description = claim_json.get("extracted_fields", {}).get("full_description", "").lower()
            
            if not claim_type or not description:
                return results
            
            # Define inconsistency rules
            inconsistencies = {
                "accident": ["intentional", "purpose"],
                "theft": ["purchased", "bought"],
                "fire": ["water", "flood"],
                "natural_disaster": ["deliberate", "intentional"],
            }
            
            if claim_type in inconsistencies:
                suspicious_words = inconsistencies[claim_type]
                found_words = [w for w in suspicious_words if w in description]
                
                if found_words:
                    reasoning = [
                        f"Claim type '{claim_type}' conflicts with description keywords: {found_words}",
                    ]
                    results.append((
                        self.CATEGORY_COVERAGE_QUESTION,
                        0.70,
                        reasoning,
                        "claim_type_inconsistency",
                    ))
        
        except (KeyError, TypeError) as e:
            self.logger.debug(f"Claim type consistency check error: {e}")
        
        return results

    def _check_fraud_indicators(
        self,
        claim_json: dict,
        invoice_json: dict | None,
    ) -> list[tuple[str, float, list[str], str]]:
        """Check for potential fraud indicators"""
        results = []
        fraud_indicators = []
        fraud_confidence = 0.0
        
        try:
            # Check 1: Multiple claims within short time period
            # (This would require database lookup in real system)
            
            # Check 2: Invoice and claim too perfectly aligned
            if invoice_json:
                claimed_amount = claim_json.get("extracted_fields", {}).get("claimed_amount")
                invoice_amount = invoice_json.get("invoice", {}).get("total_amount")
                
                if claimed_amount and invoice_amount and claimed_amount == invoice_amount:
                    fraud_indicators.append("Claimed amount exactly matches invoice (no variance)")
                    fraud_confidence += 0.15
            
            # Check 3: Suspicious description patterns
            description = claim_json.get("extracted_fields", {}).get("full_description", "").lower()
            
            suspicious_patterns = [
                (r"(\d+)\s*times?", "repeated incidents without documentation"),
                (r"no\s+witnesses?|anonymous", "claim with no witnesses or unverified"),
                (r"insurance|claim|deductible", "suspicious terminology in description"),
            ]
            
            for pattern, indicator in suspicious_patterns:
                if re.search(pattern, description):
                    fraud_indicators.append(indicator)
                    fraud_confidence += 0.10
            
            # Check 4: Unusual claim amount (>10x or <0.1x average)
            claimed_amount = claim_json.get("extracted_fields", {}).get("claimed_amount")
            if claimed_amount:
                if claimed_amount > 1000000 or claimed_amount < 100:
                    fraud_indicators.append(f"Unusual amount: ₹{claimed_amount:,.2f}")
                    fraud_confidence += 0.05
            
            if fraud_indicators and fraud_confidence > 0.20:
                results.append((
                    self.CATEGORY_FRAUD_SUSPECT,
                    min(0.75, fraud_confidence),
                    fraud_indicators,
                    "fraud_detection_rule",
                ))
        
        except (KeyError, TypeError) as e:
            self.logger.debug(f"Fraud check error: {e}")
        
        return results
