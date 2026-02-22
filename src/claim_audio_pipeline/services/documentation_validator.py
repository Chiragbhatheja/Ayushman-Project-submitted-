from __future__ import annotations

import logging
from typing import Literal

from pydantic import BaseModel


class DocumentationValidation(BaseModel):
    """Documentation validation output"""
    is_complete: bool
    required_documents: list[str]
    provided_documents: list[str]
    missing_documents: list[str]
    missing_count: int
    compliance_percentage: float
    validation_rules: str  # Reference to which rule set was applied


class DocumentationValidatorService:
    """Rule-based documentation validator - deterministic and modular"""
    
    # Document types
    DOC_POLICY = "policy_document"
    DOC_ID_PROOF = "id_proof"
    DOC_ADDRESS_PROOF = "address_proof"
    DOC_INVOICE = "invoice"
    DOC_RECEIPT = "receipt"
    DOC_PHOTOS = "photographs"
    DOC_MEDICAL_REPORT = "medical_report"
    DOC_POLICE_FIR = "police_fir"
    DOC_SURVEYOR_REPORT = "surveyor_report"
    DOC_BANK_STATEMENT = "bank_statement"
    DOC_REPAIR_ESTIMATE = "repair_estimate"
    DOC_PURCHASE_PROOF = "purchase_proof"
    
    # Claim type to required documents mapping
    REQUIREMENTS = {
        "accident": {
            "required": [
                DOC_POLICY,
                DOC_ID_PROOF,
                DOC_INVOICE,
                DOC_PHOTOS,
                DOC_POLICE_FIR,
            ],
            "optional": [
                DOC_MEDICAL_REPORT,
                DOC_SURVEYOR_REPORT,
                DOC_REPAIR_ESTIMATE,
            ],
        },
        "medical": {
            "required": [
                DOC_POLICY,
                DOC_ID_PROOF,
                DOC_MEDICAL_REPORT,
                DOC_INVOICE,
            ],
            "optional": [
                DOC_BANK_STATEMENT,
                DOC_RECEIPT,
            ],
        },
        "theft": {
            "required": [
                DOC_POLICY,
                DOC_ID_PROOF,
                DOC_POLICE_FIR,
                DOC_INVOICE,
                DOC_PHOTOS,
            ],
            "optional": [
                DOC_BANK_STATEMENT,
            ],
        },
        "fire": {
            "required": [
                DOC_POLICY,
                DOC_ID_PROOF,
                DOC_POLICE_FIR,
                DOC_SURVEYOR_REPORT,
                DOC_PHOTOS,
            ],
            "optional": [
                DOC_INVOICE,
                DOC_REPAIR_ESTIMATE,
            ],
        },
        "natural_disaster": {
            "required": [
                DOC_POLICY,
                DOC_ID_PROOF,
                DOC_PHOTOS,
                DOC_SURVEYOR_REPORT,
            ],
            "optional": [
                DOC_INVOICE,
                DOC_POLICE_FIR,
            ],
        },
        "default": {
            "required": [
                DOC_POLICY,
                DOC_ID_PROOF,
                DOC_INVOICE,
            ],
            "optional": [
                DOC_PHOTOS,
                DOC_RECEIPT,
            ],
        },
    }
    
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def validate(
        self,
        claim_type: str,
        provided_documents: list[str],
    ) -> DocumentationValidation:
        """
        Validate documentation completeness based on claim type.
        
        Args:
            claim_type: Type of insurance claim (accident, medical, theft, fire, etc.)
            provided_documents: List of document types provided by claimant
        
        Returns:
            DocumentationValidation with required, provided, and missing docs
        """
        self.logger.info(f"Validating documentation for claim type: {claim_type}")
        
        # Get requirements for this claim type
        claim_key = claim_type.lower() if claim_type else "default"
        requirements = self.REQUIREMENTS.get(claim_key, self.REQUIREMENTS["default"])
        
        required_docs = requirements["required"]
        optional_docs = requirements["optional"]
        all_required = required_docs  # Only required are mandatory
        
        # Normalize provided documents to lowercase for comparison
        provided_normalized = [d.lower() for d in provided_documents]
        
        # Find missing documents
        missing_docs = [
            doc for doc in required_docs
            if doc.lower() not in provided_normalized
        ]
        
        # Calculate compliance
        compliance_percentage = (
            (len(required_docs) - len(missing_docs)) / len(required_docs) * 100
            if required_docs
            else 100.0
        )
        
        is_complete = len(missing_docs) == 0
        
        self.logger.info(
            f"Documentation validation: {len(provided_documents)} provided, "
            f"{len(missing_docs)} missing, compliance: {compliance_percentage:.1f}%"
        )
        
        return DocumentationValidation(
            is_complete=is_complete,
            required_documents=required_docs,
            provided_documents=provided_normalized,
            missing_documents=missing_docs,
            missing_count=len(missing_docs),
            compliance_percentage=compliance_percentage,
            validation_rules=f"claim_type_{claim_key}",
        )

    def get_document_description(self, doc_type: str) -> str:
        """Get human-readable description of document type"""
        descriptions = {
            self.DOC_POLICY: "Insurance Policy Document",
            self.DOC_ID_PROOF: "Government-issued ID Proof",
            self.DOC_ADDRESS_PROOF: "Address Proof (utility bill, lease, etc.)",
            self.DOC_INVOICE: "Invoice/Bill for the claim item",
            self.DOC_RECEIPT: "Receipt/Payment proof",
            self.DOC_PHOTOS: "Photographs of damaged/stolen item",
            self.DOC_MEDICAL_REPORT: "Medical Report/Diagnosis",
            self.DOC_POLICE_FIR: "Police FIR/Complaint Report",
            self.DOC_SURVEYOR_REPORT: "Surveyor's Assessment Report",
            self.DOC_BANK_STATEMENT: "Bank Statement/Account details",
            self.DOC_REPAIR_ESTIMATE: "Repair Cost Estimate",
            self.DOC_PURCHASE_PROOF: "Purchase Document/Bill of Sale",
        }
        return descriptions.get(doc_type, doc_type)

    def get_requirements_summary(self, claim_type: str) -> dict:
        """Get human-readable summary of requirements for a claim type"""
        claim_key = claim_type.lower() if claim_type else "default"
        requirements = self.REQUIREMENTS.get(claim_key, self.REQUIREMENTS["default"])
        
        return {
            "claim_type": claim_key,
            "required": [
                {
                    "type": doc,
                    "description": self.get_document_description(doc),
                }
                for doc in requirements["required"]
            ],
            "optional": [
                {
                    "type": doc,
                    "description": self.get_document_description(doc),
                }
                for doc in requirements["optional"]
            ],
        }
