
from database import create_database, save_bill, get_all_bills

# Create database
create_database()

# Save a sample electricity bill
save_bill(
    billing_month="November 2026",
    units=400,
    total_bill=16000,
    previous_units=350
)

# Retrieve saved bills
records = get_all_bills()

print("WATTWISE AI - SAVED BILL RECORDS")
print("--------------------------------")

for record in records:
    print(record)
