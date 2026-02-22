import re
from decimal import Decimal

cleaned_text = """tax invoice invoice no: jwlj20240455 date: 20-02-2025 from: patel gold diamond works zaveri bazar, ahmedabad 380001, gujarat gstin: 24aabcp8901w1z4 pan: aabcp89o1w to: spark lobby cg road, ahmedabad 380006 gstin: 24aabcs2345x1z7 po: poisjc2024012 delivery challan: dcipgdi20240456 22k gold necklace set 711310 pcs 1,50,000 rs. 15,00,000 cgst 5. rs. 22,500 sgst 5: rs. 22,500 total: rs_ 15,45,000 overdue: 55 days note: registration applied for, certificate pending gold udyam"""

pattern = r"total\s*[:_\s]*(?:rs\.?|₹)?\s*_?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)"

print(f"Looking for pattern in text containing: 'total: rs_ 15,45,000'")
print()

matches = list(re.finditer(pattern, cleaned_text, flags=re.IGNORECASE | re.DOTALL))
print(f"Found {len(matches)} matches\n")

for i, match in enumerate(matches):
    print(f"Match {i+1}:")
    print(f"  Full match: '{match.group(0)}'")
    print(f"  Group 1 (amount): '{match.group(1)}'")
    
    raw_amount = match.group(1).replace(",", "").strip()
    try:
        amount = float(Decimal(raw_amount))
        print(f"  Parsed amount: {amount}")
    except Exception as e:
        print(f"  Parse error: {e}")

# Also check what's around the "total" keyword
start = cleaned_text.find("total")
total_context = cleaned_text[start:start+50]
print(f"\nContext around 'total': '{total_context}'")

# Test simpler pattern
print("\n\nTrying simpler patterns:")
simple_patterns = [
    r"total.*?([0-9]{1,3}(?:,[0-9]{3})*)",
    r"total[^0-9]*([0-9]{1,3}(?:,[0-9]{3})*)",
]

for pat in simple_patterns:
    m = re.search(pat, cleaned_text, flags=re.IGNORECASE)
    if m:
        print(f"Pattern '{pat[:30]}...' matched: {m.group(1)}")
    else:
        print(f"Pattern '{pat[:30]}...' NO MATCH")
