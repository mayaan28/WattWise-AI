
from bill_reader import read_pdf_bill

with open("sample_bills/Desktop/Lesco_Bill.pdf", "rb") as file:
    result = read_pdf_bill(file)

print("EXTRACTED BILL INFORMATION:")
print(result)
