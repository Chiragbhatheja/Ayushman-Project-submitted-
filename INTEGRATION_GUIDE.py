#!/usr/bin/env python3
"""
INTEGRATION GUIDE: How to use Phase 5 modules

This guide shows how to integrate the three new Phase 5 modules into
your existing audio and document pipelines.

Usage Examples:
  1. Basic: Process claim with all phases
  2. Selective: Only run dispute detection
  3. Advanced: Custom model integration
"""

from pathlib import Path
from claim_audio_pipeline.claim_processing_pipeline import UnifiedClaimProcessingPipeline
from claim_audio_pipeline.services.dispute_classifier import DisputeClassifierService
from claim_audio_pipeline.services.documentation_validator import DocumentationValidatorService
from claim_audio_pipeline.services.prediction_service import PredictionService, RuleBasedPredictionModel, MLPredictionModel
import logging
import json

# Setup logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# =============================================================================
# EXAMPLE 1: Full Pipeline (Audio → Document → Dispute → Docs → Prediction)
# =============================================================================

def example_full_pipeline():
    """Complete workflow using UnifiedClaimProcessingPipeline"""
    print("\n" + "="*80)
    print("EXAMPLE 1: Full Pipeline")
    print("="*80)
    
    # Import existing pipelines (these already exist)
    from claim_audio_pipeline.pipeline import process_audio_file
    from claim_audio_pipeline.document_pipeline import process_document
    
    # Step 1: Process audio claim
    print("\n[Step 1] Processing audio claim...")
    audio_result = process_audio_file("path/to/claim_audio.wav")
    print(f"  Audio result: {json.dumps(audio_result)}")
    
    # Step 2: Process invoice document
    print("\n[Step 2] Processing invoice document...")
    document_result = process_document("path/to/invoice.png")
    print(f"  Document result: {json.dumps(document_result)}")
    
    # Step 3: Run unified pipeline
    print("\n[Step 3] Running unified claim processing pipeline...")
    pipeline = UnifiedClaimProcessingPipeline(logger)
    
    provided_documents = [
        "policy_document",
        "id_proof",
        "medical_report",
        "invoice",
    ]
    
    output = pipeline.process_claim(
        audio_result=audio_result,
        document_result=document_result,
        provided_documents=provided_documents,
    )
    
    print(f"\n[RESULT] Claim Processing Output:")
    print(f"  Request ID: {output.request_id}")
    print(f"  Status: {output.overall_status}")
    print(f"  Dispute: {output.dispute_classification['dispute_category']}")
    print(f"  Documentation: {output.documentation_validation['compliance_percentage']:.0f}%")
    print(f"  Approval Prob: {output.prediction['approval_probability']:.2f}")
    print(f"  Risk Score: {output.prediction['risk_score']:.2f}")
    print(f"  Summary: {json.dumps(output.summary, indent=2)}")
    
    return output


# =============================================================================
# EXAMPLE 2: Selective Module Usage
# =============================================================================

def example_dispute_only():
    """Use only the dispute classifier"""
    print("\n" + "="*80)
    print("EXAMPLE 2: Dispute Classification Only")
    print("="*80)
    
    classifier = DisputeClassifierService(logger)
    
    claim_data = {
        "extracted_fields": {
            "claim_date": "2024-01-15",
            "claimed_amount": 100000,
            "claim_type": "medical",
            "description": "Emergency surgery at hospital",
        },
    }
    
    invoice_data = {
        "invoice": {
            "total_amount": 50000,
        }
    }
    
    result = classifier.classify(claim_data, invoice_data)
    print(f"\nDispute Classification Result:")
    print(f"  Category: {result.dispute_category}")
    print(f"  Confidence: {result.confidence:.2f}")
    print(f"  Reasoning: {', '.join(result.reasoning)}")
    print(f"  Rule ID: {result.rule_id}")
    
    return result


def example_documentation_only():
    """Use only documentation validator"""
    print("\n" + "="*80)
    print("EXAMPLE 3: Documentation Validation Only")
    print("="*80)
    
    validator = DocumentationValidatorService(logger)
    
    provided_docs = [
        "policy_document",
        "id_proof",
        "medical_report",
    ]
    
    result = validator.validate("medical", provided_docs)
    print(f"\nDocumentation Validation Result:")
    print(f"  Is Complete: {result.is_complete}")
    print(f"  Compliance: {result.compliance_percentage:.0f}%")
    print(f"  Missing: {result.missing_documents}")
    print(f"  Requirements: {result.validation_rules}")
    
    return result


def example_prediction_only():
    """Use only prediction service"""
    print("\n" + "="*80)
    print("EXAMPLE 4: Prediction Service Only")
    print("="*80)
    
    service = PredictionService(logger, model=RuleBasedPredictionModel(logger))
    
    features = {
        "claimed_amount": 100000,
        "invoice_amount": 95000,
        "claim_type": "medical",
        "dispute_category": "no_dispute",
        "documentation_compliance": 100,
        "audio_confidence": 0.92,
        "ocr_confidence": 0.88,
    }
    
    result = service.predict(features)
    print(f"\nPrediction Result:")
    print(f"  Approval Probability: {result.approval_probability:.2f}")
    print(f"  Risk Score: {result.risk_score:.2f}")
    print(f"  Recommendation: {result.recommendation}")
    print(f"  Confidence: {result.confidence:.2f}")
    
    if result.explanation:
        print(f"\nExplanation:")
        print(f"  Top Factors:")
        for factor in result.explanation.top_factors:
            print(f"    - {factor['factor']}: {factor['value']} "
                  f"(contribution: {factor['contribution']:+.3f})")
        print(f"\n  Decision Path:")
        for step in result.explanation.decision_path:
            print(f"    → {step}")
    
    return result


# =============================================================================
# EXAMPLE 5: Runtime Model Switching
# =============================================================================

def example_model_switching():
    """Switch between rule-based and ML models at runtime"""
    print("\n" + "="*80)
    print("EXAMPLE 5: Runtime Model Switching")
    print("="*80)
    
    service = PredictionService(logger, model=RuleBasedPredictionModel(logger))
    
    features = {
        "claimed_amount": 100000,
        "invoice_amount": 95000,
        "claim_type": "medical",
        "dispute_category": "no_dispute",
        "documentation_compliance": 100,
        "audio_confidence": 0.92,
        "ocr_confidence": 0.88,
    }
    
    print("\n[Using Rule-based Model]")
    result1 = service.predict(features)
    print(f"  Recommendation: {result1.recommendation}")
    print(f"  Model Version: {result1.model_version}")
    
    # Switch to ML model if available
    print("\n[Switching to ML Model]")
    try:
        ml_model = MLPredictionModel(logger, model_path="/path/to/ml_model.pkl")
        service.set_model(ml_model)
        result2 = service.predict(features)
        print(f"  Recommendation: {result2.recommendation}")
        print(f"  Model Version: {result2.model_version}")
    except FileNotFoundError:
        print("  ML Model not found. Keeping rule-based model.")
    
    return service


# =============================================================================
# EXAMPLE 6: Batch Processing Multiple Claims
# =============================================================================

def example_batch_processing():
    """Process multiple claims in batch"""
    print("\n" + "="*80)
    print("EXAMPLE 6: Batch Processing")
    print("="*80)
    
    claims = [
        {
            "claim_id": "CLM001",
            "audio_file": "claim_001.wav",
            "invoice_file": "invoice_001.png",
            "documents": ["policy_document", "id_proof", "medical_report", "invoice"],
        },
        {
            "claim_id": "CLM002",
            "audio_file": "claim_002.wav",
            "invoice_file": "invoice_002.png",
            "documents": ["policy_document", "id_proof"],
        },
    ]
    
    pipeline = UnifiedClaimProcessingPipeline(logger)
    results = []
    
    for claim in claims:
        print(f"\nProcessing {claim['claim_id']}...")
        # In real scenario, you would call:
        # audio_result = process_audio_file(claim['audio_file'])
        # document_result = process_document(claim['invoice_file'])
        # output = pipeline.process_claim(audio_result, document_result, claim['documents'])
        
        # For demonstration:
        result_summary = {
            "claim_id": claim["claim_id"],
            "status": "manual_review",  # Simulated
            "approval_prob": 0.75,
        }
        results.append(result_summary)
        print(f"  → {result_summary}")
    
    print(f"\n[Batch Summary]")
    print(f"  Total Claims: {len(results)}")
    print(f"  Results: {json.dumps(results, indent=2)}")
    
    return results


# =============================================================================
# EXAMPLE 7: Custom Feature Extraction
# =============================================================================

def example_custom_features():
    """Extract and use custom features"""
    print("\n" + "="*80)
    print("EXAMPLE 7: Custom Feature Extraction")
    print("="*80)
    
    # Simulate extracted data
    claim_json = {
        "extracted_fields": {
            "claim_date": "2024-01-15",
            "claimed_amount": 100000,
            "claim_type": "medical",
            "description": "Hospitalization",
        },
    }
    
    invoice_json = {
        "invoice": {
            "total_amount": 95000,
            "invoice_number": "INV-001",
            "seller_name": "Hospital ABC",
            "gst_number": "27AABCT1234H1Z0",
        }
    }
    
    # Extract features for prediction
    features = {
        # Amount comparison
        "claimed_amount": claim_json["extracted_fields"]["claimed_amount"],
        "invoice_amount": invoice_json["invoice"]["total_amount"],
        
        # Claim metadata
        "claim_type": claim_json["extracted_fields"]["claim_type"],
        "claim_description": claim_json["extracted_fields"]["description"],
        
        # Invoice metadata
        "seller_name": invoice_json["invoice"]["seller_name"],
        "gst_registered": bool(invoice_json["invoice"].get("gst_number")),
        
        # Quality metrics (from audio/OCR)
        "audio_confidence": 0.92,
        "ocr_confidence": 0.88,
        
        # Dispute & documentation (would come from classifiers)
        "dispute_category": "no_dispute",
        "documentation_compliance": 100,
    }
    
    print(f"\nExtracted Features:")
    for key, value in features.items():
        print(f"  {key}: {value}")
    
    # Use features for prediction
    service = PredictionService(logger, model=RuleBasedPredictionModel(logger))
    result = service.predict(features)
    
    print(f"\nPrediction on Custom Features:")
    print(f"  Recommendation: {result.recommendation}")
    print(f"  Approval: {result.approval_probability:.2f}")
    print(f"  Risk: {result.risk_score:.2f}")
    
    return features, result


# =============================================================================
# EXAMPLE 8: Error Handling
# =============================================================================

def example_error_handling():
    """Proper error handling in production"""
    print("\n" + "="*80)
    print("EXAMPLE 8: Error Handling")
    print("="*80)
    
    validator = DocumentationValidatorService(logger)
    
    # Test with missing data
    test_cases = [
        ("valid_claim_type", ["policy_document", "id_proof", "invoice"]),
        ("invalid_claim_type", ["policy_document"]),  # Unknown claim type
        ("empty_docs", []),  # No documents provided
        (None, ["policy_document"]),  # None claim type
    ]
    
    for claim_type, docs in test_cases:
        try:
            result = validator.validate(claim_type or "unknown", docs)
            print(f"\n✓ Claim Type: {claim_type}")
            print(f"  Compliance: {result.compliance_percentage:.0f}%")
            print(f"  Missing: {len(result.missing_documents)} documents")
        except Exception as e:
            print(f"\n✗ Claim Type: {claim_type}")
            print(f"  Error: {str(e)}")


# =============================================================================
# Main Demonstration
# =============================================================================

def main():
    """Run all examples"""
    print("\n" + "*"*80)
    print("PHASE 5 MODULES: INTEGRATION GUIDE")
    print("*"*80)
    
    # Run examples
    try:
        # example_full_pipeline()  # Requires actual audio/document files
        example_dispute_only()
        example_documentation_only()
        example_prediction_only()
        example_model_switching()
        example_batch_processing()
        example_custom_features()
        example_error_handling()
        
        print("\n" + "="*80)
        print("ALL EXAMPLES COMPLETED SUCCESSFULLY")
        print("="*80)
        
    except Exception as e:
        logger.error(f"Error in examples: {e}", exc_info=True)
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
