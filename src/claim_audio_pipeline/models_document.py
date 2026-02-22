from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ExtractedInvoiceFields(BaseModel):
    invoice_number: str | None = Field(default=None, description="Invoice or bill number")
    invoice_date: str | None = Field(default=None, description="ISO date YYYY-MM-DD")
    total_amount: float | None = Field(default=None, description="Total invoice amount")
    gst_number: str | None = Field(default=None, description="GST/Tax identification number")
    buyer_name: str | None = Field(default=None, description="Buyer or bill-to entity name")
    seller_name: str | None = Field(default=None, description="Seller or vendor name")
    pan_number: str | None = Field(default=None, description="PAN (Permanent Account Number)")
    po_number: str | None = Field(default=None, description="Purchase Order number")
    delivery_challan: str | None = Field(default=None, description="Delivery Challan/Reference number")
    line_items_count: int | None = Field(default=None, description="Number of line items in invoice")
    cgst_amount: float | None = Field(default=None, description="CGST (Central GST) amount")
    sgst_amount: float | None = Field(default=None, description="SGST (State GST) amount")
    igst_amount: float | None = Field(default=None, description="IGST (Integrated GST) amount")
    overdue_days: int | None = Field(default=None, description="Number of days invoice is overdue")
    udyam_registration: bool | None = Field(default=None, description="Whether Udyam registration is mentioned")


class DocumentOCRResult(BaseModel):
    raw_ocr_text: str = Field(default="", description="Raw full text from OCR")
    cleaned_text: str = Field(default="", description="Cleaned and normalized text")
    ocr_confidence: float = Field(default=0.0, description="Average OCR confidence")
    ocr_meta: dict[str, Any] = Field(default_factory=dict, description="OCR metadata (line count, processing time, etc.)")


class DocumentValidationResult(BaseModel):
    is_valid: bool
    missing_fields: list[str]
    confidence: dict[str, float]
    overall_confidence: float


class DocumentMeta(BaseModel):
    source_type: str
    source_path: str
    file_type: str
    page_count: int = 1


class DocumentProcessingResult(BaseModel):
    request_id: str
    created_at: datetime
    document: DocumentMeta
    ocr: DocumentOCRResult
    invoice: ExtractedInvoiceFields
    validation: DocumentValidationResult
