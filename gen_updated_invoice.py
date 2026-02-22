from PIL import Image, ImageDraw, ImageFont

invoice_text = """TAX INVOICE
Invoice No: JWL/2024/0455
Date: 20-02-2025

FROM:
Patel Gold & Diamond Works
Zaveri Bazar, Ahmedabad - 380001, Gujarat
GSTIN: 24AABCP8901W1Z4
PAN: AABCP8901W

TO:
Spark gold lobby
CG Road, Ahmedabad - 380006
GSTIN: 24AABCS2345X1Z7

PO: PO/SJC/2024/012
Delivery Challan: DC/PGD/2024/0456

1 | 22K Gold Necklace Set | 7113 | 10 pcs | Rs. 1,50,000 | Rs. 15,00,000

CGST 1.5%: Rs. 22,500
SGST 1.5%: Rs. 22,500
Total: Rs. 15,45,000

Overdue: 55 days
Note: Udyam registration applied for, certificate pending"""

# Create image
width, height = 800, 900
img = Image.new('RGB', (width, height), color='white')
draw = ImageDraw.Draw(img)

try:
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
except:
    font = ImageFont.load_default()

y_position = 20
line_spacing = 20

for line in invoice_text.split('\n'):
    draw.text((20, y_position), line, fill='black', font=font)
    y_position += line_spacing

img.save('./updated_invoice_test.png')
print("✓ Invoice image created: updated_invoice_test.png")
