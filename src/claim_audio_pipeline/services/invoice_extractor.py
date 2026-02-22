from __future__ import annotations

import logging
import re
from decimal import Decimal
from typing import Tuple

from dateutil import parser as dt_parser

from claim_audio_pipeline.models_document import ExtractedInvoiceFields


class InvoiceExtractionService:
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def extract(self, cleaned_text: str) -> Tuple[ExtractedInvoiceFields, dict[str, float]]:
        self.logger.info("Extracting structured invoice fields")

        invoice_number, inv_num_conf = self._extract_invoice_number(cleaned_text)
        invoice_date, date_conf = self._extract_invoice_date(cleaned_text)
        total_amount, amount_conf = self._extract_total_amount(cleaned_text)
        gst_number, gst_conf = self._extract_gst_number(cleaned_text)
        buyer_name, buyer_conf = self._extract_buyer_name(cleaned_text)
        seller_name, seller_conf = self._extract_seller_name(cleaned_text)
        pan_number, pan_conf = self._extract_pan_number(cleaned_text)
        po_number, po_conf = self._extract_po_number(cleaned_text)
        delivery_challan, challan_conf = self._extract_delivery_challan(cleaned_text)
        line_items_count, items_conf = self._extract_line_items_count(cleaned_text)
        cgst_amount, cgst_conf = self._extract_cgst_amount(cleaned_text)
        sgst_amount, sgst_conf = self._extract_sgst_amount(cleaned_text)
        igst_amount, igst_conf = self._extract_igst_amount(cleaned_text)
        overdue_days, overdue_conf = self._extract_overdue_days(cleaned_text)
        udyam_registration, udyam_conf = self._extract_udyam_registration(cleaned_text)

        fields = ExtractedInvoiceFields(
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            total_amount=total_amount,
            gst_number=gst_number,
            buyer_name=buyer_name,
            seller_name=seller_name,
            pan_number=pan_number,
            po_number=po_number,
            delivery_challan=delivery_challan,
            line_items_count=line_items_count,
            cgst_amount=cgst_amount,
            sgst_amount=sgst_amount,
            igst_amount=igst_amount,
            overdue_days=overdue_days,
            udyam_registration=udyam_registration,
        )

        confidence = {
            "invoice_number": inv_num_conf,
            "invoice_date": date_conf,
            "total_amount": amount_conf,
            "gst_number": gst_conf,
            "buyer_name": buyer_conf,
            "seller_name": seller_conf,
            "pan_number": pan_conf,
            "po_number": po_conf,
            "delivery_challan": challan_conf,
            "line_items_count": items_conf,
            "cgst_amount": cgst_conf,
            "sgst_amount": sgst_conf,
            "igst_amount": igst_conf,
            "overdue_days": overdue_conf,
            "udyam_registration": udyam_conf,
        }
        return fields, confidence

    def _extract_invoice_number(self, text: str) -> tuple[str | None, float]:
        patterns = [
            r"invoice\s*(?:no|number|na)?\s*[:]\s*([a-z0-9/\-\.']+?)(?:\s|$|\n)",
            r"(?:inv|bill)\s*(?:no|#|:)?\s*([a-z0-9/\-\.]+?)(?:\s|$|\n)",
            r"(?:bill|invoice|inv)\s*#\s*([a-z0-9/\-\.]+?)(?:\s|$|\n)",
            r"\b([a-z]{2,4}[/'\-]?[0-9]{4}[/\-][0-9]{4})\b",  # Generic pattern for code/year/number format
        ]
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                inv_num = match.group(1).strip()
                if len(inv_num) >= 4 and inv_num.lower() not in ['invoice', 'bill', 'inv']:
                    return inv_num, 0.85
        return None, 0.0

    def _extract_invoice_date(self, text: str) -> tuple[str | None, float]:
        patterns = [
            r"invoice\s*date\s*[:](\s*[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})",
            r"date\s*[:](\s*[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})",
            r"date\s*of\s*(?:invoice|bill)\s*[:](\s*[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})",
            r"dated\s*[:](\s*[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})",
            r"\b([0-9]{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*,?\s+[0-9]{2,4})\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                raw_date = match.group(1).strip()
                try:
                    parsed = dt_parser.parse(raw_date, dayfirst=True, fuzzy=True)
                    return parsed.date().isoformat(), 0.9
                except (ValueError, OverflowError):
                    continue
        return None, 0.0

    def _extract_total_amount(self, text: str) -> tuple[float | None, float]:
        amount_patterns = [
            r"total\s*[:_\s]*(?:rs\.?|₹)?\s*_?\s*([0-9]{1,2}(?:,[0-9]{2,3})*)",  # Indian format: 15,45,000
            r"(?:grand\s*total|net\s*total)\s*[:]*\s*(?:inr|rs|₹)?\s*([0-9]{1,3}(?:,[0-9]{3})*)",
            r"(?:inr|rs|₹)\s*([0-9]{1,2}(?:,[0-9]{2,3})*)",
        ]
        highest_amount = None
        highest_confidence = 0.0
        
        for pattern in amount_patterns:
            matches = re.finditer(pattern, text, flags=re.IGNORECASE | re.DOTALL)
            for match in matches:
                raw_amount = match.group(1).replace(",", "").replace("_", "").strip()
                try:
                    amount = float(Decimal(raw_amount))
                    if amount > 100 and amount > (highest_amount or 0):
                        highest_amount = amount
                        highest_confidence = 0.9
                except Exception:
                    continue
        
        return highest_amount, highest_confidence if highest_amount else 0.0

    def _extract_gst_number(self, text: str) -> tuple[str | None, float]:
        gst_patterns = [
            r"(?:gstin|gst\s*(?:number|no|id))\s*[:]*\s*([a-z0-9]{15})",
            r"gst\s*[:]*\s*([a-z0-9]{15})",
            r"\b([0-9]{2}[a-z]{5}[0-9]{4}[a-z]{1}[a-z0-9]{1}z[0-9]{1})\b",
        ]
        for pattern in gst_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                gst = match.group(1).strip().upper()
                if len(gst) >= 15:
                    return gst[:15], 0.85
        return None, 0.0

    def _extract_buyer_name(self, text: str) -> tuple[str | None, float]:
        buyer_patterns = [
            r"(?:to|bill\s*to|buyer|customer|ship\s*to|consignee)\s*[:]\s*([a-z0-9\s.&,()]+?)(?=\n|address|city|gstin|$)",
            r"(?:to|to:)\s*\n\s*([a-z0-9\s.&,()-]+?)(?=\n|address|gstin|po|total)",
            r"(?:buyer|consignee|customer)\s*[:]\s*([a-z0-9\s.&,()-]+?)(?=\n|address|city|phone)",
        ]
        for pattern in buyer_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
            if match:
                buyer = match.group(1).strip()
                if len(buyer) > 3 and buyer.lower() not in ['note', 'to', 'from', 'address']:
                    return buyer[:100], 0.75
        return None, 0.0

    def _extract_seller_name(self, text: str) -> tuple[str | None, float]:
        seller_patterns = [
            r"(?:from|seller|vendor|company|supplier)\s*[:\n]+\s*([a-z0-9\s.&,-]+?)(?=\n|address|gstin|phone)",
            r"^(?!.*(?:total|date|invoice|bill|po|delivery|challan|to:))([a-z0-9\s.&,-]+?)(?=\n|address|zip|city|gstin)",
            r"(?:tax\s*)?invoice\s*\n\s*([a-z0-9\s.&,-]+?)(?=\n|address|gstin|to|zip)",
        ]
        for pattern in seller_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
            if match:
                seller = match.group(1).strip()
                if len(seller) > 2 and seller.lower() not in ['tax', 'from', 'note', 'invoice']:
                    return seller[:100], 0.75
        return None, 0.0

    def _extract_pan_number(self, text: str) -> tuple[str | None, float]:
        pan_patterns = [
            r"pan\s*[:]*\s*([a-z]{5}[0-9]{4}[a-z]{1})",
            r"p\.?a\.?n\.?\s*[:]*\s*([a-z0-9]{10})",
        ]
        for pattern in pan_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                pan = match.group(1).strip().upper()
                if len(pan) >= 10:
                    return pan[:10], 0.85
        return None, 0.0

    def _extract_po_number(self, text: str) -> tuple[str | None, float]:
        po_patterns = [
            r"po\s*(?:number|no|#|:)?\s*([a-z0-9/\-\.]+?)(?:\s|$|\n)",
            r"p\.?o\.?\s*[:]*\s*([a-z0-9/\-\.]+?)(?:\s|$|\n)",
            r"purchase\s*order\s*[:]*\s*([a-z0-9/\-\.]+?)(?:\s|$|\n)",
        ]
        for pattern in po_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                po = match.group(1).strip()
                if len(po) > 3:
                    return po, 0.80
        return None, 0.0

    def _extract_delivery_challan(self, text: str) -> tuple[str | None, float]:
        challan_patterns = [
            r"delivery\s+challan\s*[:]*\s*(?:dc\s+)?([a-z0-9/\-\.,]+?)(?:\s|$|\n)",
            r"dc\s+([a-z0-9/\-\.,]+?)(?:\s|$|\n)",
            r"challan\s*(?:number|no|#|:)?\s*([a-z0-9/\-\.,]+?)(?:\s|$|\n)",
            r"(?:delivery\s+)?challan[:\s]+([a-z0-9/\-\.,]+?)(?:\s|$|\n)",
        ]
        for pattern in challan_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                challan = match.group(1).strip()
                if len(challan) > 3:
                    return challan, 0.75
        return None, 0.0

    def _extract_line_items_count(self, text: str) -> tuple[int | None, float]:
        line_patterns = [
            r"([0-9]+)\s*(?:pcs?|unit|qty|pieces)",
        ]
        count = 0
        for pattern in line_patterns:
            matches = re.finditer(pattern, text, flags=re.IGNORECASE)
            for match in matches:
                count += 1
        return count if count > 0 else None, 0.6

    def _extract_cgst_amount(self, text: str) -> tuple[float | None, float]:
        cgst_patterns = [
            r"cgst[^\d]*(?:[0-9.]+%?)?\s*(?:inr|rs|₹)?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)",
            r"cgst.*?rs\.?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)",
        ]
        for pattern in cgst_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
            if match:
                raw_amount = match.group(1).replace(",", "")
                try:
                    amount = float(Decimal(raw_amount))
                    if amount > 10:
                        return amount, 0.85
                except Exception:
                    continue
        return None, 0.0

    def _extract_sgst_amount(self, text: str) -> tuple[float | None, float]:
        sgst_patterns = [
            r"sgst[^\d]*(?:[0-9.]+%?)?\s*(?:inr|rs|₹)?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)",
            r"sgst.*?rs\.?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)",
        ]
        for pattern in sgst_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
            if match:
                raw_amount = match.group(1).replace(",", "")
                try:
                    amount = float(Decimal(raw_amount))
                    if amount > 10:
                        return amount, 0.85
                except Exception:
                    continue
        return None, 0.0

    def _extract_igst_amount(self, text: str) -> tuple[float | None, float]:
        igst_patterns = [
            r"igst\s*(?:%|percent)?\s*[:]*\s*(?:inr|rs|₹)?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)",
        ]
        for pattern in igst_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                raw_amount = match.group(1).replace(",", "")
                try:
                    return float(Decimal(raw_amount)), 0.85
                except Exception:
                    continue
        return None, 0.0

    def _extract_overdue_days(self, text: str) -> tuple[int | None, float]:
        overdue_patterns = [
            r"overdue\s*[:]*\s*([0-9]+)\s*days?",
        ]
        for pattern in overdue_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                days = int(match.group(1))
                return days, 0.80
        return None, 0.0

    def _extract_udyam_registration(self, text: str) -> tuple[bool | None, float]:
        udyam_patterns = [
            r"udyam\s*(?:registration|registered)",
            r"udyam",
        ]
        for pattern in udyam_patterns:
            if re.search(pattern, text, flags=re.IGNORECASE):
                return True, 0.80
        return None, 0.0
