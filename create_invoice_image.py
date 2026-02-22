from PIL import Image, ImageDraw
from pathlib import Path

invoice_lines = [
    "TAX INVOICE",
    "Invoice No: JWL/2024/0456",
    "Date: 20-02-2024",
    "",
    "FROM:",
    "Patel Gold & Diamond Works",
    "Zaveri Bazar, Ahmedabad - 380001, Gujarat",
    "GSTIN: 24AABCP8901W1Z4",
    "PAN: AABCP8901W",
    "",
    "TO:",
    "Sparkle Jewellery Chain",
    "CG Road, Ahmedabad - 380006",
    "GSTIN: 24AABCS2345X1Z7",
    "",
    "PO: PO/SJC/2024/012",
    "Delivery Challan: DC/PGD/2024/0456",
    "",
    "22K Gold Necklace Set  7113  10 pcs  Rs. 1,50,000  Rs. 15,00,000",
    "",
    "CGST 1.5%: Rs. 22,500",
    "SGST 1.5%: Rs. 22,500",
    "Total: Rs. 15,45,000",
    "",
    "Overdue: 45 days",
    "Note: Udyam registration applied for"
]

img = Image.new('RGB', (900, 800), color='white')
draw = ImageDraw.Draw(img)

y_offset = 20
for line in invoice_lines:
    draw.text((30, y_offset), line, fill='black')
    y_offset += 28

invoice_path = Path('./real_invoice_test.png')
img.save(str(invoice_path))
print(f"Real invoice image created: {invoice_path}")
