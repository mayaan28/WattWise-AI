
import fitz

# Create a new PDF document
doc = fitz.open()

# Add a page
page = doc.new_page()

# Add sample electricity bill information
bill_text = """
WATTWISE AI - SAMPLE ELECTRICITY BILL

DEMO BILL - NOT AN OFFICIAL LESCO BILL

Consumer: Sample Customer
Billing Month: November 2026

Electricity Units: 400
Previous Month Units: 350

Energy Charges: Rs. 12,000
Taxes and Other Charges: Rs. 4,000

Total Bill: Rs. 16,000
Due Date: 20 December 2026
"""

page.insert_text((60, 80), bill_text, fontsize=12)

# Save PDF in the correct folder
doc.save("sample_bills/Desktop/Lesco_Bill.pdf")
doc.close()

print("Sample PDF created successfully!")
